// Trekko — função "formularios" (Supabase Edge Function, Deno). Sem dependências externas.
//
// Recebe os 3 formulários do site, grava cada mensagem no banco (esquema privado "forms")
// e avisa o contato@ por e-mail pelo Resend. Substitui o FormSubmit (fora do ar desde 7/12/2026).
//
// Rotas (https://<projeto>.supabase.co/functions/v1/formularios/...):
//   POST /enviar   {tipo, campos, pagina?, _honey?}   grava a mensagem e dispara o aviso
//                  tipo: contato | ativar_perfil | dados
//   POST /rotina   tenta de novo os avisos que não saíram (pg_cron a cada 15 min; idempotente)
//   GET  /saude    diagnóstico sem dados pessoais
//
// Publicar com "Verify JWT" desligado: o site chama sem login.
// Segredo (Supabase → Edge Functions → Secrets), colocado pelo dono da conta:
//   RESEND_API_KEY   sem ele as mensagens ficam guardadas e os avisos esperam na fila
// O Supabase já fornece SUPABASE_URL e SUPABASE_SERVICE_ROLE_KEY.
// Remetente e destinatário dos avisos ficam em forms.settings (notify_from, notify_to).

const SB_URL = (Deno.env.get('SUPABASE_URL') ?? '').replace(/\/$/, '');
const SB_SERVICE = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY') ?? '';
const RESEND_KEY = (Deno.env.get('RESEND_API_KEY') ?? '').trim();
const RESEND_URL = (Deno.env.get('RESEND_BASE_URL') ?? 'https://api.resend.com').replace(/\/$/, '');

// deno-lint-ignore no-explicit-any
type J = any;

// ─── CORS: só as páginas do Trekko (e testes locais) ────────────────────────
const ORIGENS = new Set(['https://trekko.com.br', 'https://www.trekko.com.br']);
function cors(req: Request): Record<string, string> {
  const o = req.headers.get('origin') ?? '';
  const ok = ORIGENS.has(o) || /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(o);
  return {
    'Access-Control-Allow-Origin': ok ? o : 'https://trekko.com.br',
    'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
    'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
    'Access-Control-Max-Age': '86400',
    'Vary': 'Origin',
  };
}
function json(req: Request, body: J, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status, headers: { ...cors(req), 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' },
  });
}

function background(p: Promise<unknown>) {
  const rt = (globalThis as J).EdgeRuntime;
  const safe = p.catch((e) => console.error('formularios: segundo plano', String(e)));
  if (rt?.waitUntil) rt.waitUntil(safe);
  return safe;
}

// ─── Banco (PostgREST RPC com a service_role) ───────────────────────────────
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

// ─── Formulários: campos aceitos e regras ───────────────────────────────────
const UFS = ['AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', 'MG', 'PA', 'PB', 'PR',
  'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO'];
const CATEGORIAS: Record<string, string> = {
  'sou-trilheiro': 'Sou trilheiro — tenho uma dúvida',
  'sou-guia': 'Sou guia — quero ativar meu perfil',
  'atualizar-dados': 'Quero atualizar meus dados de guia',
  'remover-dados': 'Quero remover meus dados',
  'duvida-trilha': 'Tenho uma dúvida sobre uma trilha',
  'duvida-comercial': 'Tenho uma dúvida comercial',
  'reportar-trilha': 'Reportar erro em uma trilha',
  'reportar-perfil': 'Reportar problema em um perfil de guia',
  'outro': 'Outro assunto',
};
const SOLICITACOES: Record<string, string> = {
  'atualizar-perfil': 'Atualizar perfil',
  'ativar-perfil': 'Ativar perfil',
  'remover-perfil': 'Remover perfil',
  'corrigir-informacao': 'Corrigir informação incorreta',
  'informar-problema': 'Informar problema no perfil',
};
const ESPECIALIDADES = ['Travessias', 'Cachoeiras', 'Montanhismo', 'Trekking', 'Observação de aves',
  'Turismo de aventura', 'Ecoturismo', 'Rapel'];

type Campo = {
  k: string; rotulo: string; obrig?: boolean; min?: number; max: number;
  tipo?: 'texto' | 'linha' | 'email' | 'tel' | 'opcao' | 'lista';
  opcoes?: string[] | Record<string, string>;
  msg?: string;
};
type Form = { titulo: string; nome: string; email: string; campos: Campo[]; assunto: (c: Record<string, J>) => string };

const FORMS: Record<string, Form> = {
  contato: {
    titulo: 'Contato via site Trekko',
    nome: 'nome', email: 'email',
    campos: [
      { k: 'categoria', rotulo: 'Assunto', obrig: true, max: 40, tipo: 'opcao', opcoes: CATEGORIAS, msg: 'Selecione um assunto.' },
      { k: 'nome', rotulo: 'Nome', obrig: true, min: 2, max: 200, tipo: 'linha', msg: 'Informe seu nome.' },
      { k: 'email', rotulo: 'E-mail', obrig: true, max: 254, tipo: 'email', msg: 'Informe um e-mail válido.' },
      { k: 'mensagem', rotulo: 'Mensagem', obrig: true, min: 5, max: 5000, msg: 'Escreva sua mensagem (mínimo de 5 caracteres).' },
    ],
    assunto: (c) => CATEGORIAS[c.categoria] ?? c.categoria,
  },
  ativar_perfil: {
    titulo: 'Novo cadastro de guia - Trekko',
    nome: 'nome', email: 'email',
    campos: [
      { k: 'nome', rotulo: 'Nome completo', obrig: true, min: 2, max: 200, tipo: 'linha', msg: 'Informe seu nome completo' },
      { k: 'email', rotulo: 'E-mail', obrig: true, max: 254, tipo: 'email', msg: 'Informe um e-mail válido' },
      { k: 'whatsapp', rotulo: 'WhatsApp', obrig: true, max: 30, tipo: 'tel', msg: 'Informe seu WhatsApp com DDD' },
      { k: 'estado', rotulo: 'Estado', obrig: true, max: 2, tipo: 'opcao', opcoes: UFS, msg: 'Selecione seu estado' },
      { k: 'cidade', rotulo: 'Cidade base', obrig: true, min: 2, max: 120, tipo: 'linha', msg: 'Informe sua cidade base' },
      { k: 'regiao', rotulo: 'Região de atuação', obrig: true, min: 2, max: 300, tipo: 'linha', msg: 'Informe sua região de atuação' },
      { k: 'cadastur', rotulo: 'Tem Cadastur', max: 3, tipo: 'opcao', opcoes: { sim: 'Sim', nao: 'Não' } },
      { k: 'cadastur_numero', rotulo: 'Número do Cadastur', max: 60, tipo: 'linha' },
      { k: 'trilhas', rotulo: 'Trilhas e regiões atendidas', obrig: true, min: 2, max: 3000, msg: 'Informe as principais trilhas ou regiões atendidas' },
      { k: 'descricao', rotulo: 'Descrição profissional', obrig: true, min: 2, max: 5000, msg: 'Adicione uma descrição profissional' },
      { k: 'instagram', rotulo: 'Instagram', max: 100, tipo: 'linha' },
      { k: 'site', rotulo: 'Site', max: 300, tipo: 'linha' },
      { k: 'especialidades', rotulo: 'Especialidades', max: 300, tipo: 'lista', opcoes: ESPECIALIDADES },
    ],
    assunto: (c) => `Cadastro de guia — ${c.cidade}/${c.estado}`,
  },
  dados: {
    titulo: 'Solicitação de dados - Trekko',
    nome: 'nome_completo', email: 'email',
    campos: [
      { k: 'tipo_solicitacao', rotulo: 'Tipo de solicitação', obrig: true, max: 40, tipo: 'opcao', opcoes: SOLICITACOES, msg: 'Selecione o tipo de solicitação.' },
      { k: 'nome_completo', rotulo: 'Nome completo', obrig: true, min: 2, max: 200, tipo: 'linha', msg: 'Informe seu nome completo.' },
      { k: 'email', rotulo: 'E-mail', obrig: true, max: 254, tipo: 'email', msg: 'Informe um e-mail válido.' },
      { k: 'whatsapp', rotulo: 'WhatsApp', max: 30, tipo: 'tel', msg: 'Informe o WhatsApp com DDD ou deixe em branco.' },
      { k: 'link_perfil', rotulo: 'Link do perfil no Trekko', max: 300, tipo: 'linha' },
      { k: 'mensagem', rotulo: 'Solicitação', obrig: true, min: 10, max: 5000, msg: 'Descreva sua solicitação (mínimo de 10 caracteres).' },
    ],
    assunto: (c) => SOLICITACOES[c.tipo_solicitacao] ?? c.tipo_solicitacao,
  },
};

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function limpo(v: unknown, linha: boolean): string {
  let s = typeof v === 'string' ? v : (typeof v === 'number' ? String(v) : '');
  s = s.normalize('NFC').replace(/\r\n?/g, '\n');
  // tira caracteres de controle (mantém quebra de linha e tab nos textos longos)
  // deno-lint-ignore no-control-regex
  s = s.replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, '');
  if (linha) s = s.replace(/\s+/g, ' ');
  return s.trim();
}

function validar(f: Form, entrada: Record<string, J>): { campos: Record<string, J>; erros: Record<string, string> } {
  const campos: Record<string, J> = {};
  const erros: Record<string, string> = {};
  for (const c of f.campos) {
    const bruto = entrada?.[c.k];
    if (c.tipo === 'lista') {
      const itens = (Array.isArray(bruto) ? bruto : String(bruto ?? '').split('|'))
        .map((x) => limpo(x, true)).filter(Boolean);
      const validos = [...new Set(itens.filter((x) => (c.opcoes as string[]).includes(x)))];
      if (validos.length) campos[c.k] = validos;
      continue;
    }
    const v = limpo(bruto, c.tipo !== undefined && c.tipo !== 'texto');
    if (!v) {
      if (c.obrig) erros[c.k] = c.msg ?? `Preencha: ${c.rotulo}`;
      continue;
    }
    let ok = v.length <= c.max && v.length >= (c.min ?? 1);
    if (ok && c.tipo === 'email') ok = EMAIL_RE.test(v);
    if (ok && c.tipo === 'tel') { const d = v.replace(/\D/g, '').length; ok = d >= 8 && d <= 15; }
    if (ok && c.tipo === 'opcao') {
      const op = c.opcoes!;
      ok = Array.isArray(op) ? op.includes(v) : Object.prototype.hasOwnProperty.call(op, v);
    }
    if (!ok) { erros[c.k] = c.msg ?? `Confira: ${c.rotulo}`; continue; }
    campos[c.k] = c.tipo === 'email' ? v.toLowerCase() : v;
  }
  return { campos, erros };
}

function ipDe(req: Request): string {
  const h = req.headers;
  return (h.get('cf-connecting-ip') || (h.get('x-forwarded-for') ?? '').split(',')[0] || h.get('x-real-ip') || '').trim();
}

// ─── POST /enviar ───────────────────────────────────────────────────────────
async function enviar(req: Request): Promise<Response> {
  const raw = await req.text();
  if (raw.length > 40000) return json(req, { ok: false, code: 'tamanho', error: 'Mensagem grande demais.' }, 413);
  let body: J;
  try { body = JSON.parse(raw); } catch { return json(req, { ok: false, code: 'json', error: 'Envio inválido.' }, 400); }
  if (!body || typeof body !== 'object') return json(req, { ok: false, code: 'json', error: 'Envio inválido.' }, 400);

  const f = FORMS[String(body.tipo ?? '')];
  if (!f) return json(req, { ok: false, code: 'tipo', error: 'Formulário desconhecido.' }, 400);

  // campo-isca: só robôs preenchem. Responde como se tivesse dado certo e não grava nada.
  const isca = body._honey ?? body.campos?._honey;
  if (typeof isca === 'string' && isca.trim() !== '') return json(req, { ok: true, id: 0 });

  const { campos, erros } = validar(f, body.campos ?? {});
  if (Object.keys(erros).length) {
    return json(req, { ok: false, code: 'validacao', error: 'Confira os campos destacados.', campos: erros }, 400);
  }

  const r = await rpc('svc_form_submit', {
    p_tipo: body.tipo,
    p_nome: campos[f.nome],
    p_email: campos[f.email],
    p_assunto: f.assunto(campos),
    p_campos: campos,
    p_pagina: limpo(body.pagina, true).slice(0, 300),
    p_ip: ipDe(req),
    p_agente: (req.headers.get('user-agent') ?? '').slice(0, 300),
  });
  if (!r?.ok) {
    if (r?.code === 'limite') {
      return json(req, { ok: false, code: 'limite',
        error: 'Recebemos várias mensagens suas em pouco tempo. Tente de novo mais tarde ou escreva para contato@trekko.com.br.' }, 429);
    }
    return json(req, { ok: false, code: r?.code ?? 'erro', error: 'Confira os campos e tente de novo.' }, 400);
  }
  console.log(`formularios: mensagem ${r.id} (${body.tipo})${r.duplicate ? ' repetida' : ''}`);
  if (RESEND_KEY && !r.duplicate) background(avisar(r.id));
  return json(req, { ok: true, id: r.id });
}

// ─── Aviso por e-mail (Resend) ──────────────────────────────────────────────
const esc = (s: string) => s.replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]!));

function legivel(c: Campo, v: J): string {
  if (Array.isArray(v)) return v.join(', ');
  if (c.tipo === 'opcao' && c.opcoes && !Array.isArray(c.opcoes)) return c.opcoes[v] ?? String(v);
  return String(v);
}

function montarEmail(m: J) {
  const f = FORMS[m.tipo];
  const quando = new Intl.DateTimeFormat('pt-BR', { timeZone: 'America/Sao_Paulo', dateStyle: 'short', timeStyle: 'short' })
    .format(new Date(m.criada_em));
  const linhas = f.campos
    .filter((c) => m.campos?.[c.k] !== undefined && String(m.campos[c.k]).trim() !== '')
    .map((c) => [c.rotulo, legivel(c, m.campos[c.k])]);
  const sufixo = m.tipo === 'ativar_perfil'
    ? `${m.nome} (${m.campos?.cidade ?? ''}/${m.campos?.estado ?? ''})`
    : `${m.assunto ? m.assunto + ' — ' : ''}${m.nome}`;
  const subject = `${f.titulo}: ${sufixo}`.slice(0, 180);
  const rodape = `Mensagem nº ${m.id}, recebida em ${quando} (horário de Brasília)` +
    (m.pagina ? ` pela página ${m.pagina}` : '') + '. Responda este e-mail para falar direto com quem escreveu.';
  const html = `<!doctype html><html><body style="font-family:Arial,Helvetica,sans-serif;color:#1f2937;line-height:1.5">
<h2 style="font-size:18px;margin:0 0 12px">${esc(f.titulo)}</h2>
<table cellpadding="8" cellspacing="0" style="border-collapse:collapse;max-width:640px;width:100%">
${linhas.map(([k, v]) => `<tr><th align="left" valign="top" style="border-bottom:1px solid #e5e7eb;width:34%;font-size:14px;color:#374151">${esc(k)}</th><td style="border-bottom:1px solid #e5e7eb;font-size:14px;white-space:pre-wrap">${esc(v)}</td></tr>`).join('\n')}
</table>
<p style="font-size:12px;color:#6b7280;margin-top:16px">${esc(rodape)}<br>Todas as mensagens: Supabase → SQL Editor → <code>select * from forms.caixa;</code></p>
</body></html>`;
  const text = `${f.titulo}\n\n${linhas.map(([k, v]) => `${k}: ${v}`).join('\n')}\n\n${rodape}\nTodas as mensagens: Supabase → SQL Editor → select * from forms.caixa;`;
  return { subject, html, text };
}

async function enviarResend(m: J, to: string, from: string): Promise<{ ok: boolean; id?: string; error?: string; certo: boolean }> {
  const { subject, html, text } = montarEmail(m);
  try {
    const r = await fetch(`${RESEND_URL}/emails`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${RESEND_KEY}`, 'Content-Type': 'application/json', 'Idempotency-Key': m.aviso_chave },
      body: JSON.stringify({ from, to: [to], subject, html, text, reply_to: m.email, tags: [{ name: 'formulario', value: m.tipo }] }),
      signal: AbortSignal.timeout(15000),
    });
    const t = await r.text();
    let d: J = null;
    try { d = t ? JSON.parse(t) : null; } catch { /* corpo não é JSON */ }
    if (r.ok && d?.id) return { ok: true, id: String(d.id), certo: true };
    // 4xx: o Resend recusou (chave, domínio, dados) → próxima tentativa com chave nova.
    // 5xx: resultado incerto → repete com a mesma chave (o Resend não duplica).
    return { ok: false, error: `${r.status} ${d?.message ?? d?.name ?? t.slice(0, 200)}`, certo: r.status < 500 };
  } catch (e) {
    return { ok: false, error: String((e as Error)?.message ?? e).slice(0, 200), certo: false };
  }
}

async function processar(claim: J): Promise<{ enviados: number; falhas: number }> {
  let enviados = 0, falhas = 0;
  for (const m of claim?.items ?? []) {
    const r = await enviarResend(m, claim.to, claim.from);
    await rpc('svc_form_notice_result', { p_id: m.id, p_ok: r.ok, p_email_id: r.id ?? null, p_error: r.error ?? null, p_certo: r.certo });
    if (r.ok) enviados++;
    else { falhas++; console.error(`formularios: aviso da mensagem ${m.id} falhou (tentativa ${m.aviso_tentativas}): ${r.error}`); }
  }
  return { enviados, falhas };
}

async function avisar(id: number) {
  const claim = await rpc('svc_form_notices_claim', { p_id: id, p_limit: 1 });
  if (claim?.ligado) await processar(claim);
}

// ─── POST /rotina ───────────────────────────────────────────────────────────
async function rotina(req: Request): Promise<Response> {
  if (!RESEND_KEY) return json(req, { ok: true, resend: false, enviados: 0, falhas: 0 });
  const claim = await rpc('svc_form_notices_claim', { p_id: null, p_limit: 10 });
  if (!claim?.ligado) return json(req, { ok: true, resend: true, ligado: false, enviados: 0, falhas: 0 });
  const r = await processar(claim);
  return json(req, { ok: true, resend: true, ligado: true, ...r });
}

// ─── GET /saude ─────────────────────────────────────────────────────────────
async function saude(req: Request): Promise<Response> {
  const h = await rpc('svc_form_health');
  return json(req, { ok: true, resend: Boolean(RESEND_KEY), ...h });
}

// ─── Roteamento ─────────────────────────────────────────────────────────────
Deno.serve(async (req: Request) => {
  if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors(req) });
  const path = (new URL(req.url).pathname.match(/\/formularios(\/.*)?$/)?.[1] ?? '/').replace(/\/+$/, '') || '/';
  try {
    if (path === '/enviar' && req.method === 'POST') return await enviar(req);
    if (path === '/rotina') return await rotina(req);
    if (path === '/saude') return await saude(req);
    return json(req, { ok: false, code: 'rota', error: 'Rota desconhecida.' }, 404);
  } catch (e) {
    console.error('formularios: erro', String((e as Error)?.message ?? e));
    return json(req, { ok: false, code: 'erro', error: 'Não foi possível registrar agora.' }, 500);
  }
});
