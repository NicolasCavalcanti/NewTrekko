/**
 * Trekko — consentimento de cookies (LGPD), v2 — 08/12/2026
 *
 * Carregar de forma SÍNCRONA como primeiro script do <head>, antes do
 * AdSense (adsbygoogle.js) e de qualquer tag do Google.
 *
 *  - Lê a escolha gravada (chave trekko_lgpd_consent, validade de 12 meses).
 *  - Consent Mode v2: tudo "denied" até a escolha.
 *  - Google Analytics 4: só carrega depois do aceite de "Analytics".
 *  - AdSense: pedidos de anúncio pausados até a escolha
 *    (adsbygoogle.pauseAdRequests=1). Se a publicidade for recusada,
 *    só anúncios não personalizados (requestNonPersonalizedAds=1).
 *  - Banner e painel de preferências (opções desmarcadas por padrão).
 *  - window.TrekkoConsent.open() reabre o painel; qualquer elemento com
 *    [data-trekko-cookie-prefs] ou href="#preferencias-cookies" também.
 */
(function () {
  'use strict';

  var KEY = 'trekko_lgpd_consent';
  var TWELVE_MONTHS_MS = 365 * 24 * 60 * 60 * 1000;
  var cfg = window.TREKKO_CONFIG || {};
  var GA4_ID = cfg.GA4_ID || 'G-S816P190VN';

  /* ── 1. Escolha gravada ── */
  var stored = null;
  try {
    var raw = localStorage.getItem(KEY);
    if (raw) {
      var parsed = JSON.parse(raw);
      if (parsed && parsed.ts && (Date.now() - new Date(parsed.ts).getTime()) < TWELVE_MONTHS_MS) {
        stored = parsed;
      } else {
        localStorage.removeItem(KEY);
      }
    }
  } catch (e) {}

  /* ── 2. Consent Mode v2 (padrão: negado) ── */
  window.dataLayer = window.dataLayer || [];
  if (typeof window.gtag !== 'function') {
    window.gtag = function () { window.dataLayer.push(arguments); };
  }
  function consentValues(analytics, ads) {
    var a = analytics ? 'granted' : 'denied';
    var d = ads ? 'granted' : 'denied';
    return { analytics_storage: a, ad_storage: d, ad_user_data: d, ad_personalization: d };
  }
  window.gtag('consent', 'default', consentValues(stored && stored.analytics, stored && stored.ads));

  /* ── 3. AdSense: pausa até a escolha; recusa = não personalizados ── */
  function applyAds(state) {
    var q = (window.adsbygoogle = window.adsbygoogle || []);
    if (!state) { q.pauseAdRequests = 1; return; }
    q.requestNonPersonalizedAds = state.ads ? 0 : 1;
    q.pauseAdRequests = 0;
  }
  applyAds(stored);

  /* ── 4. GA4 só com aceite ── */
  function loadGA4() {
    if (window._ga4Loaded || cfg.GTM_ID) return;
    window._ga4Loaded = true;
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA4_ID;
    (document.head || document.documentElement).appendChild(s);
    window.gtag('js', new Date());
    window.gtag('config', GA4_ID, { send_page_view: true });
  }

  /* ── 5. API pública ── */
  var api = {
    _state: stored,
    has: function () { return !!this._state; },
    analytics: function () { return !!(this._state && this._state.analytics); },
    ads: function () { return !!(this._state && this._state.ads); },
    save: function (analytics, ads) {
      this._state = { analytics: !!analytics, ads: !!ads, ts: new Date().toISOString() };
      try { localStorage.setItem(KEY, JSON.stringify(this._state)); } catch (e) {}
    },
    open: function () { showPanel(true); }
  };
  window.TrekkoConsent = api;

  window._trekkoApplyConsent = function (analytics, ads) {
    api.save(analytics, ads);
    window.gtag('consent', 'update', consentValues(analytics, ads));
    applyAds(api._state);
    if (analytics) loadGA4();
    try { window.dispatchEvent(new CustomEvent('trekko:consent', { detail: api._state })); } catch (e) {}
  };

  if (stored && stored.analytics) loadGA4();

  /* ── 6. Banner e painel ── */
  var ui = null;

  function css() {
    var style = document.createElement('style');
    style.id = 'trekko-consent-style';
    style.textContent = [
      '#trekko-consent-overlay{position:fixed;inset:0;background:rgba(0,0,0,.45);z-index:99998;display:none}',
      '#trekko-consent-wrap{position:fixed;bottom:0;left:0;right:0;z-index:99999;font-family:Inter,system-ui,sans-serif;font-size:14px;line-height:1.5;color:#1a1a19}',
      '#trekko-consent-wrap *{box-sizing:border-box}',
      '#trekko-consent-banner,#trekko-consent-settings{background:#fff;border-top:3px solid #2D6A4F;box-shadow:0 -4px 24px rgba(0,0,0,.12);padding:20px 24px;display:none}',
      '#trekko-consent-settings{max-height:80vh;overflow-y:auto}',
      '#trekko-consent-inner{max-width:1100px;margin:0 auto;display:flex;align-items:center;gap:24px;flex-wrap:wrap}',
      '.trekko-consent-text{flex:1 1 280px}',
      '.trekko-consent-text strong{font-size:15px;color:#0d542b;display:block;margin-bottom:4px}',
      '.trekko-consent-text p{color:#34322d;font-size:13px;margin:0}',
      '#trekko-consent-wrap a{color:#2D6A4F;text-decoration:underline}',
      '.trekko-consent-btns{display:flex;gap:10px;flex-wrap:wrap;align-items:center;flex-shrink:0}',
      '#trekko-consent-wrap button{cursor:pointer;border-radius:8px;font:600 13px Inter,system-ui,sans-serif;padding:9px 18px;border:1px solid transparent;white-space:nowrap}',
      '#trekko-btn-accept,#trekko-btn-save{background:#2D6A4F;color:#fff}',
      '#trekko-btn-reject{background:#f8f8f7;color:#1a1a19;border-color:#ccc}',
      '#trekko-btn-custom{background:transparent;color:#2D6A4F;text-decoration:underline;font-weight:500;padding:9px 4px}',
      '#trekko-btn-back{background:transparent;color:#2D6A4F;border-color:#2D6A4F}',
      '#trekko-consent-settings .tcs-inner{max-width:760px;margin:0 auto}',
      '#trekko-consent-settings h3{font:700 16px Sora,Inter,system-ui,sans-serif;color:#0d542b;margin:0 0 16px}',
      '.trekko-pref-row{display:flex;align-items:flex-start;justify-content:space-between;gap:16px;padding:14px 0;border-bottom:1px solid #f0f0ee}',
      '.trekko-pref-info strong{font-size:14px;display:block;margin-bottom:2px}',
      '.trekko-pref-info p{font-size:12px;color:#5f5e5a;margin:0}',
      '.trekko-always-on{font-size:11px;font-weight:600;color:#258651;background:#e8f5ee;padding:4px 10px;border-radius:20px;white-space:nowrap}',
      '.trekko-pref-row input[type=checkbox]{width:20px;height:20px;accent-color:#2D6A4F;flex-shrink:0;margin-top:2px}',
      '.trekko-settings-btns{display:flex;gap:10px;margin-top:20px;flex-wrap:wrap}',
      '@media(max-width:600px){#trekko-consent-inner{flex-direction:column;align-items:stretch;gap:14px}.trekko-consent-text{flex:0 0 auto}#trekko-consent-banner{padding:16px 18px}.trekko-consent-btns button{flex:1}#trekko-btn-custom{flex:100%}}'
    ].join('');
    document.head.appendChild(style);
  }

  function build() {
    if (ui) return ui;
    css();
    var overlay = document.createElement('div');
    overlay.id = 'trekko-consent-overlay';
    overlay.setAttribute('aria-hidden', 'true');
    var wrap = document.createElement('div');
    wrap.id = 'trekko-consent-wrap';
    wrap.innerHTML =
      '<div id="trekko-consent-banner" role="dialog" aria-modal="false" aria-label="Preferências de privacidade e cookies">' +
        '<div id="trekko-consent-inner">' +
          '<div class="trekko-consent-text">' +
            '<strong>Sua privacidade importa</strong>' +
            '<p>Usamos cookies essenciais para o site funcionar. Com a sua permissão, também usamos cookies de análise (Google Analytics) e de publicidade (Google AdSense). Saiba mais na <a href="/politica-de-cookies/">Política de Cookies</a>.</p>' +
          '</div>' +
          '<div class="trekko-consent-btns">' +
            '<button id="trekko-btn-custom" type="button">Gerenciar preferências</button>' +
            '<button id="trekko-btn-reject" type="button">Recusar não essenciais</button>' +
            '<button id="trekko-btn-accept" type="button">Aceitar todos</button>' +
          '</div>' +
        '</div>' +
      '</div>' +
      '<div id="trekko-consent-settings" role="dialog" aria-modal="true" aria-label="Configurar cookies">' +
        '<div class="tcs-inner">' +
          '<h3>Configurar cookies</h3>' +
          '<div class="trekko-pref-row"><div class="trekko-pref-info"><strong>Essenciais</strong><p>Guardam a sua escolha de cookies e mantêm o site funcionando. Não podem ser desativados.</p></div><span class="trekko-always-on">Sempre ativo</span></div>' +
          '<div class="trekko-pref-row"><label class="trekko-pref-info" for="trekko-chk-analytics"><strong>Análise (Google Analytics)</strong><p>Medem visitas e páginas vistas para melhorarmos o conteúdo.</p></label><input type="checkbox" id="trekko-chk-analytics"></div>' +
          '<div class="trekko-pref-row"><label class="trekko-pref-info" for="trekko-chk-ads"><strong>Publicidade personalizada (Google AdSense)</strong><p>Permitem anúncios com base nas suas visitas. Sem esta opção, os anúncios exibidos não são personalizados.</p></label><input type="checkbox" id="trekko-chk-ads"></div>' +
          '<div class="trekko-settings-btns">' +
            '<button id="trekko-btn-back" type="button">Voltar</button>' +
            '<button id="trekko-btn-save" type="button">Salvar preferências</button>' +
          '</div>' +
        '</div>' +
      '</div>';
    document.body.appendChild(overlay);
    document.body.appendChild(wrap);
    ui = {
      overlay: overlay,
      banner: document.getElementById('trekko-consent-banner'),
      settings: document.getElementById('trekko-consent-settings'),
      chkA: document.getElementById('trekko-chk-analytics'),
      chkD: document.getElementById('trekko-chk-ads')
    };
    function close() {
      ui.banner.style.display = 'none';
      ui.settings.style.display = 'none';
      ui.overlay.style.display = 'none';
    }
    document.getElementById('trekko-btn-accept').addEventListener('click', function () { window._trekkoApplyConsent(true, true); close(); });
    document.getElementById('trekko-btn-reject').addEventListener('click', function () { window._trekkoApplyConsent(false, false); close(); });
    document.getElementById('trekko-btn-custom').addEventListener('click', function () { showPanel(true); });
    document.getElementById('trekko-btn-back').addEventListener('click', function () {
      if (api.has()) { close(); } else { showPanel(false); }
    });
    document.getElementById('trekko-btn-save').addEventListener('click', function () {
      window._trekkoApplyConsent(ui.chkA.checked, ui.chkD.checked); close();
    });
    return ui;
  }

  function showPanel(settings) {
    var run = function () {
      build();
      ui.chkA.checked = api.analytics();
      ui.chkD.checked = api.ads();
      ui.banner.style.display = settings ? 'none' : 'block';
      ui.settings.style.display = settings ? 'block' : 'none';
      ui.overlay.style.display = settings ? 'block' : 'none';
    };
    if (document.body) run(); else document.addEventListener('DOMContentLoaded', run);
  }

  /* Links "Preferências de cookies" */
  function addFooterLinks() {
    if (document.querySelector('footer [data-trekko-cookie-prefs]')) return;
    var links = document.querySelectorAll('footer a[href^="/politica-de-cookies"]');
    if (!links.length) return;
    var a = links[0];
    var item = a.parentNode && a.parentNode.tagName === 'LI' ? a.parentNode : a;
    var clone = item.cloneNode(true);
    var link = clone.tagName === 'A' ? clone : clone.querySelector('a');
    if (!link) return;
    link.setAttribute('href', '#preferencias-cookies');
    link.setAttribute('data-trekko-cookie-prefs', '');
    link.removeAttribute('target');
    link.textContent = 'Preferências de cookies';
    item.parentNode.insertBefore(clone, item.nextSibling);
  }

  document.addEventListener('click', function (e) {
    var t = e.target && e.target.closest ? e.target.closest('[data-trekko-cookie-prefs],a[href="#preferencias-cookies"]') : null;
    if (!t) return;
    e.preventDefault();
    showPanel(true);
  });

  function onReady() {
    addFooterLinks();
    if (location.hash === '#preferencias-cookies') showPanel(true);
    else if (!api.has()) setTimeout(function () { showPanel(false); }, 400);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', onReady);
  else onReady();
})();
