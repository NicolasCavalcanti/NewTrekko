import type { APIRoute } from 'astro';
import { guiasPorUf } from '../../../lib/guias';

/** Perfis divididos em 97 arquivos pelo resto do número, para abrir um registro sem baixar a lista do estado. */
let grupos: Record<string, unknown>[] | null = null;
function montar() {
  grupos = Array.from({ length: 97 }, () => ({}));
  for (const [uf, lista] of guiasPorUf()) for (const g of lista) {
    const n = g[1].replace(/\D/g, '');
    grupos[Number(n) % 97]![n] = [g[0], uf, g[2], g[3], g[4], g[5], g[6], g[1] === n ? '' : g[1], ...(g[7] ? [g[7]] : [])];
  }
  return grupos;
}
export const getStaticPaths = () => Array.from({ length: 97 }, (_, i) => ({ params: { resto: String(i) } }));
export const GET: APIRoute = ({ params }) => new Response(JSON.stringify((grupos ?? montar())[Number(params.resto)]), { headers: { 'Content-Type': 'application/json' } });
