/**
 * Fonte única do conteúdo publicado: arquivos em conteudo/ (texto) e dados/ (tabelas).
 * Tudo é validado aqui; um campo errado derruba o build em vez de publicar página quebrada.
 */
import fs from 'node:fs';
import path from 'node:path';
import * as yaml from 'js-yaml';
import { z } from 'astro/zod';
import { UFS } from './formato';
import { foto } from './fotos';
import produtosJson from '../../dados/produtos.json';
import auditoria from '../../dados/auditoria-artigos.json';

const RAIZ = path.resolve('conteudo');
const seo = z.object({ titulo: z.string().min(5), descricao: z.string().min(40) });
const pergunta = z.object({ pergunta: z.string(), resposta: z.string() });
const link = z.object({ titulo: z.string(), url: z.string() });
const data = z.preprocess((v) => (v instanceof Date ? v.toISOString().slice(0, 10) : v), z.string().regex(/^\d{4}-\d{2}(-\d{2})?$/));
const situacao = z.enum(['publicado', 'rascunho']);
const textoOuNumero = z.union([z.string(), z.number()]).nullish();

const Trilha = z.object({
  id: z.number(), nome: z.string(), situacao, uf: z.string().refine((u) => u in UFS), cidade: z.string(),
  regiao: z.string().nullish(), parque: z.string().nullish(), nivel: z.enum(['easy', 'moderate', 'hard', 'expert']),
  meses: z.array(z.number().min(1).max(12)).default([]), lugar: z.string().nullish(), resumo: z.string().nullish(),
  revisado: data.nullish(), responsavel: z.string().nullish(), seo: seo.nullish(), foto: z.string().nullish(),
  placa: z.array(z.object({ rotulo: z.string(), valor: z.string() })).default([]),
  dados: z.object({
    distanciaKm: textoOuNumero, desnivelM: textoOuNumero, altitudeMaxM: textoOuNumero, duracao: z.string().nullish(),
    tipo: z.string().nullish(), melhorEpoca: z.string().nullish(), entrada: z.string().nullish(), guiaObrigatorio: z.boolean(),
    agua: z.array(z.string()).nullish(), acampamento: z.array(z.string()).nullish(), destaques: z.array(z.string()).nullish(),
    lat: z.number().nullish(), lng: z.number().nullish(), wikiloc: z.string().url().nullish(), gpx: z.string().url().nullish(),
  }),
  aviso: z.object({ texto: z.string(), desde: data }).nullish(),
  fontes: z.array(z.object({ titulo: z.string(), url: z.string().nullish() })).default([]),
  confirmar: z.array(z.string()).default([]), relacionadas: z.array(z.string()).default([]), artigos: z.array(z.string()).default([]),
});
const Artigo = z.object({
  id: z.number().nullish(), titulo: z.string(), subtitulo: z.string().nullish(), situacao, categoria: z.string(), autor: z.string(),
  publicado: data, atualizado: data.nullish(), resumo: z.string(), seo, tags: z.array(z.string()).nullish(), foto: z.string().nullish(),
  trilhas: z.array(z.string()).default([]), relacionados: z.array(z.string()).default([]),
});
const Categoria = z.object({ nome: z.string(), seo });
const Destino = z.object({
  caminho: z.string(), titulo: z.string(), seo, chamada: z.string(), foto: z.string(),
  trilhas: z.array(z.object({ slug: z.string(), texto: z.string().nullish() })), aviso: z.string().nullish(), perguntas: z.array(pergunta).default([]),
});
const Equipamento = z.object({
  caminho: z.string(), tipo: z.enum(['categoria', 'guia', 'comparativo', 'metodo']), titulo: z.string(), seo, chamada: z.string(),
  foto: z.string().nullish(), atualizado: data.nullish(), relacionados: z.array(link).default([]), perguntas: z.array(pergunta).default([]),
});
const Pagina = z.object({ caminho: z.string(), titulo: z.string(), seo, chamada: z.string().nullish(), perguntas: z.array(pergunta).default([]) });

export type Comum = { slug: string; corpo: string };
export type TrilhaT = z.infer<typeof Trilha> & Comum & { url: string };
export type ArtigoT = z.infer<typeof Artigo> & Comum & { url: string };
export type DestinoT = z.infer<typeof Destino> & Comum;
export type EquipamentoT = z.infer<typeof Equipamento> & Comum;
export type PaginaT = z.infer<typeof Pagina> & Comum;

function lerPasta<T extends z.ZodTypeAny>(pasta: string, esquema: T): (z.infer<T> & Comum)[] {
  return fs.readdirSync(path.join(RAIZ, pasta)).filter((f) => f.endsWith('.md')).sort().map((f) => {
    const bruto = fs.readFileSync(path.join(RAIZ, pasta, f), 'utf8');
    const m = bruto.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
    if (!m) throw new Error(`${pasta}/${f}: sem cabeçalho`);
    const r = esquema.safeParse(yaml.load(m[1]!));
    if (!r.success) throw new Error(`${pasta}/${f}: ${r.error.issues.map((i) => `${i.path.join('.')} ${i.message}`).join('; ')}`);
    return { ...(r.data as object), slug: f.slice(0, -3), corpo: m[2]! } as z.infer<T> & Comum;
  });
}

export const todasTrilhas = lerPasta('trilhas', Trilha).map((t) => ({ ...t, url: `/trilha/${t.slug}/` })) as TrilhaT[];
/** Só o que está publicado e completo aparece no site e entra nos contadores. */
export const trilhas = todasTrilhas.filter((t) => t.situacao === 'publicado').sort((a, b) => a.id - b.id);
export const artigos = (lerPasta('artigos', Artigo).map((a) => ({ ...a, url: `/blog/${a.slug}/` })) as ArtigoT[])
  .filter((a) => a.situacao === 'publicado')
  .sort((a, b) => b.publicado.localeCompare(a.publicado) || (b.id ?? 0) - (a.id ?? 0));
export const categorias = lerPasta('categorias', Categoria);
export const destinos = lerPasta('destinos', Destino) as DestinoT[];
export const equipamentos = lerPasta('equipamentos', Equipamento) as EquipamentoT[];
export const paginas = lerPasta('paginas', Pagina) as PaginaT[];

export interface Produto { nome: string; selo?: string; texto: string; url: string }
export const produtos = produtosJson as unknown as { revisado: string; porCategoria: Record<string, Produto[]> };

export const trilhaPorSlug = (s: string) => trilhas.find((t) => t.slug === s);
export const artigoPorSlug = (s: string) => artigos.find((a) => a.slug === s);
export const pagina = (caminho: string) => {
  const p = paginas.find((x) => x.caminho === caminho);
  if (!p) throw new Error(`Página sem conteúdo: ${caminho}`);
  return p;
};
export const estadosComTrilha = [...new Set(trilhas.map((t) => t.uf))].sort((a, b) => UFS[a]!.localeCompare(UFS[b]!, 'pt-BR'));

/** Valor da placa da ficha, com o texto editorial (unidades e ressalvas) já conferido. */
export const naPlaca = (t: TrilhaT, rotulo: string) => t.placa.find((p) => p.rotulo === rotulo)?.valor;

// Referências cruzadas quebradas derrubam o build.
for (const t of trilhas) {
  if (!t.foto || !t.seo || !t.revisado || !t.resumo || !t.fontes.length) throw new Error(`Ficha publicada incompleta: ${t.slug}`);
  foto(t.foto);
  for (const r of t.relacionadas) if (!trilhaPorSlug(r)) throw new Error(`${t.slug}: relacionada inexistente ${r}`);
  for (const a of t.artigos) if (!artigoPorSlug(a)) throw new Error(`${t.slug}: artigo inexistente ${a}`);
}
for (const a of artigos) {
  if (!(a.slug in auditoria.artigos)) throw new Error(`${a.slug}: falta a decisão em dados/auditoria-artigos.json`);
  if (a.foto) foto(a.foto);
  if (!categorias.some((c) => c.slug === a.categoria)) throw new Error(`${a.slug}: categoria ${a.categoria}`);
  for (const r of a.trilhas) if (!trilhaPorSlug(r)) throw new Error(`${a.slug}: trilha inexistente ${r}`);
  for (const r of a.relacionados) if (!artigoPorSlug(r)) throw new Error(`${a.slug}: relacionado inexistente ${r}`);
}
for (const d of destinos) for (const t of d.trilhas) if (!trilhaPorSlug(t.slug)) throw new Error(`${d.slug}: trilha inexistente ${t.slug}`);
