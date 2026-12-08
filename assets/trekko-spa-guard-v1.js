/**
 * Trekko — limita o app (React) às rotas que só existem nele. v1 — 08/12/2026
 *
 * O blog, as trilhas e as páginas institucionais têm versões estáticas, que são
 * as revisadas. Sem este script, um clique dentro do app abria versões antigas
 * dessas páginas. Aqui, todo link interno para fora das rotas do app faz um
 * carregamento normal da página.
 *
 * Carregar de forma síncrona no <head>, antes do bundle do app.
 */
(function () {
  'use strict';

  var APP_ROUTES = [
    /^\/$/,
    /^\/guias\/?$/,
    /^\/guia\/[^/]+\/?$/,
    /^\/perfil\/?$/,
    /^\/reservas\/?$/,
    /^\/expedicao\/[^/]+\/?$/
  ];

  function isAppRoute(path) {
    for (var i = 0; i < APP_ROUTES.length; i++) {
      if (APP_ROUTES[i].test(path)) return true;
    }
    return false;
  }

  function toUrl(href) {
    try { return new URL(href, location.href); } catch (e) { return null; }
  }

  function leavesApp(url) {
    return url && url.origin === location.origin && !isAppRoute(url.pathname);
  }

  /* Cliques em links: decididos antes de chegar ao React. */
  document.addEventListener('click', function (e) {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
    if (!a || a.hasAttribute('download')) return;
    var target = a.getAttribute('target');
    if (target && target !== '_self') return;
    var url = toUrl(a.getAttribute('href'));
    if (!leavesApp(url)) return;
    if (url.pathname === location.pathname && url.search === location.search && url.hash) return;
    e.preventDefault();
    e.stopPropagation();
    location.assign(url.href);
  }, true);

  /* Navegação feita por código (botões que chamam navigate). */
  var originalPush = history.pushState;
  history.pushState = function (state, title, href) {
    if (href !== undefined && href !== null) {
      var url = toUrl(href);
      if (leavesApp(url) && url.pathname !== location.pathname) {
        location.assign(url.href);
        return;
      }
    }
    return originalPush.apply(this, arguments);
  };
})();
