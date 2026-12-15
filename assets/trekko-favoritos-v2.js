/* Trekko — botão "Salvar nos favoritos" das fichas de trilha.
   Os favoritos ficam na conta (Supabase, user_metadata.favorites). Esta página é estática:
   o script só lê a sessão salva pelo app para saber se a pessoa está logada e se a trilha
   já é favorita; a gravação acontece em /perfil, que tem o cliente do Supabase. */
(function () {
  'use strict';
  var KEY = 'sb-nyvfwvydcwmbafzxfozk-auth-token';

  function readSession() {
    try {
      var s = JSON.parse(window.localStorage.getItem(KEY) || 'null');
      if (s && s.currentSession) s = s.currentSession;
      return s && s.user ? s : null;
    } catch (e) {
      return null;
    }
  }

  function addStyles() {
    var st = document.createElement('style');
    st.textContent =
      '#trekko-hero .th-fav{margin-top:1rem}' +
      '#trekko-hero .th-fav-btn{display:inline-flex;align-items:center;gap:.45rem;font:600 .9rem Inter,system-ui,sans-serif;color:#2D6A4F;background:#fff;border:1px solid #2D6A4F;border-radius:999px;padding:.45rem 1rem;cursor:pointer}' +
      '#trekko-hero .th-fav-btn:hover{background:#F2F7F4}' +
      '#trekko-hero .th-fav-btn[aria-pressed="true"]{background:#DCEBE3}' +
      '#trekko-hero .th-fav-btn:focus-visible{outline:2px solid #2D6A4F;outline-offset:2px}' +
      '#trekko-hero .th-fav-icon{font-size:1.05rem;line-height:1}' +
      '#trekko-hero .th-fav-note{font-size:.88rem;color:#475569;margin:.6rem 0 0}' +
      '#trekko-hero .th-fav-note a{color:#2D6A4F;font-weight:600}';
    document.head.appendChild(st);
  }

  function init() {
    var box = document.querySelector('#trekko-hero .th-fav');
    var btn = box && box.querySelector('[data-trekko-fav]');
    if (!btn) return;
    var id = Number(btn.getAttribute('data-trail-id'));
    if (!id) return;
    addStyles();

    var session = readSession();
    var meta = (session && session.user && session.user.user_metadata) || {};
    var favs = Array.isArray(meta.favorites) ? meta.favorites.map(Number) : [];
    var saved = favs.indexOf(id) !== -1;

    var icon = btn.querySelector('.th-fav-icon');
    var label = btn.querySelector('.th-fav-label');
    btn.setAttribute('aria-pressed', saved ? 'true' : 'false');
    if (icon) icon.textContent = saved ? '♥' : '♡';
    if (label) label.textContent = saved ? 'Nos seus favoritos' : 'Salvar nos favoritos';
    btn.title = saved ? 'Clique para tirar dos favoritos' : 'Salvar esta trilha na sua conta';
    box.hidden = false;

    btn.addEventListener('click', function () {
      if (!session) {
        var note = box.querySelector('.th-fav-note');
        if (note) note.hidden = false;
        return;
      }
      window.location.href = '/perfil/?' + (saved ? 'desfavoritar=' : 'favoritar=') + id +
        '&voltar=' + encodeURIComponent(window.location.pathname);
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
