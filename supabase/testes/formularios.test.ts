// deno test --allow-net=127.0.0.1 --allow-env supabase/testes/formularios.test.ts
// Usa o banco local (subir-banco.sh) e o Supabase falso (pagamentos/fake_supabase.py). O Resend é imitado aqui.
Deno.env.set('SUPABASE_URL', 'http://127.0.0.1:54321');
Deno.env.set('SUPABASE_SERVICE_ROLE_KEY', 'service-role-test-key');
Deno.env.set('RESEND_API_KEY', 'chave-de-teste');
Deno.env.set('RESEND_BASE_URL', 'http://127.0.0.1:54350');
Deno.env.set('SITE_ORIGENS', 'https://previa.exemplo');
const { tratar } = await import('../functions/formularios/index.ts');

const igual = (a: unknown, b: unknown, m = '') => { if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error(`${m} esperado ${JSON.stringify(b)}, veio ${JSON.stringify(a)}`); };
const emails: { corpo: Record<string, string>; chave: string }[] = [];
let resposta = 200;
const srv = Deno.serve({ port: 54350, hostname: '127.0.0.1', onListen() {} }, async (r) => { emails.push({ corpo: await r.json(), chave: r.headers.get('idempotency-key')! }); return Response.json({ id: 'msg_teste' }, { status: resposta }); });
let ip = Math.floor(Math.random() * 1e6);
const enviar = (b: unknown, h: Record<string, string> = {}) => tratar(new Request('http://x/formularios/enviar', { method: 'POST', body: typeof b === 'string' ? b : JSON.stringify(b), headers: { 'content-type': 'text/plain', origin: 'https://www.trekko.com.br', 'x-forwarded-for': `ip-${ip++}`, ...h } }));
const contato = (x = {}) => ({ tipo: 'contato', pagina: '/contato/', campos: { nome: 'Ana', email: `a${ip}@exemplo.com`, categoria: 'outro', mensagem: `oi ${ip}`, ...x } });

Deno.test({ name: 'formularios', sanitizeOps: false, sanitizeResources: false, async fn(t) {
  await t.step('contato válido é gravado e avisado, com resposta para quem escreveu', async () => {
    const b = contato(), r = await enviar(b); igual(r.status, 200); igual((await r.json()).ok, true);
    const e = emails.at(-1)!; igual(e.corpo.reply_to, b.campos.email); igual(e.corpo.subject, 'Contato via site Trekko: outro');
    igual(r.headers.get('access-control-allow-origin'), 'https://www.trekko.com.br');
  });
  await t.step('campos inválidos voltam com o erro de cada um', async () => {
    const r = await enviar(contato({ email: 'ana', mensagem: '', categoria: 'inventada' })); igual(r.status, 400);
    igual(Object.keys((await r.json()).campos).sort(), ['categoria', 'email', 'mensagem']);
  });
  await t.step('campo que não existe no formulário é ignorado', async () => { igual((await enviar(contato({ admin: 'sim' }))).status, 200); igual(String(emails.at(-1)!.corpo.text).includes('admin'), false); });
  await t.step('isca preenchida finge sucesso e não grava', async () => { const n = emails.length; igual((await (await enviar({ ...contato(), _honey: 'x' })).json()).ok, true); igual(emails.length, n); });
  await t.step('origem de fora é recusada; a prévia configurada passa', async () => { igual((await enviar(contato(), { origin: 'https://outro.site' })).status, 403); igual((await enviar(contato(), { origin: 'https://previa.exemplo' })).status, 200); });
  await t.step('corpo grande, JSON quebrado e tipo desconhecido', async () => { igual((await enviar('x'.repeat(40000))).status, 413); igual((await enviar('{')).status, 400); igual((await enviar({ tipo: 'toString', campos: {} })).status, 400); });
  await t.step('Resend fora do ar: a mensagem fica gravada e a pessoa vê sucesso', async () => { resposta = 500; igual((await enviar(contato())).status, 200); resposta = 200; });
  await t.step('saúde não expõe dados pessoais', async () => { const j = await (await tratar(new Request('http://x/formularios/saude'))).json(); igual(Object.keys(j).sort(), ['avisos_ligados', 'avisos_pendentes', 'ok', 'resend']); });
  await srv.shutdown();
} });
