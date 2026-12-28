/** Confere o site gerado antes de publicar. Qualquer problema derruba o build. Uso: node verificar-saida.mjs [pasta] */
import fs from 'node:fs';
import path from 'node:path';
const raiz = path.resolve(process.argv[2] ?? 'dist'), homologacao = process.env.TREKKO_AMBIENTE === 'homologacao', simulado = homologacao && !process.env.TREKKO_BANCO_URL;
const ORIGEM = 'https://www.trekko.com.br', erros = [], json = (p) => JSON.parse(fs.readFileSync(p, 'utf8'));
const erro = (onde, m) => erros.push(`${onde}: ${m}`);
const politica = json('dados/politica-paginas.json'), antigos = json('dados/redirecionamentos.json').regras, producao = json('dados/enderecos-producao.json').enderecos;
const todos = fs.readdirSync(raiz, { recursive: true, withFileTypes: true }).filter((e) => e.isFile()).map((e) => path.relative(raiz, path.join(e.parentPath, e.name)));
const existe = new Set(todos);
const arquivo = (u) => (u.endsWith('/') ? `${u.slice(1)}index.html` : existe.has(u.slice(1)) ? u.slice(1) : `${u.slice(1)}.html`);
const pega = (h, re) => h.match(re)?.[1];
const texto = (s) => s?.replace(/&amp;/g, '&').replace(/&#39;/g, "'").replace(/&quot;/g, '"').trim();

const paginas = new Map();
for (const f of todos.filter((x) => x.endsWith('.html'))) {
  const h = fs.readFileSync(path.join(raiz, f), 'utf8');
  paginas.set(f, { h, tipo: pega(h, /data-tipo="([^"]+)"/), ids: new Set([...h.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1])), robots: pega(h, /<meta name="robots" content="([^"]+)"/) ?? '' });
}
const mapa = fs.readFileSync(path.join(raiz, 'sitemap.xml'), 'utf8'), noMapa = new Set([...mapa.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1].replace(ORIGEM, '')));
const dono = pega(fs.readFileSync(path.join(raiz, 'ads.txt'), 'utf8'), /^google\.com, (pub-\d+), DIRECT/m);
const vistos = { titulo: new Map(), descricao: new Map() };
let links = 0, imagens = 0;

for (const [f, p] of paginas) {
  const { h } = p, url = `/${f}`.replace(/index\.html$/, '').replace(/\.html$/, '');
  if (!p.tipo) { erro(f, 'sem data-tipo'); continue; }
  if (/\{\{|\[\[|undefined|\[object Object\]|lorem ipsum/i.test(h.replace(/<script[\s\S]*?<\/script>/g, ''))) erro(f, 'sobra de marcação ou valor vazio no texto');
  const canonico = pega(h, /<link rel="canonical" href="([^"]+)"/);
  if (p.tipo === 'redirecionamento') { const alvo = canonico?.replace(ORIGEM, ''); if (!alvo || paginas.get(arquivo(alvo))?.tipo === 'redirecionamento' || !existe.has(arquivo(alvo))) erro(f, `redirecionamento sem destino final: ${alvo}`); continue; }
  if ((h.match(/<h1[\s>]/g) ?? []).length !== 1 && !['conta', 'expedicao', 'administracao'].includes(p.tipo)) erro(f, 'precisa de um único h1');
  if (!/<html lang="pt-BR"/.test(h)) erro(f, 'sem idioma');
  const regra = { ...politica.tipos[p.tipo], ...politica.excecoes[url] }, indexa = !/noindex/.test(p.robots);
  if (indexa !== (regra.indexar && !homologacao)) erro(f, `robots "${p.robots}" não segue a política`);
  if (/adsbygoogle\.js/.test(h) !== (regra.anunciar && !homologacao)) erro(f, 'código de anúncio não segue a política');
  // Diz ao AdSense de quem é o site sem carregar anúncio: o código só entra em ficha e artigo, e o Google confere o início
  if (pega(h, /<meta name="google-adsense-account" content="ca-([^"]+)"/) !== (homologacao ? undefined : dono)) erro(f, 'identificação do AdSense ausente, sobrando ou diferente do ads.txt');
  if (p.tipo !== 'erro' && canonico !== ORIGEM + url) erro(f, `canônico ${canonico}`);
  if (indexa !== noMapa.has(url) && !homologacao) erro(f, indexa ? 'indexável fora do sitemap' : 'noindex dentro do sitemap');
  const titulo = texto(pega(h, /<title>([^<]*)<\/title>/)), descricao = texto(pega(h, /<meta name="description" content="([^"]*)"/));
  if (!titulo || !descricao) erro(f, 'sem título ou descrição');
  if (regra.indexar) for (const [k, v] of Object.entries({ titulo, descricao })) { if (vistos[k].has(v)) erro(f, `${k} repetido de ${vistos[k].get(v)}`); vistos[k].set(v, f); }
  for (const m of h.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)) {
    try { const s = JSON.stringify(JSON.parse(m[1])); if (/aggregateRating|"Review"|ratingValue/.test(s)) erro(f, 'dado estruturado com avaliação que não existe'); } catch { erro(f, 'dado estruturado inválido'); }
  }
  for (const m of h.matchAll(/<img\s[^>]*>/g)) {
    imagens++;
    if (!/\salt(=|\s|>)/.test(m[0])) erro(f, `imagem sem alt: ${m[0].slice(0, 90)}`);
    for (const s of [pega(m[0], /\ssrc="([^"]+)"/), ...(pega(m[0], /srcset="([^"]+)"/)?.split(',').map((x) => x.trim().split(' ')[0]) ?? [])]) if (s?.startsWith('/') && !existe.has(s.slice(1))) erro(f, `imagem ausente ${s}`);
  }
  for (const m of h.matchAll(/<a\s[^>]*href="([^"]+)"[^>]*>/g)) {
    let u = texto(m[1]).replace(ORIGEM, '') || '/'; links++;
    if (/^https?:/.test(u)) { if (/amzn\.to|amazon\.com\.br\/(?!gp\/help)/.test(u) && !/rel="[^"]*sponsored/.test(m[0])) erro(f, `afiliado sem rel sponsored: ${u}`); if (/target="_blank"/.test(m[0]) && !/noopener/.test(m[0])) erro(f, `link externo sem noopener: ${u}`); continue; }
    if (/^(mailto|tel):/.test(u)) continue;
    const [semHash, hash] = u.split('#'), alvo = semHash.split('?')[0];
    const g = alvo ? paginas.get(arquivo(alvo)) : p;
    if (!g && !existe.has(alvo.slice(1))) erro(f, `link quebrado ${u}`);
    else if (g?.tipo === 'redirecionamento') erro(f, `link interno passa por redirecionamento ${u}`);
    else if (g && hash && !g.ids.has(hash)) erro(f, `âncora inexistente ${u}`);
  }
}
for (const u of producao) if (!existe.has(arquivo(u))) erro(u, 'endereço publicado hoje e ausente na versão nova');
for (const r of antigos) if (!/^\/[^ ]*$/.test(r.para) || antigos.some((x) => x.de === r.para)) erro(r.de, 'redirecionamento em cadeia');
for (const u of noMapa) if (!existe.has(arquivo(u))) erro(u, 'no sitemap e sem página');

// ── Vazamento de dados ──
const codigo = todos.filter((f) => /\.(js|css|json|html)$/.test(f)).map((f) => [f, fs.readFileSync(path.join(raiz, f), 'utf8')]);
for (const [f, s] of codigo) {
  if (f.startsWith('data/guia') && (/[\w.+-]+@[\w-]+\.\w/.test(s) || /\(\d{2}\)\s?9?\d{4}-?\d{4}/.test(s))) erro(f, 'contato pessoal nos dados de guias');
  if (/service_role|SUPABASE_SERVICE|LGPD_CHAVE|\$aact_|re_[A-Za-z0-9]{20,}/.test(s)) erro(f, 'credencial ou segredo');
  if (!simulado && /trekko-homologacao|teste\.trekko/.test(s)) erro(f, 'simulador no pacote de produção');
  if (homologacao && f.endsWith('.js') && /nyvfwvydcwmbafzxfozk/.test(s)) erro(f, 'homologação aponta para o banco de produção');
}
const m = json('dados/cadastur/manifesto.json'), total = todos.filter((f) => /^data\/guias\/[a-z]{2}\.json$/.test(f)).reduce((n, f) => n + JSON.stringify(json(path.join(raiz, f))).split('],[').length, 0);
if (Math.abs(total - m.registros) > 0) erro('data/guias', `${total} registros publicados, manifesto diz ${m.registros}`);

console.log(`${paginas.size} páginas, ${links} links, ${imagens} imagens, ${noMapa.size} no sitemap, ${producao.length} endereços de produção conferidos.`);
if (erros.length) { const max = Number(process.env.MAX ?? 60); console.error(`\n${erros.length} problemas:\n${erros.slice(0, max).join('\n')}`); process.exit(1); }
console.log('Nenhum problema.');
