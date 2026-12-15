/* Trekko: página de perfil do guia (/guia/?n=<número do CADASTUR>).
   Registro em /data/guia/<número dividido por 97, resto>.json:
   [nome, UF, cidade, validade, categorias (bits), motorista, verificado, e-mail, telefone, site, número como no cadastro] */
(function () {
  'use strict';
  var CAT = [[4, 'Atrativo natural'], [16, 'Atrativo cultural'], [1, 'Guia regional'], [2, 'Excursão nacional (Brasil e América do Sul)'], [8, 'Excursão internacional']];
  var UF = { AC: 'Acre', AL: 'Alagoas', AP: 'Amapá', AM: 'Amazonas', BA: 'Bahia', CE: 'Ceará', DF: 'Distrito Federal', ES: 'Espírito Santo', GO: 'Goiás', MA: 'Maranhão', MT: 'Mato Grosso', MS: 'Mato Grosso do Sul', MG: 'Minas Gerais', PA: 'Pará', PB: 'Paraíba', PR: 'Paraná', PE: 'Pernambuco', PI: 'Piauí', RJ: 'Rio de Janeiro', RN: 'Rio Grande do Norte', RS: 'Rio Grande do Sul', RO: 'Rondônia', RR: 'Roraima', SC: 'Santa Catarina', SP: 'São Paulo', SE: 'Sergipe', TO: 'Tocantins' };
  var titulo = document.getElementById('guia-nome'), aviso = document.getElementById('guia-aviso'), dados = document.getElementById('guia-dados');
  if (!titulo) return;
  var num = (new URLSearchParams(location.search).get('n') || '').replace(/\D/g, '').slice(0, 14);
  function el(t, c, x) { var e = document.createElement(t); if (c) e.className = c; if (x) e.textContent = x; return e; }
  function link(href, texto, classe) { var a = el('a', classe || '', texto); a.href = href; return a; }
  function nomeProprio(s) {
    return String(s).toLowerCase().replace(/(^|[\s'’-])(\S)/g, function (m, a, b) { return a + b.toUpperCase(); })
      .split(' ').map(function (p, i) { return i && /^(De|Da|Do|Das|Dos|E)$/.test(p) ? p.toLowerCase() : p; }).join(' ');
  }
  function falha(h, p) {
    titulo.textContent = h; aviso.textContent = p + ' ';
    aviso.appendChild(link('/guias/', 'Voltar para a busca de guias')); aviso.hidden = false;
  }
  if (num.length < 5) { falha('Escolha um guia', 'Este endereço está sem o número do registro.'); return; }
  fetch('/data/guia/' + (Number(num) % 97) + '.json').then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (j) {
    /* o zero à esquerda some em parte dos registros: tenta o número como veio, sem zeros e com 11 dígitos */
    var g = j[num] || j[num.replace(/^0+/, '')] || j[('00000000000' + num).slice(-11)];
    if (!g) { falha('Registro não encontrado', 'O número ' + num + ' não está na cópia da base do CADASTUR que o Trekko usa.'); return; }
    var nome = nomeProprio(g[0]), hoje = new Date().toISOString().slice(0, 10), ok = g[3] >= hoje, d = g[3].split('-');
    titulo.textContent = nome; document.title = nome + ' | Guia de turismo | Trekko';
    aviso.textContent = 'Guia de turismo em ' + (g[2] ? g[2] + ', ' : '') + (UF[g[1]] || g[1]) + '.';
    var dl = el('dl', 'tkg-ficha');
    function linha(t, v, c) { dl.appendChild(el('dt', '', t)); var dd = el('dd', c || ''); if (typeof v === 'string') dd.textContent = v; else dd.appendChild(v); dl.appendChild(dd); }
    linha('Registro no CADASTUR', g[10] || num);
    linha('Situação', (ok ? 'Válido até ' : 'Vencido em ') + d[2] + '/' + d[1] + '/' + d[0], ok ? 'tkg-ok' : 'tkg-venc');
    var cs = CAT.filter(function (c) { return g[4] & c[0]; }).map(function (c) { return c[1]; });
    if (cs.length) linha('Categorias', cs.join('; '));
    if (g[5]) linha('Motorista', 'Também tem registro de guia motorista');
    if (g[6] && (g[7] || g[8] || g[9])) {
      var c = el('span');
      if (g[7]) c.appendChild(link('mailto:' + g[7], g[7]));
      if (g[8]) { if (c.childNodes.length) c.appendChild(document.createTextNode(', ')); c.appendChild(link('tel:' + g[8].replace(/[^\d+]/g, ''), g[8])); }
      if (g[9]) { if (c.childNodes.length) c.appendChild(document.createTextNode(', ')); var s = link(/^https?:/.test(g[9]) ? g[9] : 'https://' + g[9], 'site'); s.rel = 'noopener nofollow'; s.target = '_blank'; c.appendChild(s); }
      linha('Contato', c);
    } else linha('Contato', 'Aparece quando o próprio guia ativa o perfil no Trekko');
    dados.textContent = ''; dados.appendChild(dl);
    dados.appendChild(el('p', '', g[6] ? 'Perfil ativado pelo próprio guia. Antes de contratar, confira a situação do registro no portal oficial.' : 'Este registro veio da base pública do CADASTUR e não foi verificado pelo Trekko. Antes de contratar, confira a situação no portal oficial.'));
    var p = el('p', 'tkg-acoes'), o = link('https://cadastur.turismo.gov.br/', 'Conferir no portal do CADASTUR', 'tk-botao');
    o.target = '_blank'; o.rel = 'noopener'; p.appendChild(o); p.appendChild(link('/guias/?uf=' + g[1], 'Ver outros guias em ' + (UF[g[1]] || g[1]), 'tk-botao tk-botao--vazado')); dados.appendChild(p);
    var v = el('p', 'tkg-dono', 'É você? '); v.appendChild(link('/guias/ativar-perfil/', 'Ative o seu perfil de graça')); v.appendChild(document.createTextNode(' ou ')); v.appendChild(link('/remocao-ou-atualizacao-de-dados/', 'peça a correção ou a remoção dos dados')); v.appendChild(document.createTextNode('.')); dados.appendChild(v);
    dados.hidden = false;
  }).catch(function () { falha('Não foi possível abrir o registro', 'Confira sua conexão e tente de novo.'); });
})();
