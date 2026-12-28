import p from '../../dados/politica-paginas.json';
import { HOMOLOGACAO } from './site';

export type TipoPagina = keyof typeof p.tipos;
export interface Decisao { publicar: boolean; indexar: boolean; anunciar: boolean; motivo: string }

/** Decisão para um endereço: a regra do tipo, com exceção por página quando houver. */
export function decisao(tipo: TipoPagina, caminho: string): Decisao {
  const base = p.tipos[tipo] as Decisao;
  const exc = (p.excecoes as Record<string, Partial<Decisao>>)[caminho];
  const d = { ...base, ...exc };
  // Em homologação nada é indexado nem recebe anúncio, qualquer que seja a regra.
  return HOMOLOGACAO ? { ...d, indexar: false, anunciar: false } : d;
}
