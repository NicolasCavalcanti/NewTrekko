import type { APIRoute } from 'astro';
import { HOMOLOGACAO, SITE } from '../lib/site';
/**
 * Páginas com noindex continuam rastreáveis: se o robots.txt bloqueasse, o buscador nunca leria o noindex.
 * Só fica bloqueado o que não é página: os arquivos de dados da busca de guias.
 */
export const GET: APIRoute = () => new Response(
  HOMOLOGACAO ? 'User-agent: *\nDisallow: /\n'
    : `User-agent: *\nAllow: /\nDisallow: /data/\nDisallow: /administracao/\n\nUser-agent: Mediapartners-Google\nAllow: /\nDisallow: /data/\n\nSitemap: ${SITE.url}/sitemap.xml\n`,
  { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
