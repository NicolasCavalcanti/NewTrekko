interface Escolha { analytics: boolean; ads: boolean; ts: string }
declare global {
  interface Window {
    trekkoConsentimento?: { escolha: Escolha | null; gravar(analytics: boolean, ads: boolean): void };
    gtag?: (...a: unknown[]) => void;
  }
}
export const aceitouAnalise = () => !!window.trekkoConsentimento?.escolha?.analytics;

export function iniciarConsentimento() {
  const caixa = document.getElementById('cookies');
  const api = window.trekkoConsentimento;
  if (!caixa || !api) return;
  const opcoes = caixa.querySelector<HTMLElement>('[data-cookies-opcoes]')!;
  const analise = caixa.querySelector<HTMLInputElement>('[name=analytics]')!;
  const ads = caixa.querySelector<HTMLInputElement>('[name=ads]')!;
  const botaoOpcoes = caixa.querySelector<HTMLButtonElement>('[data-cookies=opcoes]')!;
  const salvar = caixa.querySelector<HTMLButtonElement>('[data-cookies=salvar]')!;
  let voltarPara: HTMLElement | null = null;

  const mostrarOpcoes = (sim: boolean) => {
    opcoes.hidden = !sim; salvar.hidden = !sim; botaoOpcoes.hidden = sim;
    analise.checked = !!api.escolha?.analytics; ads.checked = !!api.escolha?.ads;
  };
  const fechar = () => { caixa.hidden = true; voltarPara?.focus(); voltarPara = null; };
  const gravar = (a: boolean, d: boolean) => { api.gravar(a, d); fechar(); };

  caixa.addEventListener('click', (e) => {
    const acao = (e.target as HTMLElement).closest<HTMLElement>('[data-cookies]')?.dataset.cookies;
    if (acao === 'aceitar') gravar(true, true);
    else if (acao === 'recusar') gravar(false, false);
    else if (acao === 'salvar') gravar(analise.checked, ads.checked);
    else if (acao === 'opcoes') { mostrarOpcoes(true); analise.focus(); }
  });
  document.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest<HTMLElement>('[data-preferencias-cookies]');
    if (!b) return;
    voltarPara = b; mostrarOpcoes(true); caixa.hidden = false; caixa.focus();
  });
  if (!api.escolha) { mostrarOpcoes(false); caixa.hidden = false; }
}
