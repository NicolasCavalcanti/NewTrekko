export const UFS: Record<string, string> = {
  AC: 'Acre', AL: 'Alagoas', AP: 'Amapá', AM: 'Amazonas', BA: 'Bahia', CE: 'Ceará', DF: 'Distrito Federal',
  ES: 'Espírito Santo', GO: 'Goiás', MA: 'Maranhão', MT: 'Mato Grosso', MS: 'Mato Grosso do Sul', MG: 'Minas Gerais',
  PA: 'Pará', PB: 'Paraíba', PR: 'Paraná', PE: 'Pernambuco', PI: 'Piauí', RJ: 'Rio de Janeiro', RN: 'Rio Grande do Norte',
  RS: 'Rio Grande do Sul', RO: 'Rondônia', RR: 'Roraima', SC: 'Santa Catarina', SP: 'São Paulo', SE: 'Sergipe', TO: 'Tocantins',
};
export const NIVEIS: Record<string, string> = { easy: 'Fácil', moderate: 'Moderada', hard: 'Difícil', expert: 'Especialista' };
export const MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];

export const numero = (n: number) => n.toLocaleString('pt-BR');
export const maiuscula = (t: string) => t.charAt(0).toUpperCase() + t.slice(1);

/** "2026-12-15" → "15 de dezembro de 2026"; "2026-12" → "dezembro de 2026" */
export function dataPorExtenso(iso: string): string {
  const [a, m, d] = String(iso).slice(0, 10).split('-');
  const mes = MESES[Number(m) - 1];
  return d ? `${Number(d)} de ${mes} de ${a}` : `${mes} de ${a}`;
}

export function semAcento(t: string): string {
  return String(t ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
}
export function ancora(t: string): string {
  return semAcento(t).replace(/<[^>]+>/g, '').replace(/&[a-z#0-9]+;/g, ' ').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
}
export function minutosDeLeitura(texto: string): number {
  return Math.max(1, Math.round(texto.split(/\s+/).length / 210));
}
/** Preço digitado à mão. Mesma regra de billing.price_value, no banco: o que a página mostra é o que o Pix cobra. */
export function valorDoPreco(p: string | null): number {
  let t = (p ?? '').replace(/[^\d.,]/g, '');
  if (t.includes(',')) t = t.replace(/\./g, '').replace(',', '.');
  else if (/^\d{1,3}(\.\d{3})+$/.test(t)) t = t.replace(/\./g, '');
  return Math.round(Number(t) * 100) / 100 || 0;
}
export const juntar = (itens: string[]) =>
  itens.length < 2 ? (itens[0] ?? '') : `${itens.slice(0, -1).join(', ')} e ${itens.at(-1)}`;
