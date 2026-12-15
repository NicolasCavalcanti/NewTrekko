/* Trekko: busca de guias de turismo por estado, cidade e nome.
   Cada estado tem seu arquivo em /data/guias/<uf>.json, baixado só quando a pessoa busca.
   Linha: [nome, número do CADASTUR, cidade, validade, categorias (bits), motorista, verificado] */
(function () {
  'use strict';
  var CAT = [[4, 'Atrativo natural'], [16, 'Atrativo cultural'], [1, 'Guia regional'], [2, 'Excursão nacional'], [8, 'Excursão internacional']];
  var POR_VEZ = 24;
  var form = document.getElementById('busca-guias');
  if (!form) return;
  var uf = form.elements.uf, cidade = form.elements.cidade, nome = form.elements.nome, cat = form.elements.categoria, validos = form.elements.validos;
  var lista = document.getElementById('guias-lista'), aviso = document.getElementById('guias-aviso'), mais = document.getElementById('guias-mais'), cidades = document.getElementById('guias-cidades');
  var cache = {}, achados = [], vistos = 0;
  var hoje = new Date().toISOString().slice(0, 10);

  function norm(s) { return String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim(); }
  function titulo(s) {
    return String(s).toLowerCase().replace(/(^|[\s'’-])(\S)/g, function (m, a, b) { return a + b.toUpperCase(); })
      .replace(/ (De|Da|Do|Das|Dos|E) /g, function (m) { return m.toLowerCase(); }).replace(/ (De|Da|Do|Das|Dos|E) /g, function (m) { return m.toLowerCase(); });
  }
  function data(d) { var p = d.split('-'); return p[2] + '/' + p[1] + '/' + p[0]; }
  function el(t, c, x) { var e = document.createElement(t); if (c) e.className = c; if (x) e.textContent = x; return e; }
  function nomeUf() { return uf.options[uf.selectedIndex].text; }

  function carregar(sigla) {
    if (cache[sigla]) return Promise.resolve(cache[sigla]);
    return fetch('/data/guias/' + sigla.toLowerCase() + '.json').then(function (r) {
      if (!r.ok) throw new Error(r.status);
      return r.json();
    }).then(function (j) { cache[sigla] = j; return j; });
  }
  function preencherCidades(g) {
    var c = {}, f = document.createDocumentFragment();
    g.forEach(function (x) { if (x[2]) c[x[2]] = 1; });
    Object.keys(c).sort(function (a, b) { return a.localeCompare(b, 'pt-BR'); }).forEach(function (n) { var o = document.createElement('option'); o.value = n; f.appendChild(o); });
    cidades.textContent = ''; cidades.appendChild(f);
  }
  function item(x) {
    var li = el('li', 'tkg-item');
    var h = el('h3'), a = el('a', '', titulo(x[0]));
    a.href = '/guia/?n=' + x[1].replace(/\D/g, ''); a.rel = 'nofollow'; h.appendChild(a); li.appendChild(h);
    li.appendChild(el('p', 'tkg-local', x[2] ? x[2] + ' (' + uf.value + ')' : nomeUf()));
    var ok = x[3] >= hoje;
    li.appendChild(el('p', ok ? 'tkg-ok' : 'tkg-venc', (ok ? 'Registro válido até ' : 'Registro vencido em ') + data(x[3])));
    li.appendChild(el('p', 'tkg-num', 'CADASTUR ' + x[1]));
    var cs = CAT.filter(function (c) { return x[4] & c[0]; }).map(function (c) { return c[1]; });
    if (x[5]) cs.push('Guia motorista');
    if (cs.length) li.appendChild(el('p', 'tkg-cat', cs.join(', ')));
    return li;
  }
  function mostrar() {
    var f = document.createDocumentFragment();
    achados.slice(vistos, vistos + POR_VEZ).forEach(function (x) { f.appendChild(item(x)); });
    lista.appendChild(f); vistos = Math.min(vistos + POR_VEZ, achados.length);
    mais.hidden = vistos >= achados.length;
  }
  function buscar(e) {
    if (e) e.preventDefault();
    var n = nome.value.trim(), num = n.replace(/\D/g, '');
    if (!uf.value) {
      if (num.length >= 8) { location.href = '/guia/?n=' + num; return; }
      aviso.textContent = 'Escolha um estado para começar.'; uf.focus(); return;
    }
    aviso.textContent = 'Buscando guias em ' + nomeUf() + '…'; lista.textContent = ''; mais.hidden = true;
    carregar(uf.value).then(function (g) {
      preencherCidades(g);
      var c = norm(cidade.value), q = norm(n), k = Number(cat.value) || 0;
      achados = g.filter(function (x) {
        return (!validos.checked || x[3] >= hoje) && (!k || (x[4] & k)) && (!c || norm(x[2]).indexOf(c) === 0) &&
          (!q || (num.length >= 5 ? x[1].indexOf(num) !== -1 : norm(x[0]).indexOf(q) !== -1));
      }).sort(function (a, b) { return b[6] - a[6] || (b[3] >= hoje) - (a[3] >= hoje) || ((b[4] & 4) - (a[4] & 4)) || a[0].localeCompare(b[0], 'pt-BR'); });
      vistos = 0;
      var t = achados.length.toLocaleString('pt-BR');
      aviso.textContent = achados.length === 0 ? 'Nenhum guia encontrado com esses filtros. Tente outra cidade ou desmarque "só registros válidos".'
        : t + (achados.length === 1 ? ' guia encontrado' : ' guias encontrados') + ' em ' + (c ? cidade.value.trim() + ', ' : '') + nomeUf() + '.';
      mostrar();
      try { history.replaceState(null, '', '/guias/?uf=' + uf.value + (c ? '&cidade=' + encodeURIComponent(cidade.value.trim()) : '')); } catch (x) {}
    }).catch(function () { aviso.textContent = 'Não foi possível carregar a lista agora. Confira sua conexão e tente de novo.'; });
  }
  form.addEventListener('submit', buscar);
  uf.addEventListener('change', function () { cidade.value = ''; if (uf.value) carregar(uf.value).then(preencherCidades).catch(function () {}); });
  mais.addEventListener('click', mostrar);
  var q = new URLSearchParams(location.search), s = (q.get('uf') || q.get('estado') || '').toUpperCase();
  if (s && uf.querySelector('option[value="' + s.replace(/[^A-Z]/g, '') + '"]')) { uf.value = s; if (q.get('cidade')) cidade.value = q.get('cidade'); buscar(); }
})();
