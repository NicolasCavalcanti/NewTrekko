// Trekko — função "pagamentos" (Supabase Edge Function, Deno). Sem dependências externas.
//
// Rotas (todas em https://<projeto>.supabase.co/functions/v1/pagamentos/...):
//   POST /checkout                {expeditionId, spots, name?, cpf?}   gera o PIX (usuário logado)
//   POST /status                  {enrollmentId}                      situação do PIX / confirmação (usuário logado)
//   POST /cancelar                {enrollmentId, reason?}             cancela a reserva (usuário logado)
//   POST /guia/cancelar-expedicao {expeditionId, reason?}             guia cancela e reembolsa todos (usuário logado)
//   POST /webhook                 eventos do Asaas (header asaas-access-token)
//   POST /validacao-saque         validação de transferências e estornos do Asaas (header asaas-access-token)
//   POST /rotina                  PIX vencidos, reembolsos e repasses (pg_cron a cada 10 min; idempotente)
//   GET  /saude                   diagnóstico sem dados pessoais
//   POST /sandbox/pagar           {enrollmentId}                       só no sandbox: simula o pagamento
//   POST /sandbox/estorno         {enrollmentId, sucesso}              só no sandbox: conclui ou falha o estorno
//
// Segredos (Supabase → Edge Functions → Secrets), colados pelo dono da conta:
//   ASAAS_API_KEY, ASAAS_ENV (sandbox | production), ASAAS_WEBHOOK_TOKEN, ASAAS_VALIDATION_TOKEN (opcional)
// O Supabase já fornece SUPABASE_URL, SUPABASE_ANON_KEY e SUPABASE_SERVICE_ROLE_KEY.

const ENV = (Deno.env.get('ASAAS_ENV') ?? 'sandbox').trim() === 'production' ? 'production' : 'sandbox';
const ASAAS_URL = (Deno.env.get('ASAAS_BASE_URL') ??
  (ENV === 'production' ? 'https://api.asaas.com' : 'https://api-sandbox.asaas.com')).replace(/\/$/, '');
const ASAAS_KEY = (Deno.env.get('ASAAS_API_KEY') ?? '').trim();
const WEBHOOK_TOKEN = (Deno.env.get('ASAAS_WEBHOOK_TOKEN') ?? '').trim();
const VALIDATION_TOKEN = (Deno.env.get('ASAAS_VALIDATION_TOKEN') ?? '').trim() || WEBHOOK_TOKEN;
const SB_URL = (Deno.env.get('SUPABASE_URL') ?? '').replace(/\/$/, '');
const SB_SERVICE = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY') ?? '';
const SB_ANON = Deno.env.get('SUPABASE_ANON_KEY') ?? SB_SERVICE;

const CORS: Record<string, string> = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
  'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
};

// deno-lint-ignore no-explicit-any
type J = any;

function json(body: J, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { ...CORS, 'Content-Type': 'application/json; charset=utf-8' } });
}
const fail = (code: string, error: string, status = 200) => json({ ok: false, code, error }, status);

function background(p: Promise<unknown>) {
  const rt = (globalThis as J).EdgeRuntime;
  if (rt?.waitUntil) rt.waitUntil(p.catch((e) => console.error('background', String(e))));
  else return p.catch((e) => console.error('background', String(e)));
}

// ─── Supabase (PostgREST RPC com a service_role) ─────────────────────────────
async function rpc(fn: string, args: Record<string, unknown> = {}): Promise<J> {
  const r = await fetch(`${SB_URL}/rest/v1/rpc/${fn}`, {
    method: 'POST',
    headers: { apikey: SB_SERVICE, Authorization: `Bearer ${SB_SERVICE}`, 'Content-Type': 'application/json' },
    body: JSON.stringify(args),
    signal: AbortSignal.timeout(20000),
  });
  const text = await r.text();
  let data: J = null;
  try { data = text ? JSON.parse(text) : null; } catch { data = text; }
  if (!r.ok) throw new Error(`rpc ${fn}: ${r.status} ${typeof data === 'object' ? (data?.message ?? text) : text}`);
  return data;
}

async function getUser(req: Request): Promise<J | null> {
  const auth = req.headers.get('authorization') ?? '';
  const token = auth.replace(/^Bearer\s+/i, '').trim();
  if (!token || token === SB_ANON) return null;
  const r = await fetch(`${SB_URL}/auth/v1/user`, {
    headers: { apikey: SB_ANON, Authorization: `Bearer ${token}` },
    signal: AbortSignal.timeout(10000),
  });
  if (!r.ok) return null;
  const u = await r.json();
  return u?.id ? u : null;
}

// ─── Asaas ───────────────────────────────────────────────────────────────────
class AsaasError extends Error {
  status: number;
  body: J;
  constructor(status: number, body: J) {
    const d = Array.isArray(body?.errors) ? body.errors.map((e: J) => e?.description).filter(Boolean).join(' ') : '';
    super(d || `Asaas respondeu ${status}`);
    this.status = status;
    this.body = body;
  }
}

async function asaas(method: string, path: string, body?: unknown): Promise<J> {
  if (!ASAAS_KEY) throw new AsaasError(503, { errors: [{ description: 'Chave do Asaas não configurada' }] });
  const r = await fetch(ASAAS_URL + path, {
    method,
    headers: { access_token: ASAAS_KEY, 'Content-Type': 'application/json', 'User-Agent': 'Trekko/1.0 (pagamentos)' },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(20000),
  });
  const text = await r.text();
  let data: J = {};
  try { data = text ? JSON.parse(text) : {}; } catch { data = { raw: text.slice(0, 300) }; }
  if (!r.ok) throw new AsaasError(r.status, data);
  return data;
}

function friendly(e: unknown): string {
  if (e instanceof AsaasError) {
    if (/cpf|cnpj/i.test(e.message)) return e.message;
    if (e.status === 401) return 'Pagamento indisponível no momento (configuração do Asaas). Nada foi cobrado.';
  }
  return 'Não foi possível gerar o PIX agora. Nada foi cobrado; tente de novo em alguns minutos.';
}

// ─── Utilidades ──────────────────────────────────────────────────────────────
const digits = (s: unknown) => String(s ?? '').replace(/\D/g, '');
const clean = (s: unknown, max = 120) => String(s ?? '').replace(/\s+/g, ' ').trim().slice(0, max);

function cpfValido(d: string): boolean {
  if (!/^\d{11}$/.test(d) || /^(\d)\1{10}$/.test(d)) return false;
  let s = 0;
  for (let i = 0; i < 9; i++) s += Number(d[i]) * (10 - i);
  let r = (s * 10) % 11;
  if (r === 10) r = 0;
  if (r !== Number(d[9])) return false;
  s = 0;
  for (let i = 0; i < 10; i++) s += Number(d[i]) * (11 - i);
  r = (s * 10) % 11;
  if (r === 10) r = 0;
  return r === Number(d[10]);
}

function safeEqual(a: string | null, b: string): boolean {
  if (!a || !b) return false;
  const x = new TextEncoder().encode(a), y = new TextEncoder().encode(b);
  let diff = x.length ^ y.length;
  for (let i = 0; i < Math.max(x.length, y.length); i++) diff |= (x[i] ?? 0) ^ (y[i] ?? 0);
  return diff === 0;
}

// Diagnóstico de token recusado: registra só os 8 primeiros caracteres do SHA-256 e o tamanho,
// para comparar com o "Digest" da tela de Secrets do Supabase sem expor o token.
async function sha8(v: string | null): Promise<string> {
  if (!v) return '-';
  const d = new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(v)));
  return [...d.slice(0, 4)].map((b) => b.toString(16).padStart(2, '0')).join('');
}
async function logTokenRefused(where: string, got: string | null, expected: string) {
  console.error(`${where}: token recusado`, JSON.stringify({
    recebido: await sha8(got), tamanhoRecebido: got?.length ?? 0,
    esperado: await sha8(expected), tamanhoEsperado: expected.length,
  }));
}

async function readJson(req: Request): Promise<J> {
  try { return await req.json(); } catch { return {}; }
}

// ─── Ações no Asaas (idempotentes; o banco guarda a intenção antes) ─────────
async function deleteCharge(chargeId: number, asaasPaymentId: string | null) {
  if (!asaasPaymentId) return;
  try {
    await asaas('DELETE', `/v3/payments/${asaasPaymentId}`);
    await rpc('svc_charge_deleted', { p_charge_id: chargeId, p_ok: true, p_error: null });
  } catch (e) {
    try {
      const p = await asaas('GET', `/v3/payments/${asaasPaymentId}`);
      if (p?.deleted) {
        await rpc('svc_charge_deleted', { p_charge_id: chargeId, p_ok: true, p_error: null });
        return;
      }
      if (['RECEIVED', 'CONFIRMED', 'RECEIVED_IN_CASH'].includes(p?.status)) {
        const r = await rpc('svc_apply_payment_event', {
          p_event_id: `poll_${p.id}_${p.status}`, p_event: p.status === 'CONFIRMED' ? 'PAYMENT_CONFIRMED' : 'PAYMENT_RECEIVED', p_payment: p,
        });
        await runActions(r);
        return;
      }
    } catch { /* segue para registrar a falha */ }
    await rpc('svc_charge_deleted', { p_charge_id: chargeId, p_ok: false, p_error: String((e as Error).message) });
  }
}

async function sendRefund(chargeId: number) {
  const b = await rpc('svc_refund_begin', { p_charge_id: chargeId });
  if (!b?.ok) return;
  try {
    const res = await asaas('POST', `/v3/payments/${b.asaasPaymentId}/refund`, { value: b.value, description: b.description });
    await rpc('svc_refund_mark', { p_charge_id: chargeId, p_ok: true, p_error: null, p_asaas_status: res?.status ?? null });
    // No sandbox o estorno fica pendente até alguém concluí-lo pela API; na conta real o Asaas conclui sozinho.
    // Espera a validação de saque (~5 s) e conclui, para o teste se comportar como a produção.
    if (ENV === 'sandbox') {
      background((async () => {
        await new Promise((r) => setTimeout(r, 9000));
        try { await asaas('POST', `/v3/sandbox/payment/${b.asaasPaymentId}/refund/confirm`); } catch { /* já concluído ou recusado */ }
      })());
    }
  } catch (e) {
    await rpc('svc_refund_mark', { p_charge_id: chargeId, p_ok: false, p_error: String((e as Error).message), p_asaas_status: null });
  }
}

async function sendPayout(payoutId: number) {
  const s = await rpc('svc_payout_start', { p_payout_id: payoutId });
  if (!s?.ok) return false;
  const body: J = {
    value: s.value, operationType: 'PIX', pixAddressKey: s.pixAddressKey, pixAddressKeyType: s.pixAddressKeyType,
    description: s.description, externalReference: s.externalReference,
  };
  try {
    let t: J;
    try {
      t = await asaas('POST', '/v3/transfers', body);
    } catch (e) {
      // celular: se o Asaas recusar o formato DDD+número, tenta com +55 (a transferência não foi criada)
      if (s.pixAddressKeyType === 'PHONE' && e instanceof AsaasError && e.status === 400) {
        t = await asaas('POST', '/v3/transfers', { ...body, pixAddressKey: `+55${s.pixAddressKey}` });
      } else throw e;
    }
    await rpc('svc_payout_transfer', { p_payout_id: payoutId, p_transfer: t });
    return true;
  } catch (e) {
    const definitive = e instanceof AsaasError && e.status >= 400 && e.status < 500;
    await rpc('svc_payout_fail', { p_payout_id: payoutId, p_error: String((e as Error).message), p_definitive: definitive });
    return false;
  }
}

async function runActions(r: J) {
  if (r?.action === 'refund' && r.chargeId) await sendRefund(r.chargeId);
  if (r?.action === 'delete' && r.chargeId) await deleteCharge(r.chargeId, r.asaasPaymentId);
}

async function fetchQr(asaasPaymentId: string): Promise<J | null> {
  try { return await asaas('GET', `/v3/payments/${asaasPaymentId}/pixQrCode`); } catch { return null; }
}

// ─── Rotas do site ───────────────────────────────────────────────────────────
async function ensureCustomer(user: J, name: string, cpf: string, existingId: string | null): Promise<string> {
  let id = existingId;
  if (!id) {
    const found = await asaas('GET', `/v3/customers?externalReference=${encodeURIComponent(user.id)}&limit=1`);
    id = found?.data?.find((c: J) => !c.deleted)?.id ?? null;
  }
  const payload = { name, cpfCnpj: cpf, email: user.email ?? undefined, externalReference: user.id, notificationDisabled: true };
  if (id) {
    try { await asaas('PUT', `/v3/customers/${id}`, payload); }
    catch (e) {
      if (e instanceof AsaasError && (e.status === 404 || e.status === 405)) await asaas('POST', `/v3/customers/${id}`, payload);
      else throw e;
    }
  } else {
    const c = await asaas('POST', '/v3/customers', payload);
    id = c.id as string;
  }
  await rpc('svc_customer_save', { p_user_id: user.id, p_asaas_customer_id: id, p_name: name, p_doc_last4: cpf.slice(-4) });
  return id!;
}

async function checkout(user: J, body: J): Promise<Response> {
  const expeditionId = Number(body.expeditionId);
  const spots = Number(body.spots ?? body.quantity ?? 1);
  if (!Number.isInteger(expeditionId) || expeditionId <= 0) return fail('input', 'Expedição inválida.');
  if (!Number.isInteger(spots)) return fail('spots', 'Número de vagas inválido.');
  const cpf = digits(body.cpf);
  const name = clean(body.name) || clean(user.user_metadata?.name) || String(user.email ?? '').split('@')[0];
  if (body.cpf && !cpfValido(cpf)) return fail('cpf', 'CPF inválido. Confira os números.');
  if (cpf && name.length < 3) return fail('name', 'Informe seu nome completo.');

  const cust = await rpc('svc_customer_get', { p_user_id: user.id });
  // banco e função precisam estar no mesmo ambiente: senão um PIX real apareceria como "teste" (ou o contrário)
  if (cust?.env && cust.env !== ENV) {
    console.error('ambiente diferente: banco', cust.env, 'função', ENV);
    return fail('config', 'Pagamento indisponível no momento (configuração do Asaas). Nada foi cobrado.');
  }
  if (!cust?.customerId && !cpf) return fail('need_cpf', 'Informe seu CPF para gerar o PIX.');

  const prep = await rpc('svc_checkout_prepare', {
    p_user_id: user.id, p_user_email: user.email ?? null, p_user_name: name, p_expedition_id: expeditionId, p_spots: spots,
  });
  if (!prep?.ok) return json(prep);
  if (prep.deleteAsaasPaymentId) await deleteCharge(prep.deleteChargeId, prep.deleteAsaasPaymentId);
  if (prep.reuse) {
    let { pixPayload, pixImage } = prep;
    if (!pixPayload && prep.asaasPaymentId) {
      const qr = await fetchQr(prep.asaasPaymentId);
      if (qr?.payload) {
        await rpc('svc_checkout_attach', {
          p_charge_id: prep.chargeId, p_asaas_payment_id: null, p_invoice_url: null, p_pix_payload: qr.payload,
          p_pix_image: qr.encodedImage ?? null, p_pix_expires_at: qr.expirationDate ?? null,
        });
        pixPayload = qr.payload; pixImage = qr.encodedImage;
      }
    }
    return json({ ok: true, reused: true, enrollmentId: prep.enrollmentId, chargeId: prep.chargeId, amount: prep.amount, spots: prep.spots,
      holdExpiresAt: prep.holdExpiresAt, pixPayload, pixImage, invoiceUrl: prep.invoiceUrl, env: prep.env });
  }
  try {
    const customerId = cpf ? await ensureCustomer(user, name, cpf, cust?.customerId ?? null) : cust.customerId;
    const pay = await asaas('POST', '/v3/payments', {
      customer: customerId, billingType: 'PIX', value: prep.amount, dueDate: prep.dueDate,
      description: prep.description, externalReference: prep.externalReference,
    });
    const qr = await fetchQr(pay.id);
    await rpc('svc_checkout_attach', {
      p_charge_id: prep.chargeId, p_asaas_payment_id: pay.id, p_invoice_url: pay.invoiceUrl ?? null,
      p_pix_payload: qr?.payload ?? null, p_pix_image: qr?.encodedImage ?? null, p_pix_expires_at: qr?.expirationDate ?? null,
    });
    console.log('checkout ok', prep.chargeId);
    return json({ ok: true, reused: false, enrollmentId: prep.enrollmentId, chargeId: prep.chargeId, amount: prep.amount, spots: prep.spots,
      holdExpiresAt: prep.holdExpiresAt, pixPayload: qr?.payload ?? null, pixImage: qr?.encodedImage ?? null,
      invoiceUrl: pay.invoiceUrl ?? null, env: prep.env });
  } catch (e) {
    console.error('checkout falhou', prep.chargeId, String((e as Error).message));
    await rpc('svc_checkout_fail', { p_charge_id: prep.chargeId, p_error: String((e as Error).message) });
    return fail(e instanceof AsaasError && /cpf|cnpj/i.test(e.message) ? 'cpf' : 'asaas', friendly(e));
  }
}

async function status(user: J, body: J): Promise<Response> {
  const enrollmentId = Number(body.enrollmentId);
  let st = await rpc('svc_charge_status', { p_user_id: user.id, p_enrollment_id: enrollmentId });
  if (!st?.ok) return json(st);
  if (st.shouldPoll && st.asaasPaymentId) {
    try {
      const p = await asaas('GET', `/v3/payments/${st.asaasPaymentId}`);
      if (['RECEIVED', 'CONFIRMED', 'RECEIVED_IN_CASH'].includes(p?.status)) {
        const r = await rpc('svc_apply_payment_event', {
          p_event_id: `poll_${p.id}_${p.status}`, p_event: p.status === 'CONFIRMED' ? 'PAYMENT_CONFIRMED' : 'PAYMENT_RECEIVED', p_payment: p,
        });
        await runActions(r);
        st = await rpc('svc_charge_status', { p_user_id: user.id, p_enrollment_id: enrollmentId });
      }
    } catch { /* o webhook confirma depois */ }
  }
  if (st.needsQr && st.asaasPaymentId) {
    const qr = await fetchQr(st.asaasPaymentId);
    if (qr?.payload) {
      await rpc('svc_checkout_attach', {
        p_charge_id: st.chargeId, p_asaas_payment_id: null, p_invoice_url: null, p_pix_payload: qr.payload,
        p_pix_image: qr.encodedImage ?? null, p_pix_expires_at: qr.expirationDate ?? null,
      });
      st = { ...st, pixPayload: qr.payload, pixImage: qr.encodedImage, needsQr: false };
    }
  }
  delete st.asaasPaymentId;
  delete st.shouldPoll;
  return json(st);
}

async function cancel(user: J, body: J): Promise<Response> {
  const r = await rpc('svc_cancel_request', {
    p_user_id: user.id, p_enrollment_id: Number(body.enrollmentId), p_reason: clean(body.reason, 300) || null,
  });
  if (!r?.ok) return json(r);
  if (r.kind === 'delete') await deleteCharge(r.chargeId, r.asaasPaymentId);
  if (r.kind === 'refund') await sendRefund(r.chargeId);
  delete r.asaasPaymentId;
  return json(r);
}

async function guideCancel(user: J, body: J): Promise<Response> {
  const r = await rpc('svc_guide_cancel_expedition', {
    p_user_id: user.id, p_expedition_id: Number(body.expeditionId), p_reason: clean(body.reason, 300) || null,
  });
  if (!r?.ok) return json(r);
  for (const d of r.deletes ?? []) await deleteCharge(d.chargeId, d.asaasPaymentId);
  for (const f of r.refunds ?? []) await sendRefund(f.chargeId);
  return json({ ok: true, message: r.message, refunds: (r.refunds ?? []).length, freeCancelled: r.freeCancelled });
}

// ─── Rotas do Asaas ──────────────────────────────────────────────────────────
async function webhook(req: Request): Promise<Response> {
  if (!WEBHOOK_TOKEN || !safeEqual(req.headers.get('asaas-access-token'), WEBHOOK_TOKEN)) {
    await logTokenRefused('webhook', req.headers.get('asaas-access-token'), WEBHOOK_TOKEN);
    return json({ error: 'unauthorized' }, 401);
  }
  const body = await readJson(req);
  const event = String(body?.event ?? '');
  if (!event) return json({ received: true });
  const objId = body.payment?.id ?? body.transfer?.id ?? '';
  const eventId = String(body.id ?? `${event}_${objId}_${body.dateCreated ?? ''}`);
  if (body.payment) {
    const r = await rpc('svc_apply_payment_event', { p_event_id: eventId, p_event: event, p_payment: body.payment });
    background(runActions(r));
  } else if (body.transfer) {
    await rpc('svc_apply_transfer_event', { p_event_id: eventId, p_event: event, p_transfer: body.transfer });
  } else {
    await rpc('svc_record_event', { p_event_id: eventId, p_event: event, p_object_id: objId || null, p_payload: body });
  }
  return json({ received: true });
}

async function validation(req: Request): Promise<Response> {
  if (!VALIDATION_TOKEN || !safeEqual(req.headers.get('asaas-access-token'), VALIDATION_TOKEN)) {
    await logTokenRefused('validacao-saque', req.headers.get('asaas-access-token'), VALIDATION_TOKEN);
    return json({ status: 'REFUSED', refuseReason: 'Token inválido' }, 401);
  }
  const body = await readJson(req);
  try {
    const r = await rpc('svc_validate_operation', { p_payload: body });
    console.log('validacao', body?.type, r?.status);
    return json(r?.status ? r : { status: 'REFUSED', refuseReason: 'Sem decisão' });
  } catch (e) {
    console.error('validacao falhou', String((e as Error).message));
    return json({ status: 'REFUSED', refuseReason: 'Erro ao validar no Trekko' });
  }
}

async function routine(): Promise<Response> {
  const begin = await rpc('svc_routine_begin', {});
  if (!begin?.ok) return json({ ok: true, skipped: true });
  const summary: J = { expired: 0, deleted: 0, refunds: 0, payouts: 0, asaas: Boolean(ASAAS_KEY) };
  try {
    const w = await rpc('svc_due_work', {});
    summary.expired = w.expired;
    if (ASAAS_KEY) {
      for (const d of w.deletes ?? []) { await deleteCharge(d.chargeId, d.asaasPaymentId); summary.deleted++; }
      for (const f of w.refunds ?? []) { await sendRefund(f.chargeId); summary.refunds++; }
      for (const p of w.payouts ?? []) { if (await sendPayout(p.payoutId)) summary.payouts++; }
    }
  } catch (e) {
    summary.error = String((e as Error).message).slice(0, 300);
    console.error('rotina', summary.error);
  } finally {
    await rpc('svc_routine_end', { p_run_id: begin.runId, p_summary: summary });
  }
  return json({ ok: true, ...summary });
}

async function health(): Promise<Response> {
  const out: J = {
    ok: true, env: ENV,
    configured: { apiKey: Boolean(ASAAS_KEY), webhookToken: Boolean(WEBHOOK_TOKEN), validationToken: Boolean(Deno.env.get('ASAAS_VALIDATION_TOKEN')) },
  };
  try { out.db = await rpc('svc_health', {}); } catch (e) { out.ok = false; out.db = { error: String((e as Error).message).slice(0, 200) }; }
  if (out.db?.env && out.db.env !== ENV) out.warning = `Banco em "${out.db.env}" e função em "${ENV}": use billing.definir_ambiente() ou o segredo ASAAS_ENV`;
  if (ASAAS_KEY) {
    try {
      await asaas('GET', '/v3/finance/balance');
      out.asaas = { reachable: true };
      const hooks = await asaas('GET', '/v3/webhooks?limit=50');
      const mine = (hooks?.data ?? []).find((h: J) => String(h.url ?? '').includes('/pagamentos/webhook'));
      out.asaas.webhook = mine ? { found: true, enabled: Boolean(mine.enabled), interrupted: Boolean(mine.interrupted) } : { found: false };
    } catch (e) {
      out.asaas = { reachable: false, status: e instanceof AsaasError ? e.status : null };
    }
  }
  return json(out);
}

async function sandboxPay(user: J, body: J): Promise<Response> {
  const c = await rpc('svc_owner_charge', { p_user_id: user.id, p_enrollment_id: Number(body.enrollmentId) });
  if (!c?.asaasPaymentId || c.status !== 'pending') return fail('state', 'Não há PIX pendente nesta reserva.');
  try {
    await asaas('POST', `/v3/sandbox/payment/${c.asaasPaymentId}/confirm`);
    const p = await asaas('GET', `/v3/payments/${c.asaasPaymentId}`);
    const r = await rpc('svc_apply_payment_event', {
      p_event_id: `poll_${p.id}_${p.status}`, p_event: p.status === 'CONFIRMED' ? 'PAYMENT_CONFIRMED' : 'PAYMENT_RECEIVED', p_payment: p,
    });
    await runActions(r);
    return json({ ok: true });
  } catch (e) {
    return fail('asaas', String((e as Error).message));
  }
}

async function sandboxRefund(user: J, body: J): Promise<Response> {
  const c = await rpc('svc_owner_charge', { p_user_id: user.id, p_enrollment_id: Number(body.enrollmentId) });
  if (!c?.asaasPaymentId) return fail('state', 'Reserva sem cobrança.');
  try {
    await asaas('POST', `/v3/sandbox/payment/${c.asaasPaymentId}/refund/${body.sucesso === false ? 'fail' : 'confirm'}`);
    return json({ ok: true });
  } catch (e) {
    return fail('asaas', String((e as Error).message));
  }
}

// ─── Roteamento ──────────────────────────────────────────────────────────────
Deno.serve(async (req: Request) => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: CORS });
  const path = (new URL(req.url).pathname.match(/\/pagamentos(\/.*)?$/)?.[1] ?? '/').replace(/\/+$/, '') || '/';
  try {
    if (path === '/webhook' && req.method === 'POST') return await webhook(req);
    if (path === '/validacao-saque' && req.method === 'POST') return await validation(req);
    if (path === '/rotina') return await routine();
    if (path === '/saude') return await health();
    if (req.method !== 'POST') return fail('method', 'Método não permitido', 405);

    const user = await getUser(req);
    if (!user) return fail('login', 'Entre na sua conta para continuar.', 401);
    const body = await readJson(req);
    if (path === '/checkout') return await checkout(user, body);
    if (path === '/status') return await status(user, body);
    if (path === '/cancelar') return await cancel(user, body);
    if (path === '/guia/cancelar-expedicao') return await guideCancel(user, body);
    if (path.startsWith('/sandbox/')) {
      if (ENV !== 'sandbox') return fail('sandbox', 'Disponível só no ambiente de testes.', 404);
      if (path === '/sandbox/pagar') return await sandboxPay(user, body);
      if (path === '/sandbox/estorno') return await sandboxRefund(user, body);
    }
    return fail('not_found', 'Rota não encontrada', 404);
  } catch (e) {
    console.error('erro', path, String((e as Error).message));
    return json({ ok: false, code: 'internal', error: 'Erro interno. Tente de novo em instantes; nada foi cobrado em duplicidade.' }, 500);
  }
});
