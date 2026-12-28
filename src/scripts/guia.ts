import { UFS } from '../lib/formato';
import { categorias, dataCurta, el, hojeIso, json, link, nomeProprio, nota } from './guias-comum';

type Perfil = [string, string, string, string, number, number, number, string, string?];
const titulo = document.getElementById('guia-nome')!, aviso = document.getElementById('guia-aviso')!, dados = document.getElementById('guia-dados')!;
const num = (new URLSearchParams(location.search).get('n') ?? '').replace(/\D/g, '').slice(0, 14);

function falha(h: string, p: string) { titulo.textContent = h; aviso.replaceChildren(`${p} `, link('/guias/', 'Voltar para a busca de guias')); }
/** Texto escrito pelo próprio guia, quando a equipe já confirmou a titularidade. Sem ele, o registro público basta. */
interface PerfilPublico { nome: string; regiao: string | null; bio: string | null; trilhas: string | null; especialidades: string[]; whatsapp: string | null; instagram: string | null; site: string | null }
async function ativado(n: string): Promise<PerfilPublico | null> {
  if (__SIMULADO__) return null;
  try {
    const r = await fetch(`${__BANCO__.url}/rest/v1/rpc/perfil_publico`, { method: 'POST', headers: { 'Content-Type': 'application/json', apikey: __BANCO__.chave }, body: JSON.stringify({ p_numero: n }), signal: AbortSignal.timeout(8000) });
    return r.ok ? await r.json() : null;
  } catch { return null; }
}
function secaoPerfil(p: PerfilPublico): HTMLElement {
  const s = el('section', 'item pilha');
  s.append(el('h2', '', 'Nas palavras do guia'));
  for (const [t, v] of [['Onde atua', p.regiao], ['Experiência', p.bio], ['Trilhas', p.trilhas], ['Especialidades', p.especialidades.join(', ')]] as const) if (v) { const x = el('p', '', v); x.style.whiteSpace = 'pre-line'; s.append(el('h3', '', t), x); }
  const c = el('p', 'acoes'), zap = p.whatsapp?.replace(/\D/g, '');
  if (zap && zap.length >= 10) c.append(link(`https://wa.me/${zap.length <= 11 ? `55${zap}` : zap}`, 'Falar no WhatsApp', 'botao'));
  const ig = p.instagram?.replace(/^.*instagram\.com\//, '').replace(/^@/, '').replace(/[/?].*$/, '');
  if (ig && /^[\w.]+$/.test(ig)) c.append(link(`https://www.instagram.com/${ig}/`, 'Instagram', 'botao botao--vazado'));
  if (p.site && /^https?:\/\//.test(p.site)) c.append(link(p.site, 'Site', 'botao botao--vazado'));
  c.querySelectorAll('a').forEach((a) => { a.target = '_blank'; a.rel = 'noopener nofollow ugc'; });
  if (c.childElementCount) s.append(c);
  return s;
}
async function abrir() {
  if (num.length < 5) return falha('Escolha um guia', 'Este endereço está sem o número do registro.');
  let j: Record<string, Perfil>;
  try { j = await json(`/data/guia/${Number(num) % 97}.json`); } catch { return falha('Não foi possível abrir o registro', 'Confira sua conexão e recarregue a página.'); }
  // O zero à esquerda some em parte dos registros antigos: tenta como veio, sem zeros e com 11 dígitos
  const chave = [num, num.replace(/^0+/, ''), num.padStart(11, '0'), num.padStart(14, '0')].find((k) => j[k]) ?? '', g = j[chave];
  if (!g) return falha('Registro não encontrado', `O número ${num} não está na cópia da base do CADASTUR que o Trekko usa. Ele pode ser novo, ter sido corrigido ou removido a pedido.`);
  const [nome, uf, cidade, validade, bits, motorista, verificado, original, aus] = g;
  const ok = validade >= hojeIso() && !aus, proprio = nomeProprio(nome);
  titulo.textContent = proprio; document.title = `${proprio} | Guia de turismo | Trekko`;
  aviso.textContent = `Guia de turismo com cadastro em ${cidade ? `${cidade}, ` : ''}${UFS[uf] ?? uf}.`;
  const dl = el('dl', 'registro');
  const linha = (t: string, v: string, c = '') => { const d = el('div'); d.append(el('dt', '', t), el('dd', c, v)); dl.append(d); };
  linha('Registro no CADASTUR', original || chave);
  linha('Validade', `${validade >= hojeIso() ? 'Válido até' : 'Vencido em'} ${dataCurta(validade)}`, ok ? 'valido' : 'vencido');
  if (aus) linha('Base mais recente', `${nota(aus)}. Isso não quer dizer cancelamento: confira no portal oficial.`, 'vencido');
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
  const perfil = await ativado(original || chave);
  if (!perfil) return;
  p.textContent = 'Perfil ativado pelo próprio guia, com a titularidade do registro conferida pelo Trekko. Antes de contratar, confira a situação do registro no portal oficial.';
  dl.lastElementChild?.remove(); dl.after(secaoPerfil(perfil));
}
void abrir();
