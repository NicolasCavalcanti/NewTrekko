/** Números do diretório, calculados da mesma cópia do Cadastur que a busca usa. */
import fs from 'node:fs';
import path from 'node:path';
import { UFS, ancora, semAcento } from './formato';
import manifesto from '../../dados/cadastur/manifesto.json';

/** [nome, número, cidade, validade, categorias (bits), motorista, verificado, observação] */
export type LinhaGuia = [string, string, string, string, number, number, number, ...unknown[]];
const PASTA = path.resolve('dados/cadastur/guias');
const ATRATIVO_NATURAL = 4;

let cache: Map<string, LinhaGuia[]> | null = null;
export function guiasPorUf(): Map<string, LinhaGuia[]> {
  if (!cache) {
    cache = new Map(Object.keys(UFS).map((uf) => {
      const arq = path.join(PASTA, `${uf.toLowerCase()}.json`);
      return [uf, fs.existsSync(arq) ? (JSON.parse(fs.readFileSync(arq, 'utf8')) as LinhaGuia[]) : []];
    }));
  }
  return cache;
}
const hoje = new Date().toISOString().slice(0, 10);
export const base = manifesto;
export const dataContagem = hoje;

export const resumoPorUf = () => [...guiasPorUf()].map(([uf, l]) => ({
  uf, nome: UFS[uf]!, registros: l.length,
  validos: l.filter((g) => !g[7] && g[3] >= hoje).length,
  natural: l.filter((g) => !g[7] && g[3] >= hoje && g[4] & ATRATIVO_NATURAL).length,
})).filter((x) => x.registros).sort((a, b) => b.validos - a.validos);
export const totais = () => resumoPorUf().reduce((t, x) => ({ registros: t.registros + x.registros, validos: t.validos + x.validos }), { registros: 0, validos: 0 });

/** Guias com registro válido cadastrados em um dos municípios da trilha. É a cidade de cadastro, não prova de atuação. */
export function guiasNoMunicipio(uf: string, cidades: string[]) {
  const lista = guiasPorUf().get(uf) ?? [];
  return cidades.map((cidade) => {
    const alvo = semAcento(cidade);
    return { cidade, uf, total: lista.filter((g) => semAcento(g[2]) === alvo && !g[7] && g[3] >= hoje).length, id: ancora(cidade) };
  });
}
