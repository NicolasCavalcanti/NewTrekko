// deno test --allow-net=127.0.0.1 --allow-env supabase/testes/formularios.test.ts
// Usa o banco local (subir-banco.sh) e o Supabase falso (pagamentos/fake_supabase.py). O Resend é imitado aqui.
Deno.env.set('SUPABASE_URL', 'http://127.0.0.1:54321');
Deno.env.set('SUPABASE_SERVICE_ROLE_KEY', 'service-role-test-key');
Deno.env.set('RESEND_API_KEY', 'chave-de-teste');
Deno.env.set('RESEND_BASE_URL', 'http://127.0.0.1:54350');
// A função chama Deno.serve ao carregar: aqui guardamos o tratador em vez de abrir a porta
const abrir = Deno.serve.bind(Deno);
let tratar: (r: Request) => Promise<Response>;
// deno-lint-ignore no-explicit-any
(Deno as any).serve = (h: any) => { tratar = h; };
await import('../functions/formularios/index.ts');
const ate = async (f: () => boolean) => { for (let i = 0; i < 100 && !f(); i++) await new Promise((r) => setTimeout(r, 20)); };

const igual = (a: unknown, b: unknown, m = '') => { if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error(`${m} esperado ${JSON.stringify(b)}, veio ${JSON.stringify(a)}`); };
const emails: { corpo: Record<string, string>; chave: string }[] = [];
let resposta = 200;
const srv = abrir({ port: 54350, hostname: '127.0.0.1', onListen() {} }, async (r) => { emails.push({ corpo: await r.json(), chave: r.headers.get('idempotency-key')! }); return Response.json({ id: 'msg_teste' }, { status: resposta }); });
let ip = Math.floor(Math.random() * 1e6);
const enviar = (b: unknown, h: Record<string, string> = {}) => tratar(new Request('http://x/formularios/enviar', { method: 'POST', body: typeof b === 'string' ? b : JSON.stringify(b), headers: { 'content-type': 'text/plain', origin: 'https://www.trekko.com.br', 'x-forwarded-for': `ip-${ip++}`, ...h } }));
const contato = (x = {}) => ({ tipo: 'contato', pagina: '/contato/', campos: { nome: 'Ana', email: `a${ip}@exemplo.com`, categoria: 'outro', mensagem: `mensagem ${ip}`, ...x } });

Deno.test({ name: 'formularios', sanitizeOps: false, sanitizeResources: false, async fn(t) {
  await t.step('contato válido é gravado e avisado, com resposta para quem escreveu', async () => {
    const b = contato(), r = await enviar(b); igual(r.status, 200); igual((await r.json()).ok, true);
    await ate(() => emails.length > 0);
    const e = emails.at(-1)!; igual(e.corpo.reply_to, b.campos.email); igual(e.corpo.subject, 'Contato via site Trekko: Outro assunto — Ana');
    igual(r.headers.get('access-control-allow-origin'), 'https://www.trekko.com.br');
  });
  await t.step('campos inválidos voltam com o erro de cada um', async () => {
    const r = await enviar(contato({ email: 'ana', mensagem: '', categoria: 'inventada' })); igual(r.status, 400);
    igual(Object.keys((await r.json()).campos).sort(), ['categoria', 'email', 'mensagem']);
  });
  await t.step('toda opção que o site oferece é aceita', async () => {
    const { FORMULARIOS } = await import('../../src/lib/formularios.ts');
    const texto: Record<string, string> = { email: 'guia@exemplo.com', tel: '(31) 99999-0000', url: 'https://exemplo.com', text: 'Texto de teste', textarea: 'Texto de teste mais longo' };
    for (const f of Object.values(FORMULARIOS)) {
      const base = Object.fromEntries(f.campos.map((c) => [c.nome, c.opcoes ? (c.tipo === 'checkbox' ? c.opcoes.map((o) => o[0]) : c.opcoes[0][0]) : texto[c.tipo]]));
      for (const c of f.campos.filter((x) => x.opcoes && x.tipo !== 'checkbox')) for (const [v] of c.opcoes!) {
        const r = await enviar({ tipo: f.tipo, pagina: '/', campos: { ...base, [c.nome]: v, email: `t${ip}@exemplo.com` } });
        igual(r.status, 200, `${f.tipo}.${c.nome}=${v}: ${await r.text()}`);
      }
    }
  });
  await t.step('campo que não existe no formulário é ignorado', async () => {
    const n = emails.length; igual((await enviar(contato({ admin: 'sim' }))).status, 200); await ate(() => emails.length > n);
    igual(String(emails.at(-1)!.corpo.text).includes('admin'), false);
  });
  await t.step('isca preenchida finge sucesso e não grava', async () => { igual(await (await enviar({ ...contato(), _honey: 'x' })).json(), { ok: true, id: 0 }); });
  await t.step('outro site não consegue ler a resposta', async () => { igual((await enviar(contato(), { origin: 'https://outro.site' })).headers.get('access-control-allow-origin'), 'https://trekko.com.br'); });
  await t.step('corpo grande, JSON quebrado e tipo desconhecido', async () => { igual((await enviar('x'.repeat(41000))).status, 413); igual((await enviar('{')).status, 400); igual((await enviar({ tipo: 'inventado', campos: {} })).status, 400); });
  await t.step('Resend fora do ar: a mensagem fica gravada e a pessoa vê sucesso', async () => { const n = emails.length; resposta = 500; igual((await enviar(contato())).status, 200); await ate(() => emails.length > n); resposta = 200; });
  await t.step('saúde não expõe dados pessoais', async () => { const j = await (await tratar(new Request('http://x/formularios/saude'))).json(); igual(Object.keys(j).sort(), ['avisosDesistidos', 'avisosPendentes', 'ligado', 'mensagens', 'ok', 'resend', 'ultimaMensagem', 'ultimas24h', 'ultimoAviso']); });
  await t.step('preço escrito à mão vale na página o mesmo que no Pix', async () => {
    const { valorDoPreco } = await import('../../src/lib/formato.ts'), { casos } = JSON.parse(await Deno.readTextFile(new URL('./precos.json', import.meta.url)));
    for (const [texto, valor] of casos) igual(valorDoPreco(texto), valor ?? 0, texto);
  });
  await new Promise((r) => setTimeout(r, 300));
  await srv.shutdown();
} });
