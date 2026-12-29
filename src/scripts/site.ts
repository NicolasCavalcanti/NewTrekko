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
if (document.querySelector('[data-formulario]')) {
  void import('./formulario').then((m) => m.iniciarFormularios()).catch(() => {
    document.querySelectorAll<HTMLElement>('[data-formulario] .formulario__aviso').forEach((a) => {
      a.className = 'formulario__aviso aviso aviso--erro'; a.hidden = false;
      a.innerHTML = '<p>O formulário não carregou. Recarregue a página ou escreva para <a href="mailto:contato@trekko.com.br">contato@trekko.com.br</a>.</p>';
    });
  });
}
