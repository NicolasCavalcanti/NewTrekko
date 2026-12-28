/** LCP, CLS e peso com celular lento simulado (4G lento, CPU 4x): node testes/navegador/desempenho.mjs [pasta]
 *  Medida de laboratório, sem os anúncios do Google. O que vale para o Google é o dado de campo, depois da publicação. */
import { abrir, contexto, fim, ok, servir } from './apoio.mjs';
const s = await servir(process.argv[2] ?? 'dist-producao', 4333), b = await abrir();
for (const u of ['/', '/trilhas', '/trilha/pedra-do-bau/', '/blog/trilhas-chapada-diamantina/', '/guias/', '/equipamentos/mochilas/']) {
  const lcps = []; let r;
  for (let i = 0; i < 3; i++) {
    const c = await contexto(b, { largura: 390, altura: 844, deviceScaleFactor: 3, isMobile: true, hasTouch: true }), g = await c.newPage(), d = await c.newCDPSession(g);
    await d.send('Network.enable'); await d.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 1.6e6 / 8, uploadThroughput: 7.5e5 / 8 }); await d.send('Emulation.setCPUThrottlingRate', { rate: 4 });
    let bytes = 0; d.on('Network.loadingFinished', (e) => { bytes += e.encodedDataLength; });
    await g.addInitScript(() => { window.__m = { lcp: 0, cls: 0, longas: 0 }; new PerformanceObserver((l) => l.getEntries().forEach((e) => { __m.lcp = e.startTime; __m.el = e.element?.tagName + ' ' + (e.url || '').split('/').pop(); })).observe({ type: 'largest-contentful-paint', buffered: true }); new PerformanceObserver((l) => l.getEntries().forEach((e) => { if (!e.hadRecentInput) __m.cls += e.value; })).observe({ type: 'layout-shift', buffered: true }); new PerformanceObserver((l) => l.getEntries().forEach((e) => { __m.longas += e.duration - 50; })).observe({ type: 'longtask', buffered: true }); });
    await g.goto(s.url + u, { waitUntil: 'load', timeout: 40000 }); await g.waitForTimeout(600); r = { ...(await g.evaluate(() => __m)), kb: Math.round(bytes / 1024) }; lcps.push(r.lcp); await c.close();
  }
  const lcp = lcps.sort((a, b) => a - b)[1]; console.log(`      ${u}: LCP ${Math.round(lcp)} ms (${r.el}), CLS ${r.cls.toFixed(3)}, bloqueio ${Math.round(r.longas)} ms, ${r.kb} KB`);
  ok(`${u}: LCP até 2,5 s, CLS até 0,1 e bloqueio até 200 ms`, lcp <= 2500 && r.cls <= 0.1 && r.longas <= 200);
}
await b.close(); s.parar(); fim();
