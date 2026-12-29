/** Formulários do site: uma definição só para o HTML, a validação no navegador e os testes. */
import { UFS } from './formato.ts';

export interface Campo {
  nome: string; rotulo: string; tipo: 'text' | 'email' | 'tel' | 'url' | 'textarea' | 'select' | 'radio' | 'checkbox';
  obrigatorio?: boolean; max?: number; ajuda?: string; autocomplete?: string; opcoes?: [string, string][];
}
export interface Formulario { tipo: string; titulo: string; botao: string; sucesso: string; campos: Campo[] }

const ufs = Object.entries(UFS).map(([k, v]) => [k, v] as [string, string]);
export const FORMULARIOS: Record<string, Formulario> = {
  contato: {
    tipo: 'contato', titulo: 'Mensagem de contato', botao: 'Enviar mensagem',
    sucesso: 'Recebemos sua mensagem. A resposta chega no e-mail que você informou em até 2 dias úteis.',
    campos: [
      { nome: 'categoria', rotulo: 'Assunto', tipo: 'select', obrigatorio: true, opcoes: [
        ['sou-trilheiro', 'Sou trilheiro e tenho uma dúvida'], ['duvida-trilha', 'Dúvida sobre uma trilha'],
        ['reportar-trilha', 'Reportar erro em uma trilha'], ['sou-guia', 'Sou guia e quero ativar meu perfil'],
        ['reportar-perfil', 'Reportar problema em um perfil de guia'], ['duvida-comercial', 'Assunto comercial'], ['outro', 'Outro assunto']] },
      { nome: 'nome', rotulo: 'Nome', tipo: 'text', obrigatorio: true, max: 120, autocomplete: 'name' },
      { nome: 'email', rotulo: 'E-mail', tipo: 'email', obrigatorio: true, max: 200, autocomplete: 'email' },
      { nome: 'mensagem', rotulo: 'Mensagem', tipo: 'textarea', obrigatorio: true, max: 4000 },
    ],
  },
  dados: {
    tipo: 'dados', titulo: 'Pedido sobre dados pessoais', botao: 'Enviar pedido',
    sucesso: 'Recebemos seu pedido. A análise leva até 10 dias úteis, e podemos escrever para confirmar que os dados são seus.',
    campos: [
      { nome: 'tipo_solicitacao', rotulo: 'O que você precisa', tipo: 'select', obrigatorio: true, opcoes: [
        ['remover-perfil', 'Remover meu perfil do site'], ['corrigir-informacao', 'Corrigir uma informação errada'],
        ['atualizar-perfil', 'Atualizar meu perfil'], ['informar-problema', 'Informar um problema em um perfil']] },
      { nome: 'nome_completo', rotulo: 'Nome completo', tipo: 'text', obrigatorio: true, max: 160, autocomplete: 'name' },
      { nome: 'email', rotulo: 'E-mail', tipo: 'email', obrigatorio: true, max: 200, autocomplete: 'email', ajuda: 'A resposta vai para este endereço.' },
      { nome: 'whatsapp', rotulo: 'WhatsApp', tipo: 'tel', max: 30, autocomplete: 'tel' },
      { nome: 'link_perfil', rotulo: 'Endereço do perfil no Trekko', tipo: 'url', max: 300, ajuda: 'Se você abriu a página a partir do seu perfil, este campo já vem preenchido.' },
      { nome: 'mensagem', rotulo: 'Explique o pedido', tipo: 'textarea', obrigatorio: true, max: 4000, ajuda: 'Não envie documentos por aqui. Se for preciso confirmar sua identidade, pedimos depois.' },
    ],
  },
  ativar_perfil: {
    tipo: 'ativar_perfil', titulo: 'Ativação de perfil de guia', botao: 'Enviar meus dados',
    sucesso: 'Recebemos seus dados. A equipe confere as informações e responde por e-mail com os próximos passos.',
    campos: [
      { nome: 'nome', rotulo: 'Nome completo', tipo: 'text', obrigatorio: true, max: 160, autocomplete: 'name' },
      { nome: 'email', rotulo: 'E-mail', tipo: 'email', obrigatorio: true, max: 200, autocomplete: 'email' },
      { nome: 'whatsapp', rotulo: 'WhatsApp', tipo: 'tel', obrigatorio: true, max: 30, autocomplete: 'tel' },
      { nome: 'cadastur', rotulo: 'Você tem registro no CADASTUR?', tipo: 'radio', obrigatorio: true, opcoes: [['sim', 'Sim'], ['nao', 'Não']] },
      { nome: 'cadastur_numero', rotulo: 'Número do CADASTUR', tipo: 'text', max: 30 },
      { nome: 'estado', rotulo: 'Estado', tipo: 'select', obrigatorio: true, opcoes: ufs },
      { nome: 'cidade', rotulo: 'Cidade base', tipo: 'text', obrigatorio: true, max: 120 },
      { nome: 'regiao', rotulo: 'Região em que você atua', tipo: 'text', obrigatorio: true, max: 300, ajuda: 'Por exemplo: Serra da Canastra, Chapada Diamantina.' },
      { nome: 'trilhas', rotulo: 'Trilhas que você faz', tipo: 'textarea', obrigatorio: true, max: 2000 },
      { nome: 'descricao', rotulo: 'Sua experiência', tipo: 'textarea', obrigatorio: true, max: 3000, ajuda: 'Anos de atuação, cursos, certificações e o que você oferece.' },
      { nome: 'especialidades', rotulo: 'Especialidades', tipo: 'checkbox', opcoes: ['Travessias', 'Cachoeiras', 'Montanhismo', 'Trekking', 'Observação de aves', 'Turismo de aventura', 'Ecoturismo', 'Rapel'].map((x) => [x, x]) },
      { nome: 'instagram', rotulo: 'Instagram', tipo: 'text', max: 100 },
      { nome: 'site', rotulo: 'Site', tipo: 'url', max: 300 },
    ],
  },
};

function campoHtml(form: string, c: Campo): string {
  const id = `${form}-${c.nome}`;
  const req = c.obrigatorio ? ' required' : '';
  const max = c.max ? ` maxlength="${c.max}"` : '';
  const ac = c.autocomplete ? ` autocomplete="${c.autocomplete}"` : '';
  const opc = c.obrigatorio ? '' : ' <span class="campo__opcional">(opcional)</span>';
  const ajuda = c.ajuda ? `<p class="campo__ajuda" id="${id}-ajuda">${c.ajuda}</p>` : '';
  const desc = ` aria-describedby="${c.ajuda ? `${id}-ajuda ` : ''}${id}-erro"`;
  const erro = `<p class="campo__erro" id="${id}-erro" hidden></p>`;
  if (c.tipo === 'radio' || c.tipo === 'checkbox') {
    const ops = c.opcoes!.map(([v, r], i) => `<label class="opcao"><input type="${c.tipo}" name="${c.nome}" value="${v}"${c.tipo === 'radio' && c.obrigatorio && i === 0 ? ' required' : ''}> ${r}</label>`).join('');
    return `<fieldset class="campo" data-campo="${c.nome}"><legend>${c.rotulo}${opc}</legend><div class="opcoes">${ops}</div>${ajuda}${erro}</fieldset>`;
  }
  let entrada: string;
  if (c.tipo === 'textarea') entrada = `<textarea id="${id}" name="${c.nome}" rows="5"${req}${max}${desc}></textarea>`;
  else if (c.tipo === 'select') entrada = `<select id="${id}" name="${c.nome}"${req}${desc}><option value="">Escolha</option>${c.opcoes!.map(([v, r]) => `<option value="${v}">${r}</option>`).join('')}</select>`;
  else entrada = `<input id="${id}" name="${c.nome}" type="${c.tipo}"${req}${max}${ac}${desc}>`;
  return `<div class="campo" data-campo="${c.nome}"><label for="${id}">${c.rotulo}${opc}</label>${entrada}${ajuda}${erro}</div>`;
}

export function formularioHtml(nome: string): string {
  const f = FORMULARIOS[nome];
  if (!f) throw new Error(`Formulário desconhecido: ${nome}`);
  return `<form class="formulario" data-formulario="${f.tipo}" data-sucesso="${f.sucesso}" novalidate aria-label="${f.titulo}">
${f.campos.map((c) => campoHtml(f.tipo, c)).join('\n')}
<div class="isca" aria-hidden="true"><label>Não preencha <input type="text" name="_honey" tabindex="-1" autocomplete="off"></label></div>
<p class="formulario__nota">Usamos estes dados só para responder ao seu pedido. Veja a <a href="/privacidade/">política de privacidade</a>.</p>
<div class="formulario__aviso" role="alert" hidden></div>
<button class="botao" type="submit" disabled>${f.botao}</button>
<noscript><p>Este formulário precisa de JavaScript. Se preferir, escreva para <a href="mailto:contato@trekko.com.br">contato@trekko.com.br</a>.</p></noscript>
</form>
<div class="formulario__sucesso" role="status" tabindex="-1" hidden></div>`;
}
