import { lerSessao } from './sessao';
import { evento } from './medicao';

/** Favorito sem recarregar: quem não entrou é levado ao login e volta para a mesma ficha. */
const botao = document.querySelector<HTMLButtonElement>('[data-favorito]');
if (botao) {
  const id = Number(botao.dataset.favorito);
  const aviso = document.querySelector('[data-favorito-aviso]')!;
  const sessao = lerSessao();
  const pintar = (sim: boolean) => { botao.setAttribute('aria-pressed', String(sim)); botao.textContent = sim ? 'Nos seus favoritos' : 'Salvar nos favoritos'; };
  pintar(!!sessao?.user.user_metadata?.favorites?.map(Number).includes(id));
  botao.hidden = false;
  botao.addEventListener('click', async () => {
    if (!lerSessao()) { location.href = `/perfil/?entrar=1&favoritar=${id}&voltar=${encodeURIComponent(location.pathname)}`; return; }
    botao.disabled = true; aviso.textContent = '';
    try {
      const { servicos } = await import('../app/servicos');
      const sim = botao.getAttribute('aria-pressed') !== 'true';
      await servicos.conta.favorito(id, sim);
      pintar(sim); evento(sim ? 'favorite_add' : 'favorite_remove', { trail_id: id });
    } catch (e) { aviso.textContent = e instanceof Error ? e.message : 'Não foi possível salvar agora.'; }
    botao.disabled = false;
  });
}

/** Expedições de guias nesta trilha: a seção só aparece se houver alguma aberta. */
const secao = document.querySelector<HTMLElement>('[data-expedicoes]');
if (secao) {
  const ver = async () => {
    try {
      const { servicos } = await import('../app/servicos');
      const lista = (await servicos.expedicoes.abertas()).filter((e) => e.trilhaId === Number(secao.dataset.expedicoes));
      if (!lista.length) return;
      const h = document.createElement('h2'); h.textContent = 'Expedições abertas nesta trilha';
      const ul = document.createElement('ul'); ul.className = 'pilha'; ul.style.cssText = 'list-style:none;padding:0;margin-top:1rem';
      for (const e of lista) {
        const li = document.createElement('li'); li.className = 'item';
        const a = document.createElement('a'); a.href = `/expedicao/?id=${e.id}`; a.textContent = e.titulo || e.trilha; a.style.fontWeight = '600';
        const p = document.createElement('p'); p.textContent = `${new Date(e.inicio).toLocaleDateString('pt-BR', { timeZone: 'America/Sao_Paulo' })}, com ${e.guia}. ${e.vagas > 0 ? `${e.vagas} ${e.vagas === 1 ? 'vaga' : 'vagas'}` : 'Lotada'}.`;
        li.append(a, p); ul.append(li);
      }
      secao.replaceChildren(h, ul); secao.hidden = false;
    } catch { /* sem expedições ou sem conexão: a ficha segue completa */ }
  };
  new IntersectionObserver((e, o) => { if (e[0]!.isIntersecting) { o.disconnect(); void ver(); } }, { rootMargin: '600px' }).observe(document.getElementById('fontes')!);
}
