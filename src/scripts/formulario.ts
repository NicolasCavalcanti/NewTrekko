import { enviarFormulario, type Resposta } from '../app/servicos/formularios';
import { evento } from './medicao';

const EMAIL = 'contato@trekko.com.br';

function coletar(f: HTMLFormElement) {
  const dados: Record<string, string | string[]> = {};
  new FormData(f).forEach((v, k) => {
    if (typeof v !== 'string') return;
    const valor = v.trim();
    if (k in dados) dados[k] = ([] as string[]).concat(dados[k]!, valor); else dados[k] = valor;
  });
  return dados;
}
function motivo(e: HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement): string {
  if (e.validity.valueMissing) return e instanceof HTMLSelectElement || e.type === 'radio' ? 'Escolha uma opção.' : 'Preencha este campo.';
  if (e.validity.typeMismatch) return e.type === 'email' ? 'Confira o e-mail: falta algo como nome@provedor.com.' : 'Use o endereço completo, começando com https://.';
  if (e.validity.tooLong) return 'O texto passou do limite.';
  return 'Confira este campo.';
}
function marcar(f: HTMLFormElement, nome: string, texto: string | null) {
  const caixa = f.querySelector<HTMLElement>(`[data-campo="${CSS.escape(nome)}"]`);
  if (!caixa) return;
  const p = caixa.querySelector<HTMLElement>('.campo__erro')!;
  p.textContent = texto ?? ''; p.hidden = !texto;
  caixa.querySelectorAll('input,select,textarea').forEach((e) => (texto ? e.setAttribute('aria-invalid', 'true') : e.removeAttribute('aria-invalid')));
}
function conferir(f: HTMLFormElement): HTMLElement | null {
  let primeiro: HTMLElement | null = null;
  f.querySelectorAll<HTMLElement>('[data-campo]').forEach((c) => {
    const e = [...c.querySelectorAll<HTMLInputElement>('input,select,textarea')];
    const ruim = e.find((x) => !x.validity.valid);
    marcar(f, c.dataset.campo!, ruim ? motivo(ruim) : null);
    if (ruim && !primeiro) primeiro = ruim;
  });
  return primeiro;
}
function falha(f: HTMLFormElement, r: Resposta) {
  const aviso = f.querySelector<HTMLElement>('.formulario__aviso')!;
  aviso.className = 'formulario__aviso aviso aviso--erro'; aviso.replaceChildren(); aviso.hidden = false;
  const p = document.createElement('p');
  if (r.code === 'validacao') {
    p.textContent = 'Confira os campos marcados.';
    for (const [k, v] of Object.entries(r.campos ?? {})) marcar(f, k, v);
    aviso.append(p); return;
  }
  p.textContent = r.code === 'limite' ? 'Recebemos várias mensagens suas em pouco tempo. Tente mais tarde ou use o e-mail.'
    : r.code === 'tempo' ? 'O envio demorou e não foi confirmado. Tente de novo ou use o e-mail.'
    : 'Não conseguimos enviar agora. O que você escreveu continua aqui: tente de novo ou use o e-mail.';
  const a = document.createElement('a');
  const linhas = Object.entries(coletar(f)).filter(([k, v]) => !k.startsWith('_') && v.length).map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`);
  a.href = `mailto:${EMAIL}?subject=${encodeURIComponent(f.getAttribute('aria-label') ?? 'Contato')}&body=${encodeURIComponent(linhas.join('\n').slice(0, 1500))}`;
  a.textContent = `Enviar por e-mail para ${EMAIL}`;
  const p2 = document.createElement('p'); p2.append(a);
  aviso.append(p, p2);
}

export function iniciarFormularios() {
  const q = new URLSearchParams(location.search);
  document.querySelectorAll<HTMLFormElement>('[data-formulario]').forEach((f) => {
    // Vindo do perfil: ?guia=<número> preenche o endereço, sem expor outro dado
    const n = (q.get('guia') ?? '').replace(/\D/g, '').slice(0, 14);
    const link = f.elements.namedItem('link_perfil');
    if (n && link instanceof HTMLInputElement) link.value = `${location.origin}/guia/?n=${n}`;
    const num = f.elements.namedItem('cadastur_numero');
    if (n && num instanceof HTMLInputElement) num.value = n;

    // Vindo de uma ficha ou artigo: ?assunto=reportar-trilha&trilha=<endereço>
    const assunto = f.elements.namedItem('categoria');
    if (assunto instanceof HTMLSelectElement && [...assunto.options].some((o) => o.value === q.get('assunto'))) assunto.value = q.get('assunto')!;
    const origem = (q.get('trilha') ?? q.get('artigo') ?? '').replace(/[^a-z0-9-]/g, '').slice(0, 100);
    const msg = f.elements.namedItem('mensagem');
    if (origem && f.dataset.formulario === 'contato' && msg instanceof HTMLTextAreaElement && !msg.value) msg.value = `Página: ${q.has('trilha') ? '/trilha/' : '/blog/'}${origem}/\n\n`;

    // No input, e não ao sair do campo: se o erro sumisse durante o clique em Enviar, o botão subiria e o clique se perderia
    f.addEventListener('input', (e) => {
      const c = (e.target as HTMLElement).closest<HTMLElement>('[data-campo]');
      if (c?.querySelector('[aria-invalid]')) {
        const r = [...c.querySelectorAll<HTMLInputElement>('input,select,textarea')].find((x) => !x.validity.valid);
        marcar(f, c.dataset.campo!, r ? motivo(r) : null);
      }
    });
    f.addEventListener('submit', async (e) => {
      e.preventDefault();
      const aviso = f.querySelector<HTMLElement>('.formulario__aviso')!; aviso.hidden = true;
      const ruim = conferir(f);
      if (ruim) { ruim.focus(); return; }
      const botao = f.querySelector<HTMLButtonElement>('button[type=submit]')!;
      const texto = botao.textContent; botao.disabled = true; botao.textContent = 'Enviando…';
      const { _honey, ...campos } = coletar(f);
      const r = await enviarFormulario(f.dataset.formulario!, campos, String(_honey ?? ''));
      botao.disabled = false; botao.textContent = texto;
      if (!r.ok) { falha(f, r); return; }
      const ok = f.nextElementSibling as HTMLElement;
      ok.className = 'formulario__sucesso aviso aviso--ok';
      ok.textContent = r.simulado ? 'Ambiente de teste: o formulário passou na conferência, mas nada foi enviado nem guardado.' : f.dataset.sucesso!;
      ok.hidden = false; f.hidden = true; ok.focus();
      evento('form_submit', { formulario: f.dataset.formulario! });
    });
    // O botão vem desligado: antes deste ponto, enviar recarregaria a página com os dados no endereço
    f.querySelector<HTMLButtonElement>('button[type=submit]')!.disabled = false;
  });
}
