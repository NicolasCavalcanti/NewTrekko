export const CATEGORIAS: [number, string][] = [[4, 'Atrativo natural'], [16, 'Atrativo cultural'], [1, 'Guia regional'], [2, 'Excursão nacional'], [8, 'Excursão internacional']];
export const hojeIso = () => new Date().toLocaleDateString('en-CA', { timeZone: 'America/Sao_Paulo' });
export const dataCurta = (d: string) => d.split('-').reverse().join('/');
export const norm = (s: string) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
export const nomeProprio = (s: string) => s.toLowerCase().replace(/(^|[\s'’-])(\S)/g, (_, a: string, b: string) => a + b.toUpperCase())
  .split(' ').map((p, i) => (i && /^(De|Da|Do|Das|Dos|E)$/.test(p) ? p.toLowerCase() : p)).join(' ');
export const categorias = (bits: number, motorista: number) => [...CATEGORIAS.filter(([b]) => bits & b).map(([, n]) => n), ...(motorista ? ['Guia motorista'] : [])];
export function el<K extends keyof HTMLElementTagNameMap>(tag: K, classe = '', texto = ''): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  if (classe) e.className = classe;
  if (texto) e.textContent = texto;
  return e;
}
export function link(href: string, texto: string, classe = '') { const a = el('a', classe, texto); a.href = href; return a; }
export async function json<T>(url: string): Promise<T> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(String(r.status));
  return r.json() as Promise<T>;
}
