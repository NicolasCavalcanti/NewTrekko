/* Trekko: troca "Entrar" e "Cadastrar" por "Sair" e "Meu perfil" para quem já entrou.
   Só lê a sessão que o próprio site guarda neste navegador. */
(function () {
  'use strict';
  var KEY = 'sb-nyvfwvydcwmbafzxfozk-auth-token';
  function sessao() {
    try {
      var s = JSON.parse(localStorage.getItem(KEY) || 'null');
      if (s && s.currentSession) s = s.currentSession;
      return s && s.user ? s : null;
    } catch (e) { return null; }
  }
  function iniciar() {
    var s = sessao();
    var menus = document.querySelectorAll('[data-tk-conta]');
    if (s) {
      var m = s.user.user_metadata || {};
      var nome = String(m.name || m.full_name || '').trim().split(/\s+/)[0];
      for (var i = 0; i < menus.length; i++) {
        menus[i].textContent = '';
        var a = document.createElement('a');
        a.className = 'tkh-b tkh-b--cheio';
        a.href = '/perfil/';
        a.textContent = 'Meu perfil';
        if (nome) a.title = 'Conta de ' + nome;
        var b = document.createElement('a');
        b.className = 'tkh-b';
        b.href = '/perfil/?sair=1';
        b.textContent = 'Sair';
        menus[i].appendChild(b);
        menus[i].appendChild(a);
      }
    }
    var menu = document.querySelector('.tkh-menu');
    if (menu) {
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && menu.open) { menu.open = false; menu.querySelector('summary').focus(); }
      });
      document.addEventListener('click', function (e) {
        if (menu.open && !menu.contains(e.target)) menu.open = false;
      });
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar);
  else iniciar();
})();
