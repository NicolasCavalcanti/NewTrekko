/** Todos os endereços públicos do site, com tipo e data real de atualização. Alimenta sitemap, inventário e testes. */
import { trilhas, artigos, categorias, destinos, equipamentos, paginas } from './conteudo';
import { decisao, type TipoPagina } from './politica';

export interface Endereco { caminho: string; tipo: TipoPagina; atualizado?: string }
const maisRecente = (d: (string | null | undefined)[]) => d.filter((x): x is string => !!x && x.length === 10).sort().at(-1);

export const enderecos: Endereco[] = [
  { caminho: '/', tipo: 'home' },
  { caminho: '/trilhas', tipo: 'catalogo' },
  ...trilhas.map((t) => ({ caminho: t.url, tipo: 'ficha' as const, atualizado: t.revisado!.length === 10 ? t.revisado! : undefined })),
  ...destinos.map((d) => ({ caminho: d.caminho, tipo: 'hub' as const })),
  { caminho: '/blog', tipo: 'blog', atualizado: maisRecente(artigos.map((a) => a.atualizado ?? a.publicado)) },
  ...categorias.map((c) => ({ caminho: `/blog/${c.slug}/`, tipo: 'categoria-blog' as const })),
  ...artigos.map((a) => ({ caminho: a.url, tipo: 'artigo' as const, atualizado: a.atualizado ?? a.publicado })),
  { caminho: '/equipamentos/', tipo: 'equipamento-indice' },
  ...equipamentos.map((e) => ({ caminho: e.caminho, tipo: 'equipamento' as const, atualizado: e.atualizado ?? undefined })),
  ...paginas.filter((p) => p.caminho !== '/equipamentos/').map((p) => ({
    caminho: p.caminho,
    tipo: (p.caminho === '/guias/' ? 'diretorio-guias' : p.caminho === '/seguranca-em-trilhas/' ? 'seguranca' : 'institucional') as TipoPagina,
  })),
  { caminho: '/creditos-das-imagens/', tipo: 'creditos' },
  { caminho: '/guia/', tipo: 'perfil-importado' },
  { caminho: '/perfil/', tipo: 'conta' }, { caminho: '/reservas/', tipo: 'conta' }, { caminho: '/redefinir-senha/', tipo: 'conta' },
  { caminho: '/expedicao/', tipo: 'expedicao' }, { caminho: '/administracao/', tipo: 'administracao' },
];
export const noSitemap = () => enderecos.filter((e) => { const d = decisao(e.tipo, e.caminho); return d.publicar && d.indexar; });
