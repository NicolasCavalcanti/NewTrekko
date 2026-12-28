import type { APIRoute } from 'astro';
import r from '../../dados/redirecionamentos.json';
import { absoluto } from '../lib/site';

/** Página de passagem para endereço aposentado, para quando a hospedagem não faz 301. */
export const getStaticPaths = () => r.regras.map((x) => ({ params: { antigo: `${x.de.replace(/^\/|\/$/g, '')}/index` }, props: { para: x.para } }));
export const GET: APIRoute = ({ props }) => {
  const para = props.para as string;
  return new Response(`<!doctype html><html lang="pt-BR" data-tipo="redirecionamento"><head><meta charset="utf-8"><title>Página movida | Trekko</title><meta name="robots" content="noindex, follow"><link rel="canonical" href="${absoluto(para)}"><meta http-equiv="refresh" content="0; url=${para}"><script>location.replace(${JSON.stringify(para)}+location.hash)</script></head><body><p>Esta página mudou de endereço: <a href="${para}">continuar</a>.</p></body></html>`, { headers: { 'Content-Type': 'text/html; charset=utf-8' } });
};
