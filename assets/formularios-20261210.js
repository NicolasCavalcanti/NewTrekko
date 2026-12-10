/* Trekko — envio dos formulários do site (contato, ativação de perfil, remoção de dados).
   As mensagens vão para o servidor do Trekko (Supabase, função "formularios"), que guarda
   cada uma e avisa a equipe por e-mail. 10/12/2026 — substitui o FormSubmit. */
(function () {
  'use strict';
  var URL_ENVIO = 'https://nyvfwvydcwmbafzxfozk.supabase.co/functions/v1/formularios/enviar';
  var EMAIL = 'contato@trekko.com.br';
  var LIMITE_MS = 20000;

  function estilo() {
    if (document.getElementById('tk-form-fail-css')) return;
    var s = document.createElement('style');
    s.id = 'tk-form-fail-css';
    s.textContent = '.tk-form-fail{margin-top:1rem;padding:.9rem 1rem;border:1px solid #fecaca;background:#fef2f2;' +
      'border-radius:10px;color:#7f1d1d;font-size:.95rem;line-height:1.5;text-align:left}' +
      '.tk-form-fail strong{display:block;margin-bottom:.2rem}' +
      '.tk-form-fail a{display:inline-block;margin-top:.45rem;font-weight:600;color:#991b1b;text-decoration:underline;word-break:break-word}';
    document.head.appendChild(s);
  }

  function rotulo(form, nome) {
    var el = form.querySelector('[name="' + nome + '"]');
    var lb = null;
    if (el && el.id) lb = form.querySelector('label[for="' + el.id + '"]');
    if (!lb && el) {
      var grupo = el.closest('.form-group');
      if (grupo) lb = grupo.querySelector('label');
    }
    var t = lb ? lb.textContent : nome;
    return t.replace(/\*/g, '').replace(/\(opcional\)/i, '').replace(/\s+/g, ' ').trim() || nome;
  }

  // Campos do formulário como objeto (vários valores com o mesmo nome viram lista; arquivos ficam de fora)
  function coletar(form) {
    var dados = {};
    var fd = new FormData(form);
    fd.forEach(function (v, k) {
      if (typeof v !== 'string') return;
      if (Object.prototype.hasOwnProperty.call(dados, k)) dados[k] = [].concat(dados[k], v);
      else dados[k] = v;
    });
    return dados;
  }

  function enviar(tipo, form) {
    var campos = coletar(form);
    var isca = campos._honey || '';
    delete campos._honey;
    var corpo = JSON.stringify({ tipo: tipo, campos: campos, pagina: location.pathname, _honey: isca });
    var ctrl = typeof AbortController === 'function' ? new AbortController() : null;
    var timer = ctrl ? setTimeout(function () { ctrl.abort(); }, LIMITE_MS) : null;
    return fetch(URL_ENVIO, {
      method: 'POST',
      // text/plain evita a consulta prévia (preflight) do navegador; o servidor lê como JSON
      headers: { 'Content-Type': 'text/plain;charset=UTF-8' },
      body: corpo,
      credentials: 'omit',
      signal: ctrl ? ctrl.signal : undefined
    }).then(function (r) {
      return r.json().catch(function () { return { ok: false, code: 'resposta' }; }).then(function (j) {
        j = j || {};
        j.status = r.status;
        if (!r.ok) j.ok = false;
        return j;
      });
    }).catch(function (e) {
      return { ok: false, code: e && e.name === 'AbortError' ? 'tempo' : 'rede' };
    }).then(function (j) {
      if (timer) clearTimeout(timer);
      return j;
    });
  }

  function linkEmail(form, assunto) {
    var campos = coletar(form);
    var linhas = [];
    Object.keys(campos).forEach(function (k) {
      if (k.charAt(0) === '_') return;
      var v = campos[k];
      v = Array.isArray(v) ? v.join(', ') : String(v || '').trim();
      if (v) linhas.push(rotulo(form, k) + ': ' + v);
    });
    var corpo = linhas.join('\n');
    if (corpo.length > 1500) corpo = corpo.slice(0, 1500) + '…';
    return 'mailto:' + EMAIL + '?subject=' + encodeURIComponent(assunto) + '&body=' + encodeURIComponent(corpo);
  }

  // Mostra o aviso de falha em `caixa`, com o motivo e um link de e-mail já preenchido
  function falha(caixa, resp, form, assunto) {
    if (!caixa) return;
    estilo();
    resp = resp || {};
    var titulo, texto, comEmail = true;
    if (resp.code === 'validacao') {
      titulo = 'Confira os campos destacados.';
      var msgs = [];
      var c = resp.campos || {};
      Object.keys(c).forEach(function (k) { msgs.push(c[k]); });
      texto = msgs.join(' · ');
      comEmail = false;
    } else if (resp.code === 'limite') {
      titulo = 'Recebemos várias mensagens suas em pouco tempo.';
      texto = 'Tente de novo mais tarde ou mande pelo e-mail abaixo (o texto já vai preenchido).';
    } else if (resp.code === 'tempo') {
      titulo = 'O envio demorou demais e não foi confirmado.';
      texto = 'Tente de novo em alguns minutos ou mande pelo e-mail abaixo (o texto já vai preenchido).';
    } else {
      titulo = 'Não conseguimos enviar agora.';
      texto = 'Tente de novo em alguns minutos ou mande pelo e-mail abaixo (o texto já vai preenchido).';
    }
    caixa.textContent = '';
    caixa.classList.add('tk-form-fail');
    var st = document.createElement('strong');
    st.textContent = titulo;
    caixa.appendChild(st);
    if (texto) caixa.appendChild(document.createTextNode(texto));
    if (comEmail) {
      caixa.appendChild(document.createElement('br'));
      var a = document.createElement('a');
      a.href = linkEmail(form, assunto);
      a.textContent = 'Enviar por e-mail para ' + EMAIL;
      caixa.appendChild(a);
    }
    caixa.hidden = false;
    caixa.style.display = 'block';
    try { caixa.scrollIntoView({ behavior: 'smooth', block: 'center' }); } catch (e) { /* navegador antigo */ }
  }

  function esconder(caixa) {
    if (!caixa) return;
    caixa.hidden = true;
    caixa.style.display = 'none';
  }

  window.TrekkoFormularios = { enviar: enviar, falha: falha, esconder: esconder, coletar: coletar };
})();
