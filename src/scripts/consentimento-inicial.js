/* Roda antes de qualquer etiqueta do Google. Nada é medido nem pedido até a pessoa escolher:
   Consent Mode v2 nasce negado, a análise só carrega com aceite e os anúncios ficam em pausa. */
(function (w) {
  var CHAVE = 'trekko_lgpd_consent', ANO = 365 * 864e5, escolha = null;
  try {
    var g = JSON.parse(localStorage.getItem(CHAVE) || 'null');
    if (g && g.ts && Date.now() - new Date(g.ts).getTime() < ANO) escolha = g; else localStorage.removeItem(CHAVE);
  } catch (e) {}
  w.dataLayer = w.dataLayer || [];
  w.gtag = w.gtag || function () { w.dataLayer.push(arguments); };
  function sinais(e) {
    var a = e && e.analytics ? 'granted' : 'denied', d = e && e.ads ? 'granted' : 'denied';
    return { analytics_storage: a, ad_storage: d, ad_user_data: d, ad_personalization: d };
  }
  function anuncios(e) {
    var q = (w.adsbygoogle = w.adsbygoogle || []);
    if (!e) { q.pauseAdRequests = 1; return; }
    q.requestNonPersonalizedAds = e.ads ? 0 : 1;
    q.pauseAdRequests = 0;
  }
  w.gtag('consent', 'default', sinais(escolha));
  anuncios(escolha);
  w.trekkoConsentimento = {
    escolha: escolha,
    gravar: function (analytics, ads) {
      this.escolha = { analytics: !!analytics, ads: !!ads, ts: new Date().toISOString() };
      try { localStorage.setItem(CHAVE, JSON.stringify(this.escolha)); } catch (e) {}
      w.gtag('consent', 'update', sinais(this.escolha));
      anuncios(this.escolha);
      w.dispatchEvent(new CustomEvent('trekko:consentimento', { detail: this.escolha }));
    }
  };
})(window);
