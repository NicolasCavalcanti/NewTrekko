import { evento } from './medicao';

/** Filtros da lista de trilhas. A lista completa já está no HTML; aqui só escondemos o que não combina. */
const norm = (s: string | null) => (s ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();

const mesAtual = new Date().getMonth() + 1;
document.querySelectorAll(`.epoca [data-mes="${mesAtual}"]`).forEach((c) => c.classList.add('agora'));

const lista = document.getElementById('lista-trilhas');
const form = document.getElementById('filtro-trilhas') as HTMLFormElement | null;
if (lista && form) {
  const campo = (n: string) => form.elements.namedItem(n) as HTMLSelectElement;
  const conta = document.getElementById('conta-trilhas')!;
  const limpar = document.getElementById('limpar-trilhas')!;
  const itens = [...lista.children] as HTMLElement[];
  const nomes = ['uf', 'nivel', 'mes', 'q'] as const;

  const lerEndereco = () => {
    const p = new URLSearchParams(location.search);
    const antigos = { uf: (p.get('uf') ?? p.get('estado') ?? '').toUpperCase(), nivel: p.get('nivel') ?? p.get('dificuldade') ?? '', mes: String(parseInt(p.get('mes') ?? '', 10) || ''), q: (p.get('q') ?? '').slice(0, 60) };
    for (const n of nomes) {
      const c = campo(n);
      c.value = antigos[n];
      if (c instanceof HTMLSelectElement && c.selectedIndex < 0) c.value = '';
    }
  };
  const aplicar = () => {
    const v = Object.fromEntries(nomes.map((n) => [n, campo(n).value.trim()]));
    const busca = norm(v.q!);
    let n = 0;
    for (const li of itens) {
      const ok = (!v.uf || li.dataset.uf === v.uf) && (!v.nivel || li.dataset.nivel === v.nivel)
        && (!v.mes || li.dataset.meses!.split(',').includes(v.mes)) && (!busca || norm(li.textContent).includes(busca));
      li.hidden = !ok; if (ok) n++;
    }
    const ativo = nomes.some((x) => v[x]);
    limpar.hidden = !ativo;
    conta.textContent = n ? `${n} ${n === 1 ? 'trilha' : 'trilhas'}${ativo ? ' com esses filtros' : ''}` : 'Nenhuma trilha com esses filtros. Tente tirar um deles.';
    return { v, n, ativo };
  };
  const gravar = (r: ReturnType<typeof aplicar>) => {
    const p = new URLSearchParams();
    for (const n of nomes) if (r.v[n]) p.set(n, r.v[n]!);
    const url = `/trilhas${p.size ? `?${p}` : ''}`;
    if (url !== location.pathname + location.search) history.pushState(null, '', url);
    evento('trail_filter', { uf: r.v.uf!, nivel: r.v.nivel!, mes: r.v.mes!, resultados: r.n });
  };
  form.addEventListener('change', () => gravar(aplicar()));
  form.addEventListener('submit', (e) => { e.preventDefault(); gravar(aplicar()); lista.scrollIntoView({ block: 'start' }); });
  limpar.addEventListener('click', () => { form.querySelectorAll('select,input').forEach((c) => ((c as HTMLInputElement).value = '')); gravar(aplicar()); campo('uf').focus(); });
  // Voltar e avançar do navegador refazem o filtro
  addEventListener('popstate', () => { lerEndereco(); aplicar(); });
  // A lista antiga usava âncora por estado: /trilhas#estado-ba
  const antiga = location.hash.match(/^#estado-([a-z]{2})$/);
  if (antiga && !location.search) history.replaceState(null, '', `/trilhas?uf=${antiga[1]!.toUpperCase()}`);
  lerEndereco(); aplicar();
}
