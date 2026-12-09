// Trekko — função "pagamentos" (Supabase Edge Function, Deno). Sem dependências externas.
// PIX pela API Orders do Mercado Pago (Checkout Transparente).
//
// Rotas (todas em https://<projeto>.supabase.co/functions/v1/pagamentos/...):
//   POST /checkout                {expeditionId, spots}        gera o PIX (usuário logado)
//   POST /status                  {enrollmentId}               situação do PIX / confirmação (usuário logado)
//   POST /cancelar                {enrollmentId, reason?}      cancela a reserva (usuário logado)
//   POST /guia/cancelar-expedicao {expeditionId, reason?}      guia cancela e reembolsa todos (usuário logado)
//   POST /webhook                 notificações do Mercado Pago (tópico Order), assinatura x-signature
//   POST /rotina                  PIX vencidos, reembolsos, consultas e repasses (pg_cron a cada 10 min; idempotente)
//   GET  /saude                   diagnóstico sem dados pessoais
//
// Segredos (Supabase → Edge Functions → Secrets), colados pelo dono da conta:
//   MERCADOPAGO_ACCESS_TOKEN    Access Token (de teste ou de produção) da aplicação do Trekko no Mercado Pago
//   MERCADOPAGO_ENV             test | production — de qual dos dois é o token acima
//   MERCADOPAGO_WEBHOOK_SECRET  assinatura secreta das notificações (Suas integrações → Webhooks)
// O Supabase já fornece SUPABASE_URL, SUPABASE_ANON_KEY e SUPABASE_SERVICE_ROLE_KEY.
//
// Regra de ouro: o corpo de uma notificação nunca é usado como verdade. A função sempre lê a order
// na API do Mercado Pago com o token do Trekko e só então atualiza o banco.

const ENV = (Deno.env.get('MERCADOPAGO_ENV') ?? 'test').trim() === 'production' ? 'production' : 'test';
const MP_URL = (Deno.env.get('MERCADOPAGO_BASE_URL') ?? 'https://api.mercadopago.com').replace(/\/$/, '');
const MP_TOKEN = (Deno.env.get('MERCADOPAGO_ACCESS_TOKEN') ?? '').trim();
const WEBHOOK_SECRET = (Deno.env.get('MERCADOPAGO_WEBHOOK_SECRET') ?? '').trim();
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

// ─── Mercado Pago ────────────────────────────────────────────────────────────
class MpError extends Error {
  status: number;
  code: string;
  body: J;
  constructor(status: number, body: J) {
    const first = Array.isArray(body?.errors) ? body.errors[0] : null;
    const code = String(first?.code ?? body?.code ?? body?.error ?? '');
    const msg = String(first?.message ?? first?.details?.[0] ?? body?.message ?? '');
    super([code, msg].filter(Boolean).join(': ') || `Mercado Pago respondeu ${status}`);
    this.status = status;
    this.code = code;
    this.body = body;
  }
}

async function mp(method: string, path: string, body?: unknown, idempotencyKey?: string): Promise<J> {
  if (!MP_TOKEN) throw new MpError(503, { message: 'Access Token do Mercado Pago não configurado' });
  const headers: Record<string, string> = { Authorization: `Bearer ${MP_TOKEN}`, 'User-Agent': 'Trekko/1.0 (pagamentos)' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (idempotencyKey) headers['X-Idempotency-Key'] = idempotencyKey;
  const r = await fetch(MP_URL + path, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(20000),
  });
  const text = await r.text();
  let data: J = {};
  try { data = text ? JSON.parse(text) : {}; } catch { data = { raw: text.slice(0, 300) }; }
  if (!r.ok) throw new MpError(r.status, data);
  return data;
}

function friendly(e: unknown): string {
  const base = 'Não foi possível gerar o PIX agora. Nada foi cobrado; tente de novo em alguns minutos.';
  if (e instanceof MpError) {
    if (e.status === 401 || e.status === 403 || e.status === 503) {
      return 'Pagamento indisponível no momento (configuração do Mercado Pago). Nada foi cobrado.' + (ENV === 'test' ? ` [${e.message}]` : '');
    }
    if (/email/i.test(e.message) && /payer|collector|forbidden|invalid/i.test(e.message)) {
      return 'O Mercado Pago recusou o e-mail desta conta como pagador (ele não pode ser o da própria conta do Trekko). Use outra conta para reservar.';
    }
    if (ENV === 'test') return `${base} [${e.message}]`;
  }
  return base;
}

const money = (v: unknown) => Number(v).toFixed(2);
const clean = (s: unknown, max = 120) => String(s ?? '').replace(/\s+/g, ' ').trim().slice(0, max);
const orderPayment = (o: J): J => o?.transactions?.payments?.[0] ?? {};

function isRefunded(o: J): boolean {
  const st = String(o?.status ?? '').toLowerCase(), det = String(o?.status_detail ?? '').toLowerCase();
  if (st === 'refunded' || (st === 'processed' && det === 'refunded')) return true;
  const refunds: J[] = o?.transactions?.refunds ?? [];
  return refunds.length > 0 && refunds.every((r) => ['processed', 'approved', 'refunded', 'accredited'].includes(String(r?.status ?? '').toLowerCase()));
}

function safeEqual(a: string | null, b: string): boolean {
  if (!a || !b) return false;
  const x = new TextEncoder().encode(a), y = new TextEncoder().encode(b);
  let diff = x.length ^ y.length;
  for (let i = 0; i < Math.max(x.length, y.length); i++) diff |= (x[i] ?? 0) ^ (y[i] ?? 0);
  return diff === 0;
}

async function hmacHex(secret: string, message: string): Promise<string> {
  const key = await crypto.subtle.importKey('raw', new TextEncoder().encode(secret), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const sig = new Uint8Array(await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(message)));
  return [...sig].map((b) => b.toString(16).padStart(2, '0')).join('');
}

// x-signature: "ts=...,v1=..."; manifesto "id:<data.id>;request-id:<x-request-id>;ts:<ts>;" (partes ausentes são omitidas)
async function validSignature(header: string | null, requestId: string | null, dataId: string): Promise<boolean> {
  if (!header) return false;
  const parts: Record<string, string> = {};
  for (const p of header.split(',')) {
    const i = p.indexOf('=');
    if (i > 0) parts[p.slice(0, i).trim()] = p.slice(i + 1).trim();
  }
  if (!parts.ts || !parts.v1) return false;
  for (const id of new Set([dataId, dataId.toLowerCase()])) {
    const manifest = (id ? `id:${id};` : '') + (requestId ? `request-id:${requestId};` : '') + `ts:${parts.ts};`;
    if (safeEqual(await hmacHex(WEBHOOK_SECRET, manifest), parts.v1.toLowerCase())) return true;
  }
  return false;
}

async function readJson(req: Request): Promise<J> {
  try { return await req.json(); } catch { return {}; }
}

// ─── Ações no Mercado Pago (idempotentes; o banco guarda a intenção antes) ──
async function syncOrder(orderId: string, source: string): Promise<J> {
  const o = await mp('GET', `/v1/orders/${encodeURIComponent(orderId)}`);
  const r = await rpc('svc_apply_order', { p_order: o, p_source: source });
  await runActions(r);
  return { order: o, result: r };
}

async function cancelOrder(chargeId: number, orderId: string | null) {
  if (!orderId) return;
  try {
    await mp('POST', `/v1/orders/${encodeURIComponent(orderId)}/cancel`, undefined, `cancel-${orderId}`);
    await rpc('svc_charge_voided', { p_charge_id: chargeId, p_ok: true, p_error: null });
  } catch (e) {
    // pode já ter sido paga, vencida ou cancelada: vale o que a API disser
    try {
      await syncOrder(orderId, 'cancelamento');
      const c = await rpc('svc_charge_by_order', { p_order_id: orderId });
      if (c?.status && !['expiring', 'cancelling'].includes(c.status)) return;
    } catch { /* segue para registrar a falha */ }
    await rpc('svc_charge_voided', { p_charge_id: chargeId, p_ok: false, p_error: String((e as Error).message) });
  }
}

const TRANSIENT = /movement_operations_pending|too_many|usage_quota|internal|idempotency_validation_failed|resource_locked|timeout/i;

async function sendRefund(chargeId: number) {
  const b = await rpc('svc_refund_begin', { p_charge_id: chargeId });
  if (!b?.ok) return;
  try {
    // reembolso total: sem corpo. A chave é fixa por order: repetir nunca devolve duas vezes.
    const o = await mp('POST', `/v1/orders/${encodeURIComponent(b.mpOrderId)}/refund`, undefined, `refund-${b.mpOrderId}`);
    const done = isRefunded(o);
    await rpc('svc_refund_mark', { p_charge_id: chargeId, p_ok: true, p_error: null, p_done: done, p_definitive: false });
    if (done) await rpc('svc_apply_order', { p_order: o, p_source: 'reembolso' });
  } catch (e) {
    const err = e as MpError;
    if (/refund_already_in_process|refund_in_progress/i.test(err.code ?? '')) {
      await rpc('svc_refund_mark', { p_charge_id: chargeId, p_ok: true, p_error: null, p_done: false, p_definitive: false });
      return;
    }
    if (e instanceof MpError && e.status >= 400 && e.status < 500) {
      try {
        const o = await mp('GET', `/v1/orders/${encodeURIComponent(b.mpOrderId)}`);
        if (isRefunded(o)) {
          await rpc('svc_refund_mark', { p_charge_id: chargeId, p_ok: true, p_error: null, p_done: true, p_definitive: false });
          await rpc('svc_apply_order', { p_order: o, p_source: 'reembolso' });
          return;
        }
      } catch { /* registra a falha abaixo */ }
    }
    const definitive = e instanceof MpError && [400, 403, 404, 422].includes(e.status) && !TRANSIENT.test(e.code + ' ' + e.message);
    await rpc('svc_refund_mark', {
      p_charge_id: chargeId, p_ok: false, p_error: String(err.message ?? e), p_done: false, p_definitive: definitive,
    });
  }
}

async function runActions(r: J) {
  if (r?.action === 'refund' && r.chargeId) await sendRefund(r.chargeId);
}

function pixFrom(o: J) {
  const pay = orderPayment(o);
  const pm = pay.payment_method ?? {};
  return {
    paymentId: pay.id ?? null, ticketUrl: pm.ticket_url ?? null, payload: pm.qr_code ?? null, image: pm.qr_code_base64 ?? null,
    expiresAt: pay.date_of_expiration ?? null, failed: String(o?.status) === 'failed' || String(pay.status) === 'failed',
  };
}

// ─── Rotas do site ───────────────────────────────────────────────────────────
async function checkout(user: J, body: J): Promise<Response> {
  const expeditionId = Number(body.expeditionId);
  const spots = Number(body.spots ?? body.quantity ?? 1);
  if (!Number.isInteger(expeditionId) || expeditionId <= 0) return fail('input', 'Expedição inválida.');
  if (!Number.isInteger(spots)) return fail('spots', 'Número de vagas inválido.');
  const email = String(user.email ?? '').trim().toLowerCase();
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return fail('email', 'Sua conta precisa ter um e-mail para gerar o PIX.');
  const name = clean(user.user_metadata?.full_name ?? user.user_metadata?.name) || email.split('@')[0];

  const prep = await rpc('svc_checkout_prepare', {
    p_user_id: user.id, p_user_email: email, p_user_name: name, p_expedition_id: expeditionId, p_spots: spots,
  });
  if (!prep?.ok) return json(prep);
  if (prep.env !== ENV) {
    if (!prep.reuse) await rpc('svc_checkout_fail', { p_charge_id: prep.chargeId, p_error: `ambiente do banco (${prep.env}) diferente da função (${ENV})` });
    console.error('ambiente diferente', prep.env, ENV);
    return fail('config', 'Pagamento indisponível no momento (configuração do Mercado Pago). Nada foi cobrado.');
  }
  if (prep.cancelMpOrderId) await cancelOrder(prep.cancelChargeId, prep.cancelMpOrderId);
  if (prep.reuse) {
    let { pixPayload, pixImage, ticketUrl } = prep;
    if (!pixPayload && prep.mpOrderId) {
      try {
        const pix = pixFrom(await mp('GET', `/v1/orders/${encodeURIComponent(prep.mpOrderId)}`));
        if (pix.payload) {
          await rpc('svc_checkout_attach', {
            p_charge_id: prep.chargeId, p_mp_order_id: null, p_mp_payment_id: pix.paymentId, p_ticket_url: pix.ticketUrl,
            p_pix_payload: pix.payload, p_pix_image: pix.image, p_pix_expires_at: pix.expiresAt,
          });
          pixPayload = pix.payload; pixImage = pix.image; ticketUrl = pix.ticketUrl;
        }
      } catch { /* a tela consulta de novo */ }
    }
    return json({ ok: true, reused: true, enrollmentId: prep.enrollmentId, chargeId: prep.chargeId, amount: prep.amount, spots: prep.spots,
      holdExpiresAt: prep.holdExpiresAt, pixPayload, pixImage, ticketUrl, env: prep.env });
  }
  try {
    const minutes = Math.max(30, Number(prep.holdMinutes) || 30); // o Mercado Pago aceita de 30 min a 30 dias
    const payer: J = { email };
    const autopay = ENV === 'test' && prep.testAutopay === true;
    if (autopay) payer.first_name = 'APRO'; // teste: o Mercado Pago aprova sozinho
    const order = await mp('POST', '/v1/orders', {
      type: 'online',
      processing_mode: 'automatic',
      external_reference: prep.externalReference,
      total_amount: money(prep.amount),
      description: prep.description,
      payer,
      transactions: {
        payments: [{ amount: money(prep.amount), payment_method: { id: 'pix', type: 'bank_transfer' }, expiration_time: `PT${minutes}M` }],
      },
    }, crypto.randomUUID());
    const pix = pixFrom(order);
    if (pix.failed) throw new MpError(402, order);
    await rpc('svc_checkout_attach', {
      p_charge_id: prep.chargeId, p_mp_order_id: order.id, p_mp_payment_id: pix.paymentId, p_ticket_url: pix.ticketUrl,
      p_pix_payload: pix.payload, p_pix_image: pix.image,
      p_pix_expires_at: pix.expiresAt ?? new Date(Date.now() + minutes * 60000).toISOString(),
    });
    console.log('checkout ok', prep.chargeId);
    return json({ ok: true, reused: false, enrollmentId: prep.enrollmentId, chargeId: prep.chargeId, amount: prep.amount, spots: prep.spots,
      holdExpiresAt: prep.holdExpiresAt, pixPayload: pix.payload, pixImage: pix.image, ticketUrl: pix.ticketUrl, env: prep.env,
      testAutopay: autopay });
  } catch (e) {
    console.error('checkout falhou', prep.chargeId, String((e as Error).message));
    await rpc('svc_checkout_fail', { p_charge_id: prep.chargeId, p_error: String((e as Error).message) });
    return fail('mercadopago', friendly(e));
  }
}

async function status(user: J, body: J): Promise<Response> {
  const enrollmentId = Number(body.enrollmentId);
  let st = await rpc('svc_charge_status', { p_user_id: user.id, p_enrollment_id: enrollmentId });
  if (!st?.ok) return json(st);
  if (st.shouldPoll && st.mpOrderId) {
    try {
      const { order, result } = await syncOrder(st.mpOrderId, 'consulta');
      if (st.needsQr && result?.event === 'pending') {
        const pix = pixFrom(order);
        if (pix.payload) {
          await rpc('svc_checkout_attach', {
            p_charge_id: st.chargeId, p_mp_order_id: null, p_mp_payment_id: pix.paymentId, p_ticket_url: pix.ticketUrl,
            p_pix_payload: pix.payload, p_pix_image: pix.image, p_pix_expires_at: pix.expiresAt,
          });
        }
      }
      st = await rpc('svc_charge_status', { p_user_id: user.id, p_enrollment_id: enrollmentId });
    } catch (e) {
      console.error('consulta falhou', String((e as Error).message)); // a notificação ou a rotina confirmam depois
    }
  }
  delete st.mpOrderId;
  delete st.shouldPoll;
  return json(st);
}

async function cancel(user: J, body: J): Promise<Response> {
  const r = await rpc('svc_cancel_request', {
    p_user_id: user.id, p_enrollment_id: Number(body.enrollmentId), p_reason: clean(body.reason, 300) || null,
  });
  if (!r?.ok) return json(r);
  if (r.kind === 'cancel') await cancelOrder(r.chargeId, r.mpOrderId);
  if (r.kind === 'refund') await sendRefund(r.chargeId);
  delete r.mpOrderId;
  return json(r);
}

async function guideCancel(user: J, body: J): Promise<Response> {
  const r = await rpc('svc_guide_cancel_expedition', {
    p_user_id: user.id, p_expedition_id: Number(body.expeditionId), p_reason: clean(body.reason, 300) || null,
  });
  if (!r?.ok) return json(r);
  for (const c of r.cancels ?? []) await cancelOrder(c.chargeId, c.mpOrderId);
  for (const f of r.refunds ?? []) await sendRefund(f.chargeId);
  return json({ ok: true, message: r.message, refunds: (r.refunds ?? []).length, freeCancelled: r.freeCancelled });
}

// ─── Rotas do Mercado Pago e da rotina ───────────────────────────────────────
async function webhook(req: Request): Promise<Response> {
  const url = new URL(req.url);
  const body = await readJson(req);
  const type = String(body?.type ?? url.searchParams.get('type') ?? url.searchParams.get('topic') ?? '');
  // a assinatura usa o data.id da URL (em minúsculas, se alfanumérico); a consulta usa o id original da order
  const urlId = String(url.searchParams.get('data.id') ?? url.searchParams.get('id') ?? '');
  let dataId = String(body?.data?.id ?? urlId);
  if (/^ord[0-9a-z]+$/.test(dataId)) dataId = dataId.toUpperCase();
  if (WEBHOOK_SECRET && !(await validSignature(req.headers.get('x-signature'), req.headers.get('x-request-id'), urlId || dataId))) {
    console.error('notificação com assinatura inválida', type, dataId);
    return json({ error: 'assinatura inválida' }, 401);
  }
  if (!dataId) return json({ received: true });
  if (!/^order/i.test(type) || !/^[A-Za-z0-9_-]{6,64}$/.test(dataId)) {
    await rpc('svc_record_event', {
      p_event_id: `mp:${type || 'sem-tipo'}:${dataId}:${body?.action ?? ''}`.slice(0, 200), p_event: type || 'desconhecido',
      p_object_id: dataId.slice(0, 100), p_payload: body,
    });
    return json({ received: true });
  }
  background(syncOrder(dataId, 'notificação'));
  return json({ received: true });
}

async function routine(): Promise<Response> {
  const begin = await rpc('svc_routine_begin', {});
  if (!begin?.ok) return json({ ok: true, skipped: true });
  const summary: J = { expired: 0, cancelled: 0, refunds: 0, polls: 0, payoutsReady: 0, payoutsToPay: 0, mercadopago: Boolean(MP_TOKEN) };
  try {
    const w = await rpc('svc_due_work', {});
    summary.expired = w.expired;
    summary.payoutsReady = w.payoutsReady;
    summary.payoutsToPay = w.payoutsToPay;
    summary.payoutsBlocked = w.payoutsBlocked;
    if (MP_TOKEN) {
      for (const c of w.cancels ?? []) { await cancelOrder(c.chargeId, c.mpOrderId); summary.cancelled++; }
      for (const f of w.refunds ?? []) { await sendRefund(f.chargeId); summary.refunds++; }
      for (const p of w.polls ?? []) {
        try { await syncOrder(p.mpOrderId, 'rotina'); summary.polls++; } catch (e) { console.error('rotina: consulta', String((e as Error).message)); }
      }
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
  const out: J = { ok: true, env: ENV, configured: { accessToken: Boolean(MP_TOKEN), webhookSecret: Boolean(WEBHOOK_SECRET) } };
  try { out.db = await rpc('svc_health', {}); } catch (e) { out.ok = false; out.db = { error: String((e as Error).message).slice(0, 200) }; }
  if (out.db?.env && out.db.env !== ENV) {
    out.warning = `Banco em "${out.db.env}" e função em "${ENV}": use billing.definir_ambiente() ou o segredo MERCADOPAGO_ENV`;
  }
  if (MP_TOKEN) {
    try {
      const me = await mp('GET', '/users/me');
      out.mercadopago = { reachable: true, siteId: me?.site_id ?? null };
      if (me?.site_id && me.site_id !== 'MLB') out.warning = 'A conta do Mercado Pago não é do Brasil (site_id diferente de MLB)';
    } catch (e) {
      out.mercadopago = { reachable: false, status: e instanceof MpError ? e.status : null };
    }
  }
  return json(out);
}

// ─── Roteamento ──────────────────────────────────────────────────────────────
Deno.serve(async (req: Request) => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: CORS });
  const path = (new URL(req.url).pathname.match(/\/pagamentos(\/.*)?$/)?.[1] ?? '/').replace(/\/+$/, '') || '/';
  try {
    if (path === '/webhook' && req.method === 'POST') return await webhook(req);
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
    return fail('not_found', 'Rota não encontrada', 404);
  } catch (e) {
    console.error('erro', path, String((e as Error).message));
    return json({ ok: false, code: 'internal', error: 'Erro interno. Tente de novo em instantes; nada foi cobrado em duplicidade.' }, 500);
  }
});
