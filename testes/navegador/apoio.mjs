import { spawn } from 'node:child_process';
import { chromium } from 'playwright';
export const falhas = []; let total = 0;
export function ok(nome, cond, extra = '') { total++; if (!cond) falhas.push(nome); console.log(`${cond ? 'ok    ' : 'FALHA '}${nome}${cond ? '' : `: ${JSON.stringify(extra)?.slice(0, 400)}`}`); }
export async function servir(pasta, porta) {
  const p = spawn(process.execPath, ['ferramentas/publicacao/servir.mjs', pasta, String(porta)], { stdio: ['ignore', 'pipe', 'inherit'] });
  await new Promise((r, x) => { p.stdout.once('data', r); p.once('exit', () => x(new Error(`porta ${porta} ocupada ou pasta ${pasta} ausente`))); });
  process.once('exit', () => p.kill());
  return { url: `http://localhost:${porta}`, parar: () => p.kill() };
}
export const abrir = () => chromium.launch(process.env.CHROMIUM ? { executablePath: process.env.CHROMIUM } : {});
/** Contexto isolado. consentimento: null (não escolheu), false (recusou) ou true (aceitou). Fora do endereço local, tudo é cortado e anotado. */
export async function contexto(b, { consentimento = false, largura = 1280, altura = 900, ...o } = {}) {
  const c = await b.newContext({ viewport: { width: largura, height: altura }, locale: 'pt-BR', timezoneId: 'America/Sao_Paulo', ...o });
  if (consentimento !== null) await c.addInitScript((s) => { try { if (!localStorage.getItem('trekko_lgpd_consent')) localStorage.setItem('trekko_lgpd_consent', JSON.stringify({ analytics: s, ads: s, ts: new Date().toISOString() })); } catch { /* moldura isolada do próprio teste */ } }, consentimento);
  c.fora = []; c.erros = [];
  await c.route((u) => !['localhost', '127.0.0.1'].includes(u.hostname), (r) => { c.fora.push(r.request().url()); return r.abort(); });
  c.on('page', (g) => { g.setDefaultTimeout(6000); g.on('pageerror', (e) => c.erros.push(e.message)); });
  return c;
}
/** Cada caso roda sozinho; um erro não esconde os outros. */
export async function casos(lista, lado = 4) {
  const fila = Object.entries(lista);
  await Promise.all(Array.from({ length: lado }, async () => { for (let x; (x = fila.shift());) { try { await x[1](); } catch (e) { ok(x[0], false, e.message.split('\n').slice(0, 3).join(' ')); } } }));
}
export function fim() { console.log(`\n${total - falhas.length} de ${total} passaram`); process.exit(falhas.length ? 1 : 0); }
