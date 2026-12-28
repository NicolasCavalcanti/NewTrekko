import { categorias, dataCurta, el, hojeIso, json, link, nomeProprio, norm } from './guias-comum';
import { evento } from './medicao';

type Linha = [string, string, string, string, number, number, number];
const POR_VEZ = 24;
const form = document.getElementById('busca-guias') as HTMLFormElement;
const campo = (n: string) => form.elements.namedItem(n) as HTMLInputElement;
const uf = form.elements.namedItem('uf') as HTMLSelectElement;
const lista = document.getElementById('guias-lista')!, aviso = document.getElementById('guias-aviso')!;
const mais = document.getElementById('guias-mais')!, cidades = document.getElementById('guias-cidades')!;
const cache = new Map<string, Promise<Linha[]>>();
const hoje = hojeIso();
let achados: Linha[] = [], vistos = 0, pedido = 0;

const nomeUf = () => uf.options[uf.selectedIndex]!.text;
function carregar(sigla: string) {
  if (!cache.has(sigla)) {
    const p = json<Linha[]>(`/data/guias/${sigla.toLowerCase()}.json`);
    p.catch(() => cache.delete(sigla));
    cache.set(sigla, p);
  }
  return cache.get(sigla)!;
}
function preencherCidades(g: Linha[]) {
  cidades.replaceChildren(...[...new Set(g.map((x) => x[2]).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'pt-BR')).map((c) => { const o = el('option'); o.value = c; return o; }));
}
function item(x: Linha) {
  const li = el('li'), h = el('h3'), ok = x[3] >= hoje;
  const a = link(`/guia/?n=${x[1].replace(/\D/g, '')}`, nomeProprio(x[0])); a.rel = 'nofollow'; h.append(a);
  li.append(h, el('p', 'suave', x[2] ? `${x[2]} (${uf.value})` : nomeUf()), el('p', ok ? 'valido' : 'vencido', `${ok ? 'Registro válido até' : 'Registro vencido em'} ${dataCurta(x[3])}`));
  const c = categorias(x[4], x[5]);
  if (c.length) li.append(el('p', 'pequeno suave', c.join(', ')));
  return li;
}
function mostrar(focar = false) {
  const novos = achados.slice(vistos, vistos + POR_VEZ).map(item);
  lista.append(...novos); vistos += novos.length;
  mais.hidden = vistos >= achados.length;
  if (focar) novos[0]?.querySelector('a')?.focus();
}
async function buscar(gravar: boolean) {
  const nome = campo('nome').value.trim(), num = nome.replace(/\D/g, '');
  if (!uf.value) {
    if (num.length >= 8) { location.href = `/guia/?n=${num}`; return; }
    aviso.textContent = 'Escolha um estado para começar, ou digite o número completo do registro.'; uf.focus(); return;
  }
  const este = ++pedido;
  aviso.textContent = `Buscando guias em ${nomeUf()}…`; lista.replaceChildren(); mais.hidden = true;
  let g: Linha[];
  try { g = await carregar(uf.value); } catch {
    if (este === pedido) aviso.textContent = 'Não foi possível carregar a lista agora. Confira sua conexão e tente de novo.';
    return;
  }
  if (este !== pedido) return;
  preencherCidades(g);
  const c = norm(campo('cidade').value), q = norm(nome), k = Number(campo('categoria').value) || 0, validos = campo('validos').checked;
  achados = g.filter((x) => (!validos || x[3] >= hoje) && (!k || x[4] & k) && (!c || norm(x[2]).startsWith(c))
    && (!q || (num.length >= 5 ? x[1].replace(/\D/g, '').includes(num) : norm(x[0]).includes(q))))
    .sort((a, b) => b[6] - a[6] || Number(b[3] >= hoje) - Number(a[3] >= hoje) || (b[4] & 4) - (a[4] & 4) || a[0].localeCompare(b[0], 'pt-BR'));
  vistos = 0;
  const onde = `${c ? `${campo('cidade').value.trim()}, ` : ''}${nomeUf()}`;
  aviso.textContent = achados.length ? `${achados.length.toLocaleString('pt-BR')} ${achados.length === 1 ? 'guia encontrado' : 'guias encontrados'} em ${onde}.`
    : `Nenhum guia encontrado em ${onde} com esses filtros. Tente outra cidade ou inclua registros vencidos.`;
  mostrar();
  if (gravar) {
    const p = new URLSearchParams({ uf: uf.value }); if (c) p.set('cidade', campo('cidade').value.trim());
    const url = `/guias/?${p}`;
    if (url !== location.pathname + location.search) history.pushState(null, '', url);
    evento('guide_search', { uf: uf.value, resultados: achados.length });
  }
}
function lerEndereco() {
  const p = new URLSearchParams(location.search), s = (p.get('uf') ?? p.get('estado') ?? '').toUpperCase();
  uf.value = s; if (uf.selectedIndex < 0) uf.value = '';
  campo('cidade').value = p.get('cidade') ?? '';
  if (uf.value) void buscar(false); else { lista.replaceChildren(); aviso.textContent = ''; mais.hidden = true; }
}
form.addEventListener('submit', (e) => { e.preventDefault(); void buscar(true); });
uf.addEventListener('change', () => { campo('cidade').value = ''; if (uf.value) carregar(uf.value).then(preencherCidades).catch(() => {}); });
mais.addEventListener('click', () => mostrar(true));
addEventListener('popstate', lerEndereco);
lerEndereco();
