import { UFS } from '../lib/formato';
import { categorias, dataCurta, el, hojeIso, json, link, nomeProprio } from './guias-comum';

type Perfil = [string, string, string, string, number, number, number, string];
const titulo = document.getElementById('guia-nome')!, aviso = document.getElementById('guia-aviso')!, dados = document.getElementById('guia-dados')!;
const num = (new URLSearchParams(location.search).get('n') ?? '').replace(/\D/g, '').slice(0, 14);

function falha(h: string, p: string) { titulo.textContent = h; aviso.replaceChildren(`${p} `, link('/guias/', 'Voltar para a busca de guias')); }
async function abrir() {
  if (num.length < 5) return falha('Escolha um guia', 'Este endereço está sem o número do registro.');
  let j: Record<string, Perfil>;
  try { j = await json(`/data/guia/${Number(num) % 97}.json`); } catch { return falha('Não foi possível abrir o registro', 'Confira sua conexão e recarregue a página.'); }
  // O zero à esquerda some em parte dos registros antigos: tenta como veio, sem zeros e com 11 dígitos
  const g = j[num] ?? j[num.replace(/^0+/, '')] ?? j[num.padStart(11, '0')];
  if (!g) return falha('Registro não encontrado', `O número ${num} não está na cópia da base do CADASTUR que o Trekko usa. Ele pode ser novo, ter sido corrigido ou removido a pedido.`);
  const [nome, uf, cidade, validade, bits, motorista, verificado, original] = g;
  const ok = validade >= hojeIso(), proprio = nomeProprio(nome);
  titulo.textContent = proprio; document.title = `${proprio} | Guia de turismo | Trekko`;
  aviso.textContent = `Guia de turismo com cadastro em ${cidade ? `${cidade}, ` : ''}${UFS[uf] ?? uf}.`;
  const dl = el('dl', 'registro');
  const linha = (t: string, v: string, c = '') => { const d = el('div'); d.append(el('dt', '', t), el('dd', c, v)); dl.append(d); };
  linha('Registro no CADASTUR', original || num);
  linha('Validade', `${ok ? 'Válido até' : 'Vencido em'} ${dataCurta(validade)}`, ok ? 'valido' : 'vencido');
  const c = categorias(bits, motorista); if (c.length) linha('Categorias', c.join('; '));
  linha('Contato', 'Aparece quando o próprio guia ativa o perfil no Trekko');
  const p = el('p', '', verificado ? 'Perfil ativado pelo próprio guia. Antes de contratar, confira a situação do registro no portal oficial.'
    : 'Registro copiado da base pública do CADASTUR. O Trekko não verificou esta pessoa. Antes de contratar, confira a situação no portal oficial.');
  p.style.margin = '1.25rem 0'; p.style.maxWidth = '44rem';
  const acoes = el('p', 'acoes'), portal = link('https://cadastur.turismo.gov.br/', 'Conferir no portal do CADASTUR', 'botao');
  portal.target = '_blank'; portal.rel = 'noopener';
  acoes.append(portal, link(`/guias/?uf=${uf}`, `Ver outros guias em ${UFS[uf] ?? uf}`, 'botao botao--vazado'));
  const dono = el('p'); dono.style.marginTop = '1.5rem';
  dono.append('É você? ', link(`/guias/ativar-perfil/?guia=${num}`, 'Ative o seu perfil de graça'), ' ou ', link(`/remocao-ou-atualizacao-de-dados/?guia=${num}`, 'peça a correção ou a remoção dos dados'), '.');
  dados.replaceChildren(dl, p, acoes, dono); dados.hidden = false;
}
void abrir();
