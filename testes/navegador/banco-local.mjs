/** O site de verdade (cliente do Supabase) contra banco, funções e Asaas simulados. Chamado por supabase/testes/rodar.sh */
import { execFileSync } from 'node:child_process';
import path from 'node:path';
process.chdir(path.resolve(import.meta.dirname, '../..'));
const { abrir, contexto, fim, ok, servir } = await import('./apoio.mjs');
const sql = (q) => execFileSync('psql', ['-h', '/tmp/pgt', '-p', '54329', '-U', 'postgres', '-d', 'trekko', '-Atc', q], { encoding: 'utf8' }).trim();
const s = await servir('dist-banco', 4334), b = await abrir(), U = s.url;
const pessoa = async (email, q = '') => { const c = await contexto(b), g = await c.newPage(); if (email) { await g.goto(`${U}/perfil/${q}`); await g.fill('#c-email', email); await g.fill('#c-senha', 'teste123'); await g.click('#app button[type=submit]'); await g.waitForFunction(() => !document.querySelector('#c-senha')); } return [c, g]; };
try {
  sql(`insert into auth.users (id, email, raw_user_meta_data) values ('99999999-0000-0000-0000-0000000000aa', 'equipe@example.com', '{"name":"Equipe"}') on conflict do nothing; select adm.definir_papel('equipe@example.com', 'admin'); update billing.settings set payments_enabled = true`);
  // Guia publica e cadastra a chave
  const [, g] = await pessoa('guia@example.com', '?tab=expedicoes');
  await g.click('#aba-expedicoes'); await g.click('text=Nova expedição'); await g.fill('#c-inicio', '2027-06-10T07:00'); await g.fill('#c-titulo', 'Baú de teste'); await g.fill('#c-preco', '150,00'); await g.click('dialog button[type=submit]'); await g.waitForSelector('text=Expedição publicada');
  const id = sql(`select id from expeditions where title = 'Baú de teste'`); ok('expedição do guia chega ao banco', !!id && sql(`select price from expeditions where id = ${id}`) === '150,00');
  await g.click('#aba-financeiro'); await g.waitForSelector('text=Chave PIX para receber'); if (await g.isVisible('text=Trocar chave')) await g.click('text=Trocar chave');
  await g.fill('#c-documento', '52998224725'); await g.fill('#c-chave', '52998224725'); for (const t of ['t1', 't2', 't3']) await g.check(`[name=${t}]`); await g.click('text=Salvar dados PIX'); await g.waitForSelector('text=Em análise'); ok('chave PIX fica pendente no banco', sql(`select pix_key_status from guide_pix_keys where user_id = 'aaaaaaaa-0000-0000-0000-000000000001'`) === 'pending');
  // Viajante favorita e reserva
  const [cv, v] = await pessoa('ana@example.com', '?entrar=1&favoritar=4&voltar=/trilha/pedra-do-bau/'); await v.waitForSelector('[data-favorito][aria-pressed=true]'); ok('favorito grava na conta', sql(`select raw_user_meta_data->>'favorites' from auth.users where email = 'ana@example.com'`).includes('4'));
  await v.waitForTimeout(100); await v.locator('#fontes').scrollIntoViewIfNeeded(); await v.waitForSelector('[data-expedicoes]:not([hidden])', { timeout: 6000 }).catch(() => {});
  await v.goto(`${U}/expedicao/?id=${id}`); await v.fill('#c-cpf', '52998224725'); await v.click('#app aside button[type=submit]'); await v.waitForSelector('#pix-codigo'); ok('PIX gerado pela função', (await v.inputValue('#pix-codigo')).length > 20);
  const enr = sql(`select id from enrollments where expedition_id = ${id}`);
  await v.evaluate(async (e) => { const t = JSON.parse(Object.entries(localStorage).find(([k]) => k.endsWith('auth-token'))[1]).access_token; await fetch('http://127.0.0.1:54321/functions/v1/pagamentos/sandbox/pagar', { method: 'POST', headers: { Authorization: `Bearer ${t}`, 'Content-Type': 'application/json' }, body: JSON.stringify({ enrollmentId: e }) }); }, Number(enr));
  await v.waitForSelector('text=Reserva paga e confirmada', { timeout: 20000 }); ok('pagamento confirma a reserva na tela e no banco', sql(`select status from enrollments where id = ${enr}`) === 'confirmed', sql(`select status from enrollments where id = ${enr}`));
  // Formulários do visitante
  const [, f] = await pessoa(null); await f.goto(U + '/guias/ativar-perfil/'); const w = f.locator('main form').first();
  for (const [k, x] of Object.entries({ nome: 'Guia Fictício', email: 'g@exemplo.com', whatsapp: '33999990000', cadastur_numero: '01777114045', cidade: 'Rio Branco', regiao: 'Acre', trilhas: 'Trilha da Serra', descricao: 'Dez anos de trilha' })) await w.locator(`[name=${k}]`).fill(x);
  await w.locator('[name=cadastur][value=sim]').check(); await w.locator('[name=estado]').selectOption('AC'); await w.locator('button[type=submit]').click(); await f.waitForSelector('text=Recebemos seus dados'); ok('pedido de ativação gravado', sql(`select count(*) from forms.mensagens where tipo = 'ativar_perfil'`) === '1');
  // Equipe
  const [, x] = await pessoa('ana@example.com', '?entrar=1&voltar=/administracao/'); await x.waitForSelector('[role=alert]'); ok('conta comum não entra na administração', /não tem permissão/.test(await x.textContent('[role=alert]')));
  const [, a] = await pessoa('equipe@example.com', '?entrar=1&voltar=/administracao/'); await a.waitForSelector('text=perfis de guia em análise, text=outras mensagens novas').catch(() => {}); await a.click('#aba-mensagens'); await a.click('text=Abrir perfil para análise'); await a.waitForSelector('text=Nenhuma mensagem com este filtro'); await a.click('#aba-perfis'); await a.click('text=Analisar');
  await a.check('[name=visivel]'); await a.click('dialog button[type=submit]'); await a.waitForSelector('dialog [role=alert]'); ok('perfil sem conferência não vai ao ar', /titularidade confirmada/.test(await a.textContent('dialog [role=alert]')));
  await a.selectOption('[name=titularidade]', 'confirmada'); await a.selectOption('[name=moderacao]', 'aprovada'); await a.click('dialog button[type=submit]'); await a.waitForSelector('text=No site');
  await f.goto(U + '/guia/?n=1777114045'); await f.waitForSelector('text=Nas palavras do guia'); const t = await f.textContent('main'); ok('perfil ativado aparece ao público, sem contato', /Dez anos de trilha/.test(t) && !/WhatsApp|g@exemplo/.test(t));
  await a.click('#aba-financeiro'); await a.click('text=Aprovar'); await a.click('dialog button[type=submit]'); await a.waitForSelector('text=Chave PIX aprovada'); ok('aprovação da chave vale no banco', sql(`select pix_key_status from guide_pix_keys where user_id = 'aaaaaaaa-0000-0000-0000-000000000001'`) === 'active');
  await a.click('#aba-equipe'); await a.waitForSelector('text=Quem tem acesso'); ok('ações ficam registradas', /decidiu a chave PIX/.test(await a.textContent('#painel')));
  void cv;
} catch (e) { for (const c of b.contexts()) for (const g of c.pages()) if (/administracao/.test(g.url())) console.log((await g.innerText('#app')).slice(0, 1500), c.erros); ok('jornada completa', false, e.message.split('\n').slice(0, 3).join(' ')); }
await b.close(); s.parar(); fim();
