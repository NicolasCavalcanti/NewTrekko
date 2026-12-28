import dados from '../../dados/fotos.json';

export interface Foto {
  id: string; larguras: number[]; largura: number; altura: number;
  legenda: string; autor: string; licenca: string; licencaUrl: string | null; fonte: string;
}
const FOTOS = dados as unknown as Record<string, Omit<Foto, 'id'>>;

export function foto(id: string): Foto {
  const f = FOTOS[id];
  if (!f) throw new Error(`Foto sem ficha em dados/fotos.json: ${id}`);
  if (!f.autor || !f.licenca || !f.fonte) throw new Error(`Foto sem crédito completo: ${id}`);
  return { id, ...f };
}
export const todasAsFotos = () => Object.keys(FOTOS).map(foto);
export const arquivo = (f: Foto, largura: number) => `/images/fotos/${f.id}-${largura}.webp`;
export const srcset = (f: Foto) => f.larguras.map((l) => `${arquivo(f, l)} ${l}w`).join(', ');
export const maior = (f: Foto, limite = 960) => Math.max(...f.larguras.filter((l) => l <= limite));

const esc = (t: string) => t.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');
export function creditoHtml(f: Foto): string {
  const lic = f.licencaUrl ? `<a href="${esc(f.licencaUrl)}" rel="license noopener" target="_blank">${esc(f.licenca)}</a>` : esc(f.licenca);
  return `Foto: <a href="${esc(f.fonte)}" rel="noopener" target="_blank">${esc(f.autor)}</a>, ${lic}`;
}
export function figuraHtml(id: string): string {
  const f = foto(id);
  return `<figure class="figura"><img src="${arquivo(f, maior(f))}" srcset="${srcset(f)}" sizes="(max-width: 760px) 100vw, 720px" width="${f.largura}" height="${f.altura}" alt="${esc(f.legenda)}" loading="lazy" decoding="async"><figcaption>${esc(f.legenda)}. ${creditoHtml(f)}.</figcaption></figure>`;
}
