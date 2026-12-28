/// <reference types="astro/client" />
/** true quando o site é gerado com TREKKO_AMBIENTE=homologacao */
declare const __HOMOLOGACAO__: boolean;
/** true na homologação sem banco próprio: as telas usam o simulador do navegador */
declare const __SIMULADO__: boolean;
/** Endereço e chave pública (anon) do Supabase deste ambiente */
declare const __BANCO__: { url: string; chave: string };
