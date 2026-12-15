/* Trekko: filtros da página de trilhas (estado, nível e mês) e mês atual no calendário.
   Sem JavaScript, a página mostra todas as trilhas. */
(function () {
  'use strict';
  var MES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];
  var agora = new Date().getMonth() + 1;
  var cels = document.querySelectorAll('[data-m="' + agora + '"]');
  for (var i = 0; i < cels.length; i++) cels[i].classList.add('agora');
  var nota = document.getElementById('mes-atual');
  if (nota) { nota.textContent = ' A coluna marcada é a de ' + MES[agora - 1] + '.'; }

  var form = document.getElementById('filtro-trilhas'), lista = document.getElementById('lista-trilhas');
  if (!form || !lista) return;
  var uf = form.elements.uf, nivel = form.elements.nivel, mes = form.elements.mes;
  var conta = document.getElementById('conta-trilhas'), limpar = document.getElementById('limpar-trilhas');
  var itens = [].slice.call(lista.children), busca = '';
  function norm(s) { return String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim(); }
  function existe(sel, v) { for (var i = 0; i < sel.options.length; i++) if (sel.options[i].value === v) return true; return false; }
  function texto(sel) { return sel.options[sel.selectedIndex].text; }
  function aplicar(gravar) {
    var n = 0;
    itens.forEach(function (li) {
      var ok = (!uf.value || li.dataset.uf === uf.value) && (!nivel.value || li.dataset.nivel === nivel.value) &&
        (!mes.value || (',' + li.dataset.meses + ',').indexOf(',' + mes.value + ',') !== -1) && (!busca || norm(li.textContent).indexOf(busca) !== -1);
      li.hidden = !ok; if (ok) n++;
    });
    var p = [];
    if (uf.value) p.push('estado: ' + texto(uf));
    if (nivel.value) p.push('nível: ' + texto(nivel).toLowerCase());
    if (mes.value) p.push('mês: ' + texto(mes).toLowerCase());
    if (busca) p.push('busca: ' + busca);
    var filtrado = p.length > 0;
    conta.textContent = !filtrado ? itens.length + ' trilhas' :
      (n === 0 ? 'Nenhuma trilha com esses filtros (' + p.join('; ') + '). Tente tirar um deles.' : n + (n === 1 ? ' trilha' : ' trilhas') + ' (' + p.join('; ') + ')');
    limpar.hidden = !filtrado;
    if (gravar) {
      var q = []; if (uf.value) q.push('uf=' + uf.value); if (nivel.value) q.push('nivel=' + nivel.value); if (mes.value) q.push('mes=' + mes.value);
      try { history.replaceState(null, '', '/trilhas' + (q.length ? '?' + q.join('&') : '')); } catch (e) {}
    }
  }
  var q = new URLSearchParams(location.search);
  var u = (q.get('uf') || q.get('estado') || '').toUpperCase(), d = q.get('nivel') || q.get('dificuldade') || '', m = String(parseInt(q.get('mes'), 10) || '');
  if (u && existe(uf, u)) uf.value = u;
  if (d && existe(nivel, d)) nivel.value = d;
  if (m && existe(mes, m)) mes.value = m;
  busca = norm(q.get('q')).slice(0, 60);
  form.addEventListener('change', function () { aplicar(true); });
  form.addEventListener('submit', function (e) { e.preventDefault(); aplicar(true); lista.scrollIntoView({ block: 'start' }); });
  limpar.addEventListener('click', function () { uf.value = ''; nivel.value = ''; mes.value = ''; busca = ''; aplicar(true); uf.focus(); });
  aplicar(false);
})();
