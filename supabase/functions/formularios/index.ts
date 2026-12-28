// Trekko: função "formularios" (Supabase Edge Function, Deno). Sem dependências externas.
//
// RECONSTRUÇÃO: a versão em produção foi publicada pelo painel em 10/12/2026 e o arquivo não chegou ao GitHub.
// Este código atende ao mesmo contrato e serve para montar um ambiente novo. Antes de publicar em produção,
// baixe a versão de lá e compare (docs/operacao/banco-e-funcoes.md).
//
//   POST /enviar   recebe um formulário do site (JSON em text/plain)
//   POST /rotina   manda os avisos que ficaram pendentes (pg_cron a cada 15 min)
//   GET  /saude    diagnóstico sem dados pessoais
//
// Segredos: RESEND_API_KEY. SITE_ORIGENS (opcional) lista origens extras, separadas por vírgula, para homologação.

const SB_URL = (Deno.env.get('SUPABASE_URL') ?? '').replace(/\/$/, '');
const SB_SERVICE = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY') ?? '';
const RESEND = (Deno.env.get('RESEND_API_KEY') ?? '').trim();
const RESEND_URL = (Deno.env.get('RESEND_BASE_URL') ?? 'https://api.resend.com').replace(/\/$/, '');
const ORIGENS = new Set(['https://www.trekko.com.br', 'https://trekko.com.br', ...(Deno.env.get('SITE_ORIGENS') ?? '').split(',').map((x) => x.trim()).filter(Boolean)]);
const LIMITE_CORPO = 32 * 1024;

type Campos = Record<string, string | string[]>;
interface Regra { obrigatorio?: boolean; max: number; formato?: RegExp; erro?: string; opcoes?: string[] }
const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const comum = { nome: { obrigatorio: true, max: 160 }, email: { obrigatorio: true, max: 200, formato: EMAIL, erro: 'Confira o e-mail.' }, whatsapp: { max: 30 } };
const REGRAS: Record<string, Record<string, Regra>> = {
  contato: {
    nome: comum.nome, email: comum.email, mensagem: { obrigatorio: true, max: 4000 },
    categoria: { obrigatorio: true, max: 40, opcoes: ['sou-trilheiro', 'duvida-trilha', 'reportar-trilha', 'sou-guia', 'reportar-perfil', 'duvida-comercial', 'outro'] },
  },
  dados: {
    nome_completo: comum.nome, email: comum.email, whatsapp: comum.whatsapp, link_perfil: { max: 300 }, mensagem: { obrigatorio: true, max: 4000 },
    tipo_solicitacao: { obrigatorio: true, max: 40, opcoes: ['remover-perfil', 'corrigir-informacao', 'atualizar-perfil', 'informar-problema'] },
  },
  ativar_perfil: {
    nome: comum.nome, email: comum.email, whatsapp: { ...comum.whatsapp, obrigatorio: true }, cadastur: { obrigatorio: true, max: 3, opcoes: ['sim', 'nao'] },
    cadastur_numero: { max: 30 }, estado: { obrigatorio: true, max: 2, formato: /^[A-Z]{2}$/ }, cidade: { obrigatorio: true, max: 120 }, regiao: { obrigatorio: true, max: 300 },
    trilhas: { obrigatorio: true, max: 2000 }, descricao: { obrigatorio: true, max: 3000 }, especialidades: { max: 60 }, instagram: { max: 100 },
    site: { max: 300, formato: /^https?:\/\//, erro: 'O endereço precisa começar com http.' },
  },
};

export function validar(tipo: string, bruto: Record<string, unknown>): { campos: Campos; erros: Record<string, string> } {
  const campos: Campos = {}, erros: Record<string, string> = {};
  for (const [nome, r] of Object.entries(REGRAS[tipo])) {
    const v = bruto[nome];
    if (Array.isArray(v)) { campos[nome] = v.slice(0, 20).map((x) => String(x).trim().slice(0, r.max)); continue; }
    const t = typeof v === 'string' ? v.trim() : '';
    if (!t) { if (r.obrigatorio) erros[nome] = 'Preencha este campo.'; continue; }
    if (t.length > r.max) erros[nome] = `Use no máximo ${r.max} caracteres.`;
    else if ((r.formato && !r.formato.test(t)) || (r.opcoes && !r.opcoes.includes(t))) erros[nome] = r.erro ?? 'Escolha uma opção válida.';
    else campos[nome] = t;
  }
  return { campos, erros };
}
function assunto(tipo: string, c: Campos) {
  if (tipo === 'contato') return `Contato via site Trekko: ${c.categoria}`;
  if (tipo === 'dados') return `Solicitação de dados - Trekko: ${c.tipo_solicitacao}`;
  return `Novo cadastro de guia - Trekko: ${c.nome} (${c.cidade}/${c.estado})`;
}

async function rpc(fn: string, args: Record<string, unknown> = {}) {
  const r = await fetch(`${SB_URL}/rest/v1/rpc/${fn}`, {
    method: 'POST', headers: { apikey: SB_SERVICE, Authorization: `Bearer ${SB_SERVICE}`, 'Content-Type': 'application/json' },
    body: JSON.stringify(args), signal: AbortSignal.timeout(15000),
  });
  if (!r.ok) throw new Error(`rpc ${fn}: ${r.status}`);
  const t = await r.text();
  return t ? JSON.parse(t) : null;
}
async function avisar(): Promise<number> {
  if (!RESEND) return 0;
  const fila = await rpc('svc_form_notices_claim', { p_limite: 10 });
  let enviados = 0;
  for (const m of fila) {
    const linhas = Object.entries(m.campos).map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`);
    try {
      const r = await fetch(`${RESEND_URL}/emails`, {
        method: 'POST', headers: { Authorization: `Bearer ${RESEND}`, 'Content-Type': 'application/json', 'Idempotency-Key': m.chave }, signal: AbortSignal.timeout(15000),
        body: JSON.stringify({ from: m.de, to: [m.para], reply_to: m.email, subject: String(m.assunto).replace(/[\r\n]+/g, ' '), text: `${linhas.join('\n')}\n\nPágina: ${m.pagina ?? ''}\nMensagem ${m.id}, recebida em ${m.criada_em}` }),
      });
      const j = await r.json().catch(() => ({}));
      await rpc('svc_form_notice_result', { p_id: m.id, p_ok: r.ok, p_resend_id: j?.id ?? null, p_erro: r.ok ? null : `HTTP ${r.status}`, p_definitivo: r.status >= 400 && r.status < 500 && r.status !== 429 });
      if (r.ok) enviados++;
    } catch (e) {
      await rpc('svc_form_notice_result', { p_id: m.id, p_ok: false, p_resend_id: null, p_erro: (e as Error).name, p_definitivo: false });
    }
  }
  return enviados;
}

export async function tratar(req: Request): Promise<Response> {
  const origem = req.headers.get('origin');
  const permitida = !origem || ORIGENS.has(origem) || /^http:\/\/localhost(:\d+)?$/.test(origem);
  const cab: Record<string, string> = { 'Content-Type': 'application/json; charset=utf-8', Vary: 'Origin', 'Cache-Control': 'no-store' };
  if (origem && permitida) cab['Access-Control-Allow-Origin'] = origem;
  const json = (b: unknown, status = 200) => new Response(JSON.stringify(b), { status, headers: cab });
  const rota = new URL(req.url).pathname.split('/').pop();
  try {
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: { ...cab, 'Access-Control-Allow-Methods': 'POST', 'Access-Control-Allow-Headers': 'content-type' } });
    if (req.method === 'GET' && rota === 'saude') return json({ ...(await rpc('svc_form_health')), resend: !!RESEND });
    if (req.method !== 'POST') return json({ ok: false, code: 'metodo' }, 405);
    if (rota === 'rotina') return json({ ok: true, enviados: await avisar() });
    if (rota !== 'enviar') return json({ ok: false, code: 'rota' }, 404);
    if (!permitida) return json({ ok: false, code: 'origem' }, 403);
    const texto = await req.text();
    if (texto.length > LIMITE_CORPO) return json({ ok: false, code: 'tamanho' }, 413);
    let b: { tipo?: string; campos?: Record<string, unknown>; pagina?: string; _honey?: string };
    try { b = JSON.parse(texto); } catch { return json({ ok: false, code: 'invalido' }, 400); }
    if (!b.tipo || !Object.hasOwn(REGRAS, b.tipo) || typeof b.campos !== 'object' || !b.campos) return json({ ok: false, code: 'invalido' }, 400);
    if (b._honey) return json({ ok: true });
    const { campos, erros } = validar(b.tipo, b.campos);
    if (Object.keys(erros).length) return json({ ok: false, code: 'validacao', campos: erros }, 400);
    const r = await rpc('svc_form_submit', {
      p_tipo: b.tipo, p_nome: campos.nome ?? campos.nome_completo, p_email: campos.email, p_assunto: assunto(b.tipo, campos), p_campos: campos,
      p_pagina: String(b.pagina ?? ''), p_ip: (req.headers.get('x-forwarded-for') ?? '').split(',')[0].trim(), p_agente: req.headers.get('user-agent') ?? '',
    });
    if (r.ok && !r.repetida) {
      const p = avisar().catch((e) => console.error('aviso', String(e)));
      const rt = (globalThis as { EdgeRuntime?: { waitUntil(p: Promise<unknown>): void } }).EdgeRuntime;
      if (rt) rt.waitUntil(p); else await p;
    }
    return json({ ok: r.ok, code: r.code }, r.ok ? 200 : r.code === 'limite' ? 429 : 400);
  } catch (e) {
    console.error(rota, String(e));
    return json({ ok: false, code: 'servidor' }, 500);
  }
}
if (import.meta.main) Deno.serve(tratar);
