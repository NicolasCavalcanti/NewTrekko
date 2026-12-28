import type { APIRoute } from 'astro';
import { noSitemap } from '../lib/urls';
import { absoluto } from '../lib/site';
/** Só entram páginas que a política manda indexar. A data é a da revisão real, nunca a do build. */
export const GET: APIRoute = () => new Response(
  `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${noSitemap().map((e) => `<url><loc>${absoluto(e.caminho)}</loc>${e.atualizado ? `<lastmod>${e.atualizado}</lastmod>` : ''}</url>`).join('\n')}\n</urlset>\n`,
  { headers: { 'Content-Type': 'application/xml; charset=utf-8' } });
