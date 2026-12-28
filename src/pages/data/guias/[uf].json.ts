import type { APIRoute } from 'astro';
import { guiasPorUf } from '../../../lib/guias';
export const getStaticPaths = () => [...guiasPorUf()].filter(([, l]) => l.length).map(([uf]) => ({ params: { uf: uf.toLowerCase() } }));
export const GET: APIRoute = ({ params }) => new Response(JSON.stringify(guiasPorUf().get(params.uf!.toUpperCase())), { headers: { 'Content-Type': 'application/json' } });
