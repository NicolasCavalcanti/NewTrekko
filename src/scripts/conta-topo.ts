import { lerSessao } from './sessao';

/** Troca "Entrar" e "Cadastrar" por "Meu perfil" para quem já entrou, sem carregar o aplicativo. */
export function iniciarConta() {
  const s = lerSessao();
  if (!s) return;
  document.querySelectorAll('[data-conta]').forEach((caixa) => {
    const a = document.createElement('a');
    a.className = 'botao'; a.href = '/perfil/'; a.textContent = 'Meu perfil';
    caixa.replaceChildren(a);
  });
}
