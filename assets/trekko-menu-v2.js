/**
 * Trekko — menu no celular para as páginas estáticas. v1 — 08/12/2026
 *
 * Os cabeçalhos estáticos escondiam os links no celular e não tinham botão de
 * menu. Este script acrescenta um menu (Trilhas, Guias, Blog, Equipamentos,
 * Sobre, Contato, Sou guia) que só aparece em telas de até 768 px.
 */
(function () {
  'use strict';

  var LINKS = [
    ['/trilhas', 'Trilhas'],
    ['/guias/', 'Guias'],
    ['/blog', 'Blog'],
    ['/equipamentos/', 'Equipamentos'],
    ['/sobre/', 'Sobre'],
    ['/contato/', 'Contato'],
    ['/guias/ativar-perfil/', 'Sou guia']
  ];

  function init() {
    var header = document.querySelector('header');
    if (!header || header.querySelector('.tk-mm')) return;
    var logo = header.querySelector('a[href="/"]');
    if (!logo) return;
    var host = logo.parentNode;
    var logoItem = logo;
    while (host && host !== header && host.children.length < 2) {
      logoItem = host;
      host = host.parentNode;
    }
    if (!host) return;
    host.classList.add('tk-mm-host');
    logoItem.classList.add('tk-mm-logo');

    var style = document.createElement('style');
    style.textContent =
      '.tk-mm{display:none;position:relative;margin-left:auto;font-family:Inter,system-ui,sans-serif}' +
      '.tk-mm>summary{list-style:none;cursor:pointer;display:flex;align-items:center;gap:.45rem;padding:.5rem .8rem;border:1px solid #d1d5db;border-radius:8px;font-size:.9rem;font-weight:600;color:#15803d;background:#fff;user-select:none}' +
      '.tk-mm>summary::-webkit-details-marker{display:none}' +
      '.tk-mm nav{position:absolute;right:0;top:calc(100% + 8px);min-width:210px;background:#fff;border:1px solid #e2e8f0;border-radius:10px;box-shadow:0 8px 24px rgba(0,0,0,.14);padding:.4rem;z-index:1000;display:flex;flex-direction:column}' +
      '.tk-mm nav a{display:block;padding:.7rem .85rem;border-radius:6px;color:#1e293b;text-decoration:none;font-size:.95rem;font-weight:500}' +
      '.tk-mm nav a:hover,.tk-mm nav a:focus{background:#f0fdf4;color:#15803d}' +
      '@media(max-width:768px){.tk-mm{display:block}.tk-mm-host{display:flex;align-items:center;gap:.5rem}.tk-mm-host>*:not(.tk-mm):not(.tk-mm-logo){display:none!important}}';
    document.head.appendChild(style);

    var details = document.createElement('details');
    details.className = 'tk-mm';
    var summary = document.createElement('summary');
    summary.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg>Menu';
    var nav = document.createElement('nav');
    nav.setAttribute('aria-label', 'Menu principal');
    for (var i = 0; i < LINKS.length; i++) {
      var a = document.createElement('a');
      a.href = LINKS[i][0];
      a.textContent = LINKS[i][1];
      nav.appendChild(a);
    }
    details.appendChild(summary);
    details.appendChild(nav);
    host.appendChild(details);

    document.addEventListener('click', function (e) {
      if (details.open && !details.contains(e.target)) details.removeAttribute('open');
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') details.removeAttribute('open');
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
