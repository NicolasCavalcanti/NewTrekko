/** Site público, na versão de produção: node testes/navegador/publico.mjs [pasta] */
import fs from 'node:fs';
import { abrir, casos, contexto, fim, ok, servir } from './apoio.mjs';
const s = await servir(process.argv[2] ?? 'dist-producao', 4331), b = await abrir(), U = s.url;
const axe = fs.readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
const MODELOS = ['/', '/trilhas', '/trilha/pedra-do-bau/', '/trilhas/mg/', '/blog', '/blog/trilhas-chapada-diamantina/', '/blog/equipamentos/', '/equipamentos/', '/equipamentos/mochilas/', '/guias/', '/guias/?uf=BA', '/guias/ativar-perfil/', '/contato/', '/remocao-ou-atualizacao-de-dados/', '/seguranca-em-trilhas/', '/creditos-das-imagens/', '/perfil/', '/nao-existe'];
const google = (c, re) => c.fora.filter((u) => re.test(u));
const ANALISE = /googletagmanager|google-analytics/;

await casos({
  async 'consentimento: antes da escolha'() {
    const c = await contexto(b, { consentimento: null }), g = await c.newPage(); await g.goto(U + '/trilha/pedra-do-bau/'); await g.waitForTimeout(800);
    ok('sem escolha, o Analytics nem é pedido', !google(c, ANALISE).length, google(c, ANALISE));
    ok('sem escolha, anúncios em pausa e sinais negados', await g.evaluate(() => window.adsbygoogle.pauseAdRequests === 1 && window.dataLayer.some((x) => x[0] === 'consent' && x[2].ad_storage === 'denied' && x[2].analytics_storage === 'denied')));
    ok('aviso de cookies visível', await g.isVisible('#cookies'));
    await g.click('[data-cookies=recusar]'); await g.waitForTimeout(400);
    ok('recusando, segue sem Analytics e o anúncio é não personalizado', !google(c, ANALISE).length && await g.evaluate(() => window.adsbygoogle.requestNonPersonalizedAds === 1));
    await g.reload(); ok('a escolha vale depois de recarregar', !(await g.isVisible('#cookies')));
    await g.click('[data-preferencias-cookies]'); await g.check('#cookies [name=analytics]'); await g.click('[data-cookies=salvar]'); await g.waitForTimeout(600);
    ok('mudando de ideia, só a análise liga', google(c, ANALISE).length > 0 && await g.evaluate(() => { const e = JSON.parse(localStorage.trekko_lgpd_consent); return e.analytics && !e.ads; }));
    await c.close();
  },
  async 'anúncios só onde a política deixa'() {
    const c = await contexto(b, { consentimento: true }), g = await c.newPage(), r = {};
    for (const u of ['/', '/contato/', '/perfil/', '/trilhas/mg/', '/trilha/pedra-do-bau/', '/blog/trilhas-chapada-diamantina/']) { c.fora.length = 0; await g.goto(U + u); await g.waitForTimeout(150); r[u] = google(c, /adsbygoogle/).length; }
    ok('anúncio só em ficha e artigo', JSON.stringify(Object.values(r)) === '[0,0,0,0,1,1]', r); await c.close();
  },
  async 'filtro de trilhas'() {
    const c = await contexto(b), g = await c.newPage(); await g.goto(U + '/trilhas');
    const n = () => g.locator('#lista-trilhas > :visible').count(), t = await n();
    await g.selectOption('[name=uf]', 'MG'); const mg = await n(); ok('filtro reduz a lista e vai para o endereço', mg > 0 && mg < t && g.url().endsWith('?uf=MG'), [t, mg, g.url()]);
    await g.selectOption('[name=nivel]', 'easy'); const f = await n(); await g.goBack(); ok('voltar desfaz só o último filtro', await n() === mg && f !== mg, [f, await n()]);
    await g.reload(); ok('recarregar mantém o filtro', await n() === mg);
    await g.goto(U + '/trilhas?estado=mg'); ok('endereço antigo com ?estado= funciona', await n() === mg);
    await g.fill('[name=q]', 'zzzz'); await g.press('[name=q]', 'Enter'); ok('sem resultado, explica', /Nenhuma trilha/.test(await g.textContent('#conta-trilhas')));
    await g.click('#limpar-trilhas'); ok('limpar traz todas de volta', await n() === t); await c.close();
  },
  async 'página inicial leva o filtro'() { const c = await contexto(b), g = await c.newPage(); await g.goto(U + '/'); await g.selectOption('form [name=uf]', 'RJ'); await g.click('form button[type=submit]'); await g.waitForURL(/uf=RJ/); ok('busca da página inicial chega filtrada', await g.locator('#lista-trilhas > :visible').count() === 6); await c.close(); },
  async 'busca de guias'() {
    const c = await contexto(b), g = await c.newPage(); await g.goto(U + '/guias/?uf=BA&cidade=Lencois'); await g.waitForSelector('#guias-lista li');
    ok('endereço com estado e cidade já abre a busca, sem exigir acento', /Lençóis/i.test(await g.textContent('#guias-lista li')));
    await g.click('#guias-lista li a'); await g.waitForSelector('#guia-dados:not([hidden])'); ok('perfil abre a partir da lista', /CADASTUR/.test(await g.textContent('#guia-dados')) && !/@|WhatsApp/.test(await g.textContent('#guia-dados')));
    await g.goto(U + '/guia/?n=1777114045'); await g.waitForSelector('#guia-dados:not([hidden])'); ok('endereço antigo sem o zero ainda abre', /01777114045/.test(await g.textContent('#guia-dados')));
    await g.goto(U + '/guia/?n=99999999999'); await g.waitForTimeout(400); ok('número inexistente explica', /não encontrado/i.test(await g.textContent('#guia-nome'))); await c.close();
  },
  async 'falha na busca de guias'() { const c = await contexto(b), g = await c.newPage(); await g.route('**/data/guias/**', (r) => r.abort()); await g.goto(U + '/guias/?uf=SP'); await g.waitForTimeout(500); const t = await g.textContent('#guias-aviso'); ok('sem conexão, a busca avisa', /não|conexão/i.test(t), t); await c.close(); },
  async 'formulário fora do ar'() {
    const c = await contexto(b), g = await c.newPage(); await g.goto(U + '/contato/'); const f = g.locator('form[data-formulario], form.formulario, main form').first();
    await f.locator('button[type=submit]').click(); ok('envio vazio não sai e aponta o campo', !google(c, /formularios/).length && await g.evaluate(() => document.querySelectorAll('main form :invalid').length > 0));
    await f.locator('[name=categoria]').selectOption({ index: 1 }); await f.locator('[name=nome]').fill('Ana'); await f.locator('[name=email]').fill('ana@exemplo.com'); await f.locator('[name=mensagem]').fill('Texto que não pode sumir');
    await f.locator('button[type=submit]').click(); await g.waitForSelector('.formulario__aviso:not([hidden])'); const t = await f.textContent();
    ok('falha de rede não finge sucesso e guarda o texto', google(c, /formularios/).length === 1 && !/Recebemos/.test(t) && await f.locator('[name=mensagem]').inputValue() === 'Texto que não pode sumir', t.slice(-300)); await c.close();
  },
  async 'formulário antes de o código chegar'() {
    const c = await contexto(b), g = await c.newPage(), bt = g.locator('[data-formulario] button[type=submit]'), codigo = /\/formulario[^/]*\.js/; let chega; const espera = new Promise((r) => { chega = r; });
    await g.route(codigo, async (r) => { await espera; await r.continue(); }); await g.goto(U + '/contato/'); await g.fill('[name=mensagem]', 'Texto'); await g.press('[name=email]', 'Enter'); await g.waitForTimeout(300);
    ok('sem o código, nada vai para o endereço da página', await bt.isDisabled() && !g.url().includes('?'), g.url());
    chega(); await g.waitForFunction(() => !document.querySelector('[data-formulario] button[type=submit]').disabled); ok('com o código, o botão liga e o texto continua', await g.inputValue('[name=mensagem]') === 'Texto');
    await g.unroute(codigo); await g.route(codigo, (r) => r.abort()); await g.reload(); await g.waitForSelector('.formulario__aviso:not([hidden])');
    ok('código que não carrega vira aviso com e-mail', /não carregou/.test(await g.textContent('.formulario__aviso')) && await bt.isDisabled()); await c.close();
  },
  async 'conta sem conexão'() { const c = await contexto(b), g = await c.newPage(); await g.goto(U + '/perfil/?entrar=1'); await g.fill('#c-email', 'a@b.co'); await g.fill('#c-senha', 'qualquer1'); await g.click('#app button[type=submit]'); await g.waitForSelector('[role=alert]', { timeout: 15000 }); ok('login sem servidor explica a falha', /servidor|conexão/i.test(await g.textContent('[role=alert]'))); await c.close(); },
  async 'sem JavaScript'() {
    const c = await contexto(b, { javaScriptEnabled: false }), g = await c.newPage(); await g.goto(U + '/trilhas'); const n = await g.locator('#lista-trilhas > li').count();
    await g.goto(U + '/trilha/pedra-do-bau/'); const t = await g.innerText('main'); await g.goto(U + '/perfil/'); ok('sem JavaScript, a lista e a ficha continuam inteiras', n === 31 && t.length > 4000 && /JavaScript/.test(await g.innerText('main')), [n, t.length]); await c.close();
  },
  async 'página inexistente e endereços antigos'() { const c = await contexto(b), g = await c.newPage(); const r = await g.goto(U + '/nao-existe'); ok('endereço inexistente responde 404 com caminhos de volta', r.status() === 404 && await g.locator('main a').count() > 1); await g.goto(U + '/trilha/4/'); await g.waitForURL(/pedra-do-bau/); await g.goto(U + '/trilhas/sao-paulo/'); await g.waitForURL(/uf=SP/); ok('endereços antigos chegam ao destino', true); await c.close(); },
  async 'teclado e menu no celular'() {
    const c = await contexto(b, { largura: 390, altura: 800 }), g = await c.newPage(); await g.goto(U + '/'); await g.keyboard.press('Tab'); ok('primeiro Tab oferece pular para o conteúdo', await g.evaluate(() => document.activeElement.className === 'pular'));
    await g.click('.menu summary'); ok('menu abre', await g.isVisible('.menu__painel')); await g.keyboard.press('Escape'); ok('Esc fecha e devolve o foco', !(await g.isVisible('.menu__painel')) && await g.evaluate(() => document.activeElement.tagName === 'SUMMARY')); await c.close();
  },
  ...Object.fromEntries([390, 1280].map((largura) => [`acessibilidade em ${largura}px`, async () => {
    const c = await contexto(b, { largura }), g = await c.newPage(), ruins = [];
    for (const u of MODELOS) { await g.goto(U + u); if (/^\/perfil/.test(u)) await g.waitForSelector('#app h1', { timeout: 9000 }); await g.evaluate(axe); const r = await g.evaluate(() => axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'] })); for (const v of r.violations) ruins.push(`${u} ${v.id} (${v.nodes.length}): ${v.nodes[0].target}`); }
    ok(`${MODELOS.length} páginas sem violação automática WCAG 2.2 AA em ${largura}px`, !ruins.length, ruins); ok(`sem erro de JavaScript em ${largura}px`, !c.erros.length, c.erros); await c.close();
  }])),
  async 'largura'() { const ruins = []; for (const largura of [320, 768, 1024]) { const c = await contexto(b, { largura }), g = await c.newPage(); for (const u of MODELOS) { await g.goto(U + u); const x = await g.evaluate(() => document.documentElement.scrollWidth - innerWidth); if (x > 0) ruins.push(`${u} ${largura}: ${x}`); } await c.close(); } ok('nenhuma página rola para o lado em 320, 768 e 1024', !ruins.length, ruins); },
}, 5);
await b.close(); s.parar(); fim();
