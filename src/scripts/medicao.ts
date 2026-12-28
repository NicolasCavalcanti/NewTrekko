/**
 * Medição com o Google Analytics 4, só depois do aceite.
 * Nunca envia e-mail, telefone, documento nem texto digitado: apenas categorias.
 */
import { aceitouAnalise } from './consentimento';

let carregado = false;
function carregar() {
  const id = document.documentElement.dataset.ga4;
  if (carregado || !id || !aceitouAnalise()) return;
  carregado = true;
  const s = document.createElement('script');
  s.async = true; s.src = `https://www.googletagmanager.com/gtag/js?id=${id}`;
  document.head.append(s);
  window.gtag?.('js', new Date());
  window.gtag?.('config', id, { send_page_view: true, page_type: document.documentElement.dataset.tipo });
}
export function evento(nome: string, dados: Record<string, string | number | boolean> = {}) {
  if (!carregado || !aceitouAnalise()) return;
  window.gtag?.('event', nome, { page_type: document.documentElement.dataset.tipo, ...dados });
}
export function iniciarMedicao() {
  carregar();
  window.addEventListener('trekko:consentimento', carregar);
  document.addEventListener('click', (e) => {
    const a = (e.target as HTMLElement).closest?.('a');
    if (!a) return;
    const nome = a.dataset.evento;
    if (nome) evento(nome, a.dataset.eventoItem ? { item: a.dataset.eventoItem } : {});
    else if (a.rel.includes('sponsored')) evento('affiliate_click', { loja: a.hostname.replace(/^www\./, '') });
  });
}
