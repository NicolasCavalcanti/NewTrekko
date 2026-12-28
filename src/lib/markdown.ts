import { Marked, type Tokens } from 'marked';
import { ancora } from './formato';
import { figuraHtml } from './fotos';
import { formularioHtml } from './formularios';

const externo = (u: string) => /^https?:\/\//.test(u) && !/^https?:\/\/(www\.)?trekko\.com\.br/.test(u);
/** Link que rende comissão: Amazon com a etiqueta do Trekko. */
export const afiliado = (u: string) => /amazon\.com\.br/.test(u) && /tag=trekko-20/.test(u);

export interface Secao { id: string; titulo: string; nivel: number }
export interface Documento { html: string; secoes: Secao[] }

export function renderizar(md: string): Documento {
  const secoes: Secao[] = [];
  const usados = new Map<string, number>();
  const m = new Marked({ gfm: true });
  m.use({
    renderer: {
      heading({ tokens, depth }: Tokens.Heading) {
        let texto = this.parser.parseInline(tokens);
        const fixo = texto.match(/\s*\{#([\w-]+)\}\s*$/);
        if (fixo) texto = texto.slice(0, fixo.index);
        const limpo = texto.replace(/<[^>]+>/g, '');
        let id = fixo?.[1] ?? ancora(limpo);
        const n = usados.get(id) ?? 0;
        usados.set(id, n + 1);
        if (n) id = `${id}-${n + 1}`;
        const nivel = Math.max(2, depth);
        secoes.push({ id, titulo: limpo, nivel });
        return `<h${nivel} id="${id}">${texto}</h${nivel}>\n`;
      },
      link({ href, title, tokens }: Tokens.Link) {
        const t = this.parser.parseInline(tokens);
        const ti = title ? ` title="${title}"` : '';
        if (afiliado(href)) {
          return `<a class="botao botao--compra" href="${href.replace(/&(?!amp;)/g, '&amp;')}" rel="sponsored nofollow noopener" target="_blank"${ti}>${t}</a> <span class="rotulo-afiliado">Link de afiliado</span>`;
        }
        if (externo(href)) return `<a href="${href.replace(/&(?!amp;)/g, '&amp;')}" rel="noopener" target="_blank"${ti}>${t}</a>`;
        return `<a href="${href}"${ti}>${t}</a>`;
      },
      table(token: Tokens.Table) {
        const cel = (c: Tokens.TableCell, tag: string, i: number) => {
          const r = c.align ? ` class="alinha-${c.align}"` : '';
          const escopo = tag === 'th' ? ' scope="col"' : '';
          const rot = tag === 'td' ? ` data-rotulo="${token.header[i]!.text.replace(/\*\*/g, '').replace(/"/g, '&quot;')}"` : '';
          return `<${tag}${escopo}${rot}${r}>${this.parser.parseInline(c.tokens)}</${tag}>`;
        };
        const cab = token.header.map((c, i) => cel(c, 'th', i)).join('');
        const corpo = token.rows.map((l) => `<tr>${l.map((c, i) => cel(c, 'td', i)).join('')}</tr>`).join('');
        return `<div class="tabela" tabindex="0" role="region" aria-label="Tabela"><table><thead><tr>${cab}</tr></thead><tbody>${corpo}</tbody></table></div>\n`;
      },
      paragraph({ tokens, raw }: Tokens.Paragraph) {
        const marca = raw.trim().match(/^\[\[([a-z-]+)(?::([\w-]+))?\]\]$/);
        if (marca) {
          if (marca[1] === 'foto') return figuraHtml(marca[2]!);
          if (marca[1] === 'formulario') return formularioHtml(marca[2]!);
          if (marca[1] === 'preferencias-de-cookies') {
            return '<p><button type="button" class="botao" data-preferencias-cookies>Escolher cookies</button></p>';
          }
          throw new Error(`Marcador desconhecido: ${raw}`);
        }
        return `<p>${this.parser.parseInline(tokens)}</p>\n`;
      },
    },
  });
  const html = m.parse(md, { async: false }) as string;
  return { html, secoes };
}
/** Texto curto com negrito e links, sem parágrafo em volta. */
export const linha = (md: string) => new Marked({ gfm: true }).parseInline(md, { async: false }) as string;
