/** Servidor local que imita o GitHub Pages: /pasta/ → index.html, /nome → nome.html, resto → 404.html com status 404. */
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
const raiz = path.resolve(process.argv[2] ?? 'dist'), porta = Number(process.argv[3] ?? 4321);
const TIPOS = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.xml': 'application/xml', '.txt': 'text/plain; charset=utf-8', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.png': 'image/png', '.ico': 'image/x-icon', '.woff2': 'font/woff2', '.webmanifest': 'application/manifest+json' };
const arquivo = (p) => fs.existsSync(p) && fs.statSync(p).isFile();
http.createServer((req, res) => {
  const u = new URL(req.url, 'http://x');
  const alvo = path.join(raiz, path.normalize(decodeURIComponent(u.pathname)));
  if (!alvo.startsWith(raiz)) { res.writeHead(403).end(); return; }
  let p = alvo, status = 200;
  if (u.pathname.endsWith('/')) p = path.join(alvo, 'index.html');
  else if (!arquivo(p) && arquivo(`${p}.html`)) p = `${p}.html`;
  else if (!arquivo(p) && arquivo(path.join(p, 'index.html'))) { res.writeHead(301, { Location: `${u.pathname}/${u.search}` }).end(); return; }
  if (!arquivo(p)) { p = path.join(raiz, '404.html'); status = 404; }
  const tipo = TIPOS[path.extname(p)] ?? 'application/octet-stream', cab = { 'Content-Type': tipo, 'Cache-Control': 'no-cache' };
  const comprime = /text|json|javascript|xml/.test(tipo) && /gzip/.test(req.headers['accept-encoding'] ?? '');
  res.writeHead(status, comprime ? { ...cab, 'Content-Encoding': 'gzip' } : cab);
  if (comprime) fs.createReadStream(p).pipe(zlib.createGzip()).pipe(res); else fs.createReadStream(p).pipe(res);
}).listen(porta, () => console.log(`http://localhost:${porta}`));
