/** Script comum a todas as páginas: menu, conta, consentimento, medição e formulários. */
import { iniciarConsentimento } from './consentimento';
import { iniciarMedicao } from './medicao';
import { iniciarConta } from './conta-topo';

iniciarConsentimento();
iniciarMedicao();
iniciarConta();

const menu = document.querySelector<HTMLDetailsElement>('.menu');
if (menu) {
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && menu.open) { menu.open = false; menu.querySelector('summary')?.focus(); }
  });
  document.addEventListener('click', (e) => { if (menu.open && !menu.contains(e.target as Node)) menu.open = false; });
}
if (document.querySelector('[data-formulario]')) void import('./formulario').then((m) => m.iniciarFormularios());
