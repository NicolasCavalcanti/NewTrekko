/* Trekko — pagamento por PIX (Asaas) no app. Carregado antes do app (index.html).
 * Expõe:
 *   window.__trekkoPay  — telas: checkout, resume, resumeByExpedition, cancelByExpedition, contest,
 *                         removeExpedition, refundText, remember/isPending
 *   window.__trekkoApi  — responde às chamadas /api/trpc/ que o app ainda faz (reservas, painel do guia, PIX do guia)
 * O cliente do Supabase é o do próprio app (window.__trekkoSb, exposto em useAuth).
 * Nenhuma chave secreta aqui: o app só usa a chave pública (anon) e a sessão do usuário. */
(() => {
  'use strict';
  const FALLBACK_URL = 'https://nyvfwvydcwmbafzxfozk.supabase.co';
  const statusCache = new Map();
  let trailsPromise = null;

  // ─── utilidades ────────────────────────────────────────────────────────────
  const brl = (v) => new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(Number(v || 0));
  const onlyDigits = (s) => String(s || '').replace(/\D/g, '');
  const fmtCpf = (s) => onlyDigits(s).slice(0, 11).replace(/(\d{3})(\d)/, '$1.$2').replace(/(\d{3})(\d)/, '$1.$2').replace(/(\d{3})(\d{1,2})$/, '$1-$2');
  function cpfOk(d) {
    if (!/^\d{11}$/.test(d) || /^(\d)\1{10}$/.test(d)) return false;
    let s = 0;
    for (let i = 0; i < 9; i++) s += +d[i] * (10 - i);
    let r = (s * 10) % 11; if (r === 10) r = 0;
    if (r !== +d[9]) return false;
    s = 0;
    for (let i = 0; i < 10; i++) s += +d[i] * (11 - i);
    r = (s * 10) % 11; if (r === 10) r = 0;
    return r === +d[10];
  }
  const dateOnly = (iso) => (iso ? new Date(String(iso).slice(0, 10) + 'T12:00:00') : null);
  const fmtDate = (iso, opts) => (iso ? dateOnly(iso).toLocaleDateString('pt-BR', opts || { day: '2-digit', month: '2-digit', year: 'numeric' }) : '');
  const fmtTime = (iso) => new Date(iso).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });

  function h(tag, attrs, ...kids) {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === false || v == null) continue;
      if (k === 'class') n.className = v;
      else if (k === 'html') n.innerHTML = v;
      else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
      else n.setAttribute(k, v === true ? '' : v);
    }
    for (const c of kids.flat()) if (c != null && c !== false) n.append(c.nodeType ? c : document.createTextNode(String(c)));
    return n;
  }

  class PayError extends Error {
    constructor(code, message) { super(message); this.code = code; }
  }

  function client() {
    const sb = window.__trekkoSb;
    if (!sb) throw new PayError('client', 'O app ainda está carregando. Tente de novo em instantes.');
    return sb;
  }
  const baseUrl = () => String((window.__trekkoSb && window.__trekkoSb.supabaseUrl) || FALLBACK_URL).replace(/\/$/, '');

  async function rpc(name, args) {
    const { data, error } = await client().rpc(name, args || {});
    if (error) {
      if (error.code === 'PGRST202' || /Could not find the function/i.test(error.message || '')) {
        throw new PayError('not_ready', 'Pagamentos pelo site ainda não estão disponíveis.');
      }
      throw new PayError('db', error.message || 'Erro ao consultar');
    }
    return data;
  }

  async function call(path, body) {
    const sb = client();
    const { data } = await sb.auth.getSession();
    const token = data && data.session && data.session.access_token;
    if (!token) throw new PayError('login', 'Entre na sua conta para continuar.');
    let r;
    try {
      r = await fetch(baseUrl() + '/functions/v1/pagamentos' + path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + token, apikey: sb.supabaseKey || '' },
        body: JSON.stringify(body || {}),
      });
    } catch {
      throw new PayError('network', 'Sem conexão com o servidor de pagamentos. Verifique a internet e tente de novo.');
    }
    let j = null;
    try { j = await r.json(); } catch { j = null; }
    if (!j) throw new PayError('server', r.status === 404 ? 'Pagamentos pelo site ainda não estão disponíveis.' : 'O servidor de pagamentos não respondeu. Tente de novo.');
    return j;
  }

  // ─── estilos do modal (cores do app) ───────────────────────────────────────
  function ensureCss() {
    if (document.getElementById('tkp-css')) return;
    const css = `
.tkp-ov{position:fixed;inset:0;z-index:2147483000;background:rgba(10,20,15,.55);display:flex;align-items:flex-start;justify-content:center;padding:4vh 12px;overflow-y:auto;pointer-events:auto;font-family:Inter,ui-sans-serif,system-ui,sans-serif}
.tkp-card{position:relative;width:100%;max-width:460px;background:var(--background,#fbfaf7);color:var(--foreground,#1f2a24);border:1px solid var(--border,#ddd);border-radius:14px;box-shadow:0 20px 50px rgba(0,0,0,.25);padding:22px 22px 20px;line-height:1.45;font-size:15px}
.tkp-card h2{font-family:Sora,Inter,ui-sans-serif,sans-serif;font-size:20px;font-weight:700;margin:0 28px 4px 0}
.tkp-sub{color:var(--muted-foreground,#5f6b64);font-size:14px;margin:0 0 14px}
.tkp-x{position:absolute;top:10px;right:10px;width:34px;height:34px;border:0;border-radius:8px;background:transparent;color:inherit;font-size:22px;line-height:1;cursor:pointer}
.tkp-x:hover{background:var(--muted,#eee)}
.tkp-box{background:var(--muted,#f1efe9);border-radius:10px;padding:12px 14px;margin:10px 0;font-size:14px}
.tkp-row{display:flex;justify-content:space-between;gap:10px;margin:3px 0}
.tkp-total{font-weight:700;font-size:17px}
.tkp-warn{background:#fff6e5;border:1px solid #f3d28b;color:#6b4a00;border-radius:10px;padding:10px 12px;font-size:13.5px;margin:10px 0}
.tkp-ok{background:#eaf7ef;border:1px solid #a7dbb9;color:#14532d;border-radius:10px;padding:12px 14px;margin:10px 0}
.tkp-err{background:#fdecec;border:1px solid #f2b8b8;color:#8a1c1c;border-radius:10px;padding:10px 12px;font-size:14px;margin:10px 0}
.tkp-lbl{display:block;font-size:13px;font-weight:600;margin:12px 0 4px}
.tkp-in{width:100%;box-sizing:border-box;border:1px solid var(--border,#ccc);border-radius:8px;padding:10px 11px;font:inherit;background:#fff;color:#111}
.tkp-in:focus{outline:2px solid var(--primary,#2f6b4f);outline-offset:1px}
.tkp-chk{display:flex;gap:9px;align-items:flex-start;font-size:13.5px;margin:14px 0 4px}
.tkp-chk input{margin-top:3px;width:17px;height:17px;flex:0 0 auto}
.tkp-small{font-size:12.5px;color:var(--muted-foreground,#5f6b64);margin:8px 0}
.tkp-card a{color:var(--primary,#2f6b4f);text-decoration:underline}
.tkp-card a.tkp-btn{display:flex;align-items:center;justify-content:center;color:var(--primary-foreground,#fff);text-decoration:none}
.tkp-card a.tkp-btn.sec{color:inherit}
.tkp-btns{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}
.tkp-btn{flex:1 1 auto;min-height:44px;border-radius:9px;border:1px solid transparent;padding:10px 14px;font:inherit;font-weight:600;cursor:pointer;background:var(--primary,#2f6b4f);color:var(--primary-foreground,#fff)}
.tkp-btn[disabled]{opacity:.5;cursor:not-allowed}
.tkp-btn.sec{background:transparent;color:inherit;border-color:var(--border,#ccc)}
.tkp-btn.danger{background:var(--destructive,#c0392b);color:#fff}
.tkp-qr{display:block;width:220px;height:220px;margin:6px auto;image-rendering:pixelated;background:#fff;border-radius:8px;border:1px solid var(--border,#ddd)}
.tkp-code{width:100%;box-sizing:border-box;font-family:ui-monospace,Menlo,monospace;font-size:12px;height:64px;resize:none;border:1px solid var(--border,#ccc);border-radius:8px;padding:8px;background:#fff;color:#111}
.tkp-status{display:flex;align-items:center;gap:9px;font-size:14px;margin:10px 0}
.tkp-spin{width:16px;height:16px;border-radius:50%;border:2px solid currentColor;border-right-color:transparent;animation:tkp-r .8s linear infinite;flex:0 0 auto}
@keyframes tkp-r{to{transform:rotate(360deg)}}
.tkp-radio{display:flex;gap:9px;align-items:flex-start;margin:6px 0;font-size:14px}
@media (max-width:420px){.tkp-card{padding:18px 15px}.tkp-qr{width:200px;height:200px}}`;
    document.head.append(h('style', { id: 'tkp-css' }, css));
  }

  // ─── modal ─────────────────────────────────────────────────────────────────
  function openModal(onClose) {
    ensureCss();
    const prevFocus = document.activeElement;
    const prevOverflow = document.body.style.overflow;
    let busy = false;
    let closed = false;
    const card = h('div', { class: 'tkp-card' });
    const ov = h('div', { class: 'tkp-ov', role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': 'tkp-title' }, card);
    const m = {
      card,
      set(...nodes) {
        card.replaceChildren(h('button', { class: 'tkp-x', type: 'button', 'aria-label': 'Fechar janela', onclick: () => m.close() }, '×'),
          ...nodes.flat().filter((n) => n != null && n !== false));
        const f = card.querySelector('input:not([type=hidden]),textarea:not([readonly]),button.tkp-btn');
        if (f) setTimeout(() => f.focus(), 30);
      },
      busy(v) { busy = v; },
      close(force) {
        if (closed || (busy && !force)) return;
        closed = true;
        ov.remove();
        document.removeEventListener('keydown', onKey, true);
        document.body.style.overflow = prevOverflow;
        if (prevFocus && prevFocus.focus) try { prevFocus.focus(); } catch { /* */ }
        if (onClose) onClose();
      },
      get closed() { return closed; },
    };
    function onKey(e) {
      if (e.key === 'Escape') { e.stopPropagation(); m.close(); }
      if (e.key === 'Tab') {
        const f = [...card.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]),textarea')];
        if (!f.length) return;
        const first = f[0], last = f[f.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    }
    document.addEventListener('keydown', onKey, true);
    document.body.style.overflow = 'hidden';
    document.body.append(ov);
    return m;
  }

  const title = (t, sub) => [h('h2', { id: 'tkp-title' }, t), sub ? h('p', { class: 'tkp-sub' }, sub) : null];
  const loading = (msg) => h('div', { class: 'tkp-status' }, h('span', { class: 'tkp-spin', 'aria-hidden': 'true' }), msg || 'Carregando…');
  const errorBox = (msg) => h('div', { class: 'tkp-err', role: 'alert' }, msg);

  function messageModal(t, msg, opts) {
    return new Promise((resolve) => {
      const m = openModal(() => resolve());
      m.set(...title(t), h('div', { class: (opts && opts.kind) || 'tkp-box' }, msg),
        h('div', { class: 'tkp-btns' },
          opts && opts.link ? h('a', { class: 'tkp-btn sec', href: opts.link.href, style: 'text-align:center;text-decoration:none' }, opts.link.text) : null,
          h('button', { class: 'tkp-btn', type: 'button', onclick: () => m.close() }, 'Entendi')));
    });
  }

  function policyText(info) {
    const days = info.refundFullDays || 7;
    const w = info.withdrawal && info.withdrawal.enabled ? info.withdrawal : null;
    const wText = w ? ` Compras pelo site também podem ser canceladas com reembolso integral em até ${w.days} dias do pagamento, se faltarem pelo menos ${w.minHours} horas para o dia da expedição.` : '';
    if (info.daysUntilTrip >= days) {
      return `Se você cancelar até ${fmtDate(info.refundDeadline)} (${days} dias antes), recebe o valor integral de volta por PIX. ` +
        'Depois disso não há reembolso, exceto se o guia cancelar ou a expedição não acontecer.' + wText;
    }
    return `Faltam menos de ${days} dias para a expedição: se você desistir, não há reembolso` +
      (w ? `, a não ser dentro de ${w.days} dias do pagamento e com pelo menos ${w.minHours} horas de antecedência. ` : '. ') +
      'Você recebe o valor integral de volta se o guia cancelar ou se a expedição não acontecer.';
  }

  // ─── checkout ──────────────────────────────────────────────────────────────
  function checkout(opts) {
    const exp = (opts && opts.expedition) || {};
    const qty = Math.max(1, Number((opts && opts.quantity) || 1));
    const user = (opts && opts.user) || {};
    return new Promise((resolve) => {
      let result = { status: 'cancelled' };
      const m = openModal(() => resolve(result));
      m.set(...title('Reservar com PIX'), loading('Preparando o pagamento…'));
      (async () => {
        let info;
        try {
          info = await rpc('pay_checkout_info', { p_expedition_id: Number(exp.id) });
        } catch (e) {
          result = { status: 'unavailable' };
          m.set(...title('Pagamento pelo site em breve'),
            h('div', { class: 'tkp-box' }, e.code === 'not_ready' || e.code === 'db'
              ? 'As reservas com pagamento pelo site abrem em breve. Sua vaga não foi reservada e nada foi cobrado.'
              : e.message),
            h('div', { class: 'tkp-btns' }, h('button', { class: 'tkp-btn', type: 'button', onclick: () => m.close() }, 'Entendi')));
          return;
        }
        if (!info || info.ok === false) { m.set(...title('Não foi possível reservar'), errorBox((info && info.error) || 'Erro ao consultar a expedição.')); return; }
        if (!info.enabled) {
          result = { status: 'unavailable' };
          m.set(...title('Pagamento pelo site em breve'),
            h('div', { class: 'tkp-box' }, 'As reservas com pagamento pelo site abrem em breve. Sua vaga não foi reservada e nada foi cobrado.'),
            h('div', { class: 'tkp-btns' }, h('button', { class: 'tkp-btn', type: 'button', onclick: () => m.close() }, 'Entendi')));
          return;
        }
        if (info.enrollment && info.enrollment.status === 'confirmed') {
          result = { status: 'paid' };
          m.set(...title('Você já tem reserva'), h('div', { class: 'tkp-ok' }, 'Sua reserva nesta expedição já está confirmada.'),
            h('div', { class: 'tkp-btns' }, h('a', { class: 'tkp-btn', href: '/reservas', style: 'text-align:center;text-decoration:none' }, 'Ver minhas reservas')));
          return;
        }
        if (info.enrollment && info.enrollment.status === 'pending_payment' && info.enrollment.chargeStatus === 'pending') {
          return payStep(m, info, { expeditionId: info.expeditionId, spots: info.enrollment.spots }, (r) => { result = r; });
        }
        reviewStep(m, info, qty, user, (r) => { result = r; });
      })();
    });
  }

  function reviewStep(m, info, qty, user, setResult, errMsg) {
    const total = Math.round(info.unitPrice * qty * 100) / 100;
    let changeDoc = !!info.needCpf;
    const name = h('input', { class: 'tkp-in', id: 'tkp-name', autocomplete: 'name', value: info.customerName || user.name || '', maxlength: '120' });
    const cpf = h('input', { class: 'tkp-in', id: 'tkp-cpf', inputmode: 'numeric', autocomplete: 'off', placeholder: '000.000.000-00', maxlength: '14' });
    const agree = h('input', { type: 'checkbox', id: 'tkp-agree' });
    const btn = h('button', { class: 'tkp-btn', type: 'button', disabled: true }, `Gerar PIX de ${brl(total)}`);
    const err = h('div');
    const docWrap = h('div');
    function renderDoc() {
      docWrap.replaceChildren(changeDoc
        ? h('div', {},
          h('label', { class: 'tkp-lbl', for: 'tkp-name' }, 'Nome completo de quem paga'), name,
          h('label', { class: 'tkp-lbl', for: 'tkp-cpf' }, 'CPF de quem paga'), cpf)
        : h('p', { class: 'tkp-small' }, `Pagador: ${info.customerName || 'você'} · CPF final ${info.docLast4 || '••••'} · `,
          h('a', { href: '#', onclick: (e) => { e.preventDefault(); changeDoc = true; renderDoc(); validate(); } }, 'trocar')));
    }
    function validate() {
      const ok = agree.checked && (!changeDoc || (cpfOk(onlyDigits(cpf.value)) && name.value.trim().length >= 3));
      btn.disabled = !ok;
      return ok;
    }
    cpf.addEventListener('input', () => { cpf.value = fmtCpf(cpf.value); validate(); });
    name.addEventListener('input', validate);
    agree.addEventListener('change', validate);
    btn.addEventListener('click', async () => {
      if (!validate()) return;
      btn.disabled = true; m.busy(true);
      err.replaceChildren(loading('Gerando o PIX…'));
      const body = { expeditionId: info.expeditionId, spots: qty };
      if (changeDoc) { body.cpf = onlyDigits(cpf.value); body.name = name.value.trim(); }
      let r;
      try { r = await call('/checkout', body); } catch (e) { r = { ok: false, error: e.message }; }
      m.busy(false);
      if (r.ok) return payStep(m, info, body, setResult, r);
      if (r.code === 'need_cpf') { changeDoc = true; renderDoc(); }
      err.replaceChildren(errorBox(r.error || 'Não foi possível gerar o PIX.'));
      validate();
    });
    renderDoc();
    m.set(...title('Reservar com PIX', info.title),
      h('div', { class: 'tkp-box' },
        h('div', { class: 'tkp-row' }, h('span', {}, 'Data'), h('strong', {}, fmtDate(info.tripDate, { weekday: 'short', day: '2-digit', month: 'long', year: 'numeric' }))),
        h('div', { class: 'tkp-row' }, h('span', {}, `${qty} vaga${qty > 1 ? 's' : ''} × ${brl(info.unitPrice)}`), h('span', { class: 'tkp-total' }, brl(total)))),
      h('div', { class: info.daysUntilTrip >= (info.refundFullDays || 7) ? 'tkp-box' : 'tkp-warn' }, h('strong', {}, 'Cancelamento: '), policyText(info)),
      h('p', { class: 'tkp-small' }, `O PIX vale por ${info.holdMinutes || 30} minutos e a vaga fica guardada nesse tempo.`),
      docWrap,
      h('label', { class: 'tkp-chk', for: 'tkp-agree' }, agree,
        h('span', { html: 'Li e aceito os <a href="/termos-de-uso/#pagamentos" target="_blank" rel="noopener">Termos de Uso</a>, inclusive a política de cancelamento.' })),
      h('p', { class: 'tkp-small', html: 'Para emitir o PIX, nome, CPF e e-mail de quem paga vão para o Asaas, a instituição de pagamento que processa a cobrança. O Trekko guarda só os 4 últimos dígitos do CPF. <a href="/privacidade/#pagamentos" target="_blank" rel="noopener">Privacidade</a>.' }),
      err, errMsg ? errorBox(errMsg) : null,
      h('div', { class: 'tkp-btns' }, h('button', { class: 'tkp-btn sec', type: 'button', onclick: () => m.close() }, 'Voltar'), btn));
  }

  function payStep(m, info, req, setResult, first) {
    let data = first || null;
    let timer = null, tick = null, stopped = false, startedAt = Date.now();
    const qr = h('img', { class: 'tkp-qr', alt: 'QR Code do PIX' });
    const code = h('textarea', { class: 'tkp-code', readonly: true, 'aria-label': 'Código PIX copia e cola' });
    const copyBtn = h('button', { class: 'tkp-btn', type: 'button' }, 'Copiar código PIX');
    const statusLine = h('div', { class: 'tkp-status', role: 'status', 'aria-live': 'polite' }, h('span', { class: 'tkp-spin', 'aria-hidden': 'true' }), 'Aguardando o pagamento — a confirmação aparece aqui sozinha.');
    const timeLine = h('p', { class: 'tkp-small' });
    const extra = h('div');
    const amount = h('span', { class: 'tkp-total' });
    copyBtn.addEventListener('click', async () => {
      try { await navigator.clipboard.writeText(code.value); }
      catch { code.select(); try { document.execCommand('copy'); } catch { /* */ } }
      copyBtn.textContent = 'Copiado!';
      setTimeout(() => { copyBtn.textContent = 'Copiar código PIX'; }, 2000);
    });
    const stop = () => { stopped = true; clearTimeout(timer); clearInterval(tick); };
    const origClose = m.close;
    m.close = (force) => { stop(); origClose(force); };
    setResult({ status: 'pending', enrollmentId: data && data.enrollmentId });

    function render(d) {
      if (d.pixImage) qr.src = 'data:image/png;base64,' + d.pixImage;
      if (d.pixPayload) code.value = d.pixPayload;
      amount.textContent = brl(d.amount);
      extra.replaceChildren(
        d.invoiceUrl ? h('p', { class: 'tkp-small' }, 'Prefere outra tela? ', h('a', { href: d.invoiceUrl, target: '_blank', rel: 'noopener' }, 'Abrir a cobrança no Asaas')) : null,
        d.env === 'sandbox' ? h('div', { class: 'tkp-warn' }, 'Ambiente de testes do Asaas: nenhum valor real é cobrado. ',
          h('button', { class: 'tkp-btn sec', type: 'button', style: 'margin-top:8px;width:100%', onclick: simulate }, 'Simular pagamento (teste)')) : null);
    }
    async function simulate(e) {
      e.target.disabled = true;
      const r = await call('/sandbox/pagar', { enrollmentId: data.enrollmentId }).catch((x) => ({ ok: false, error: x.message }));
      if (!r.ok) { e.target.disabled = false; statusLine.replaceChildren(r.error || 'Falha ao simular.'); return; }
      poll(0);
    }
    function updateTime() {
      if (!data || !data.holdExpiresAt) return;
      const left = new Date(data.holdExpiresAt).getTime() - Date.now();
      if (left <= 0) { timeLine.textContent = 'O prazo deste PIX terminou.'; return; }
      const mm = Math.floor(left / 60000), ss = Math.floor((left % 60000) / 1000);
      timeLine.textContent = `Pague até ${fmtTime(data.holdExpiresAt)} (faltam ${mm}:${String(ss).padStart(2, '0')}). Depois disso a vaga é liberada.`;
    }
    function done(st) {
      stop(); m.busy(false);
      if (st.chargeStatus === 'paid' && st.enrollmentStatus === 'confirmed') {
        setResult({ status: 'paid', enrollmentId: st.enrollmentId });
        statusCache.set(Number(info.expeditionId), 'confirmed');
        m.set(...title('Pagamento confirmado!'),
          h('div', { class: 'tkp-ok' }, h('strong', {}, 'Sua vaga está garantida. '), `Data: ${fmtDate(info.tripDate)}. O ponto de encontro e os detalhes ficam em Minhas Reservas.`),
          h('div', { class: 'tkp-btns' },
            h('button', { class: 'tkp-btn sec', type: 'button', onclick: () => m.close() }, 'Fechar'),
            h('a', { class: 'tkp-btn', href: '/reservas', style: 'text-align:center;text-decoration:none' }, 'Ver minhas reservas')));
        return;
      }
      if (st.chargeStatus === 'paid') {
        setResult({ status: 'refund' });
        m.set(...title('Pagamento recebido, mas a vaga não pôde ser mantida'),
          h('div', { class: 'tkp-warn' }, 'O PIX chegou depois do prazo e a vaga já tinha sido ocupada (ou a reserva foi cancelada). O valor integral volta automaticamente para a conta que pagou.'),
          h('div', { class: 'tkp-btns' }, h('a', { class: 'tkp-btn', href: '/reservas', style: 'text-align:center;text-decoration:none' }, 'Ver minhas reservas')));
        return;
      }
      setResult({ status: 'expired' });
      statusCache.delete(Number(info.expeditionId));
      m.set(...title('O prazo do PIX terminou'),
        h('div', { class: 'tkp-box' }, 'A vaga foi liberada e nada foi cobrado. Se ainda quiser ir, gere um novo PIX.'),
        h('div', { class: 'tkp-btns' },
          h('button', { class: 'tkp-btn sec', type: 'button', onclick: () => m.close() }, 'Fechar'),
          h('button', { class: 'tkp-btn', type: 'button', onclick: () => { m.close(true); checkout({ expedition: { id: info.expeditionId }, quantity: req.spots }); } }, 'Gerar novo PIX')));
    }
    async function poll(delay) {
      clearTimeout(timer);
      timer = setTimeout(async () => {
        if (stopped || m.closed) return;
        if (document.hidden) return poll(5000);
        let st;
        try { st = await call('/status', { enrollmentId: data.enrollmentId }); } catch { st = null; }
        if (stopped || m.closed) return;
        if (st && st.ok) {
          if (st.pixImage && !qr.src) qr.src = 'data:image/png;base64,' + st.pixImage;
          if (st.pixPayload && !code.value) code.value = st.pixPayload;
          if (st.chargeStatus === 'paid' || st.enrollmentStatus === 'cancelled' || ['expired', 'cancelled'].includes(st.chargeStatus)) return done(st);
        }
        poll(Date.now() - startedAt > 120000 ? 8000 : 4000);
      }, delay);
    }

    const body = () => [
      ...title('Pague com PIX', info.title),
      h('div', { class: 'tkp-row', style: 'align-items:center' }, h('span', {}, 'Valor'), amount),
      qr,
      h('label', { class: 'tkp-lbl', for: 'tkp-code' }, 'PIX copia e cola'),
      code, h('div', { class: 'tkp-btns' }, copyBtn),
      statusLine, timeLine,
      h('p', { class: 'tkp-small' }, 'Abra o app do seu banco, escolha PIX e leia o QR Code ou cole o código. Se fechar esta janela, a reserva continua em Minhas Reservas até o prazo acabar.'),
      extra,
      h('div', { class: 'tkp-btns' }, h('button', { class: 'tkp-btn sec', type: 'button', onclick: () => m.close() }, 'Fechar')),
    ];

    (async () => {
      if (!data) {
        m.set(...title('Pague com PIX', info.title), loading('Carregando o PIX…'));
        try { data = await call('/checkout', { expeditionId: req.expeditionId, spots: req.spots }); } catch (e) { data = { ok: false, error: e.message }; }
        if (!data.ok) { m.set(...title('Não foi possível abrir o PIX'), errorBox(data.error || 'Erro ao carregar o PIX.')); return; }
        setResult({ status: 'pending', enrollmentId: data.enrollmentId });
      }
      statusCache.set(Number(info.expeditionId), 'pending_payment');
      m.set(...body());
      code.id = 'tkp-code';
      render(data);
      updateTime();
      tick = setInterval(updateTime, 1000);
      poll(3000);
    })();
  }

  // Retomar um PIX pendente (Minhas Reservas / página da expedição)
  function resume(enrollmentId) {
    return new Promise((resolve) => {
      let result = { status: 'cancelled' };
      const m = openModal(() => resolve(result));
      m.set(...title('Pague com PIX'), loading('Carregando o PIX…'));
      (async () => {
        let st;
        try { st = await call('/status', { enrollmentId: Number(enrollmentId) }); } catch (e) { st = { ok: false, error: e.message }; }
        if (!st.ok) { m.set(...title('Não foi possível abrir o PIX'), errorBox(st.error || 'Reserva não encontrada.')); return; }
        if (st.chargeStatus !== 'pending' || st.enrollmentStatus !== 'pending_payment') {
          m.set(...title('Este PIX não está mais aberto'), h('div', { class: 'tkp-box' },
            st.chargeStatus === 'paid' ? 'O pagamento já foi confirmado.' : 'O prazo terminou ou a reserva foi cancelada. Nada foi cobrado.'));
          result = { status: st.chargeStatus === 'paid' ? 'paid' : 'expired' };
          return;
        }
        const res = await rpc('pay_reservation', { p_enrollment_id: Number(enrollmentId) }).catch(() => null);
        const info = {
          expeditionId: res && res.expeditionId, title: res && res.expedition && res.expedition.title,
          tripDate: res && res.expedition && String(res.expedition.startDate).slice(0, 10),
        };
        payStep(m, info, { expeditionId: info.expeditionId, spots: st.spots }, (r) => { result = r; }, { ok: true, ...st });
      })();
    });
  }

  async function resumeByExpedition(expeditionId) {
    const info = await rpc('pay_checkout_info', { p_expedition_id: Number(expeditionId) }).catch(() => null);
    if (!info || !info.enrollment) return { status: 'none' };
    return resume(info.enrollment.id);
  }

  // ─── cancelamento ──────────────────────────────────────────────────────────
  function refundText(s) {
    if (!s) return 'Tem certeza que deseja cancelar esta reserva?';
    if (s.status === 'pending_payment') return 'O PIX gerado será cancelado e nada será cobrado.';
    if (Number(s.refundIfCancel) > 0) return `Você recebe o valor integral (${brl(s.refundIfCancel)}) de volta por PIX, na conta que pagou.`;
    if (s.payment) return 'Faltam menos de 7 dias para a expedição: pela política de cancelamento, não há reembolso. Se o guia cancelar ou a expedição não acontecer, você recebe o valor integral.';
    return 'Tem certeza que deseja cancelar sua inscrição?';
  }

  async function cancelByExpedition(expeditionId) {
    let info, quote;
    try {
      info = await rpc('pay_checkout_info', { p_expedition_id: Number(expeditionId) });
      if (!info || !info.enrollment) return { fallback: true };
      quote = await rpc('pay_cancel_quote', { p_enrollment_id: info.enrollment.id });
    } catch (e) {
      if (e.code === 'not_ready' || e.code === 'client') return { fallback: true };
      quote = { ok: false, error: e.message };
    }
    // inscrição sem cobrança (gratuita ou anterior aos pagamentos): cancelamento antigo do app
    if (quote && quote.ok !== false && quote.kind === 'free') return { fallback: true };
    return new Promise((resolve) => {
      let result = { cancelled: false };
      const m = openModal(() => resolve(result));
      if (!quote || quote.ok === false) { m.set(...title('Cancelar reserva'), errorBox((quote && quote.error) || 'Erro ao consultar a reserva.')); return; }
      if (!quote.canCancel) {
        m.set(...title('Cancelar reserva'), h('div', { class: 'tkp-box' }, 'Esta reserva não pode mais ser cancelada pelo site. Se a expedição não aconteceu ou o guia não apareceu, abra uma contestação em Minhas Reservas.'),
          h('div', { class: 'tkp-btns' }, h('a', { class: 'tkp-btn', href: '/reservas' }, 'Minhas Reservas')));
        return;
      }
      const text = quote.kind === 'pending' ? 'O PIX gerado será cancelado e nada será cobrado.'
        : quote.kind === 'refund' ? `Você recebe o valor integral (${brl(quote.refund)}) de volta por PIX, na conta que pagou.`
          : `Faltam menos de ${quote.refundFullDays} dias: pela política de cancelamento, não há reembolso do valor pago (${brl(quote.amount)}).`;
      const go = h('button', { class: 'tkp-btn danger', type: 'button' }, 'Confirmar cancelamento');
      const err = h('div');
      go.addEventListener('click', async () => {
        go.disabled = true; m.busy(true);
        err.replaceChildren(loading('Cancelando…'));
        const r = await call('/cancelar', { enrollmentId: info.enrollment.id }).catch((e) => ({ ok: false, error: e.message }));
        m.busy(false);
        if (!r.ok) { go.disabled = false; err.replaceChildren(errorBox(r.error || 'Não foi possível cancelar.')); return; }
        result = { cancelled: true, spots: r.spots || info.enrollment.spots, kind: r.kind };
        statusCache.delete(Number(expeditionId));
        m.set(...title('Reserva cancelada'), h('div', { class: 'tkp-ok' }, r.message),
          h('div', { class: 'tkp-btns' }, h('button', { class: 'tkp-btn', type: 'button', onclick: () => m.close() }, 'Fechar')));
      });
      m.set(...title('Cancelar reserva', info.title), h('div', { class: quote.kind === 'no_refund' ? 'tkp-warn' : 'tkp-box' }, text), err,
        h('div', { class: 'tkp-btns' }, h('button', { class: 'tkp-btn sec', type: 'button', onclick: () => m.close() }, 'Voltar'), go));
    });
  }

  // ─── contestação ───────────────────────────────────────────────────────────
  function contest(s) {
    return new Promise((resolve) => {
      let result = { opened: false };
      const m = openModal(() => resolve(result));
      const r1 = h('input', { type: 'radio', name: 'tkp-reason', value: 'guide_no_show', id: 'tkp-r1' });
      const r2 = h('input', { type: 'radio', name: 'tkp-reason', value: 'expedition_not_completed', id: 'tkp-r2' });
      const desc = h('textarea', { class: 'tkp-in', id: 'tkp-desc', rows: '4', maxlength: '2000', placeholder: 'Conte o que aconteceu (data, horário, o que foi combinado).' });
      const go = h('button', { class: 'tkp-btn', type: 'button', disabled: true }, 'Enviar contestação');
      const err = h('div');
      const valid = () => { go.disabled = !((r1.checked || r2.checked) && desc.value.trim().length >= 10); };
      [r1, r2].forEach((r) => r.addEventListener('change', valid));
      desc.addEventListener('input', valid);
      go.addEventListener('click', async () => {
        go.disabled = true; m.busy(true);
        const reason = r1.checked ? r1.value : r2.value;
        let r;
        try { r = await rpc('pay_contest_open', { p_enrollment_id: Number(s.id), p_reason: reason, p_description: desc.value.trim() }); }
        catch (e) { r = { ok: false, error: e.message }; }
        m.busy(false);
        if (!r || r.ok === false) { valid(); err.replaceChildren(errorBox((r && r.error) || 'Não foi possível abrir a contestação.')); return; }
        result = { opened: true };
        m.set(...title('Contestação aberta'), h('div', { class: 'tkp-ok' }, r.message),
          h('div', { class: 'tkp-btns' }, h('button', { class: 'tkp-btn', type: 'button', onclick: () => m.close() }, 'Fechar')));
      });
      const until = s && s.contestUntil ? ` Prazo: até ${new Date(s.contestUntil).toLocaleString('pt-BR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })}.` : '';
      m.set(...title('Contestar a expedição', s && s.expedition && s.expedition.title),
        h('p', { class: 'tkp-small' }, 'Use se o guia não apareceu ou se a expedição não foi realizada. O repasse desta reserva ao guia fica suspenso até o Trekko analisar.' + until),
        h('div', { class: 'tkp-radio' }, r1, h('label', { for: 'tkp-r1' }, 'O guia não compareceu')),
        h('div', { class: 'tkp-radio' }, r2, h('label', { for: 'tkp-r2' }, 'A expedição não foi realizada')),
        h('label', { class: 'tkp-lbl', for: 'tkp-desc' }, 'O que aconteceu'), desc, err,
        h('div', { class: 'tkp-btns' }, h('button', { class: 'tkp-btn sec', type: 'button', onclick: () => m.close() }, 'Voltar'), go));
    });
  }

  // ─── guia remove/cancela expedição ─────────────────────────────────────────
  function removeExpedition(exp) {
    return new Promise((resolve) => {
      let result = 'cancelled';
      const m = openModal(() => resolve(result));
      m.set(...title('Remover expedição'), loading());
      (async () => {
        let list = null;
        try { list = await rpc('pay_guide_reservations'); } catch { list = null; }
        const mine = (list || []).filter((x) => Number(x.expeditionId) === Number(exp.id));
        const paid = mine.filter((x) => ['paid', 'completed', 'released', 'contested', 'retained'].includes(x.status)).length;
        const pending = mine.filter((x) => x.status === 'pending').length;
        const free = mine.filter((x) => x.status === 'free').length;
        const money = mine.some((x) => x.status !== 'free');
        if (!money) {
          const go = h('button', { class: 'tkp-btn danger', type: 'button', onclick: () => { result = 'fallback'; m.close(); } }, 'Remover');
          m.set(...title('Remover expedição', exp.title || exp.trailName),
            h('div', { class: 'tkp-box' }, free ? `${free} inscrição(ões) gratuita(s) também serão removidas.` : 'A expedição sai do site.'),
            h('div', { class: 'tkp-btns' }, h('button', { class: 'tkp-btn sec', type: 'button', onclick: () => m.close() }, 'Voltar'), go));
          return;
        }
        const reason = h('textarea', { class: 'tkp-in', id: 'tkp-why', rows: '3', maxlength: '300', placeholder: 'Ex.: previsão de tempestade, trilha interditada.' });
        const err = h('div');
        const go = h('button', { class: 'tkp-btn danger', type: 'button' }, paid ? 'Cancelar e reembolsar' : 'Cancelar expedição');
        go.addEventListener('click', async () => {
          go.disabled = true; m.busy(true);
          err.replaceChildren(loading('Cancelando e pedindo os reembolsos…'));
          const r = await call('/guia/cancelar-expedicao', { expeditionId: exp.id, reason: reason.value.trim() }).catch((e) => ({ ok: false, error: e.message }));
          m.busy(false);
          if (!r.ok) { go.disabled = false; err.replaceChildren(errorBox(r.error || 'Não foi possível cancelar.')); return; }
          result = 'done';
          window.dispatchEvent(new Event('supabaseExpeditionsUpdated'));
          m.set(...title('Expedição cancelada'), h('div', { class: 'tkp-ok' }, r.message),
            h('div', { class: 'tkp-btns' }, h('button', { class: 'tkp-btn', type: 'button', onclick: () => m.close() }, 'Fechar')));
        });
        m.set(...title('Cancelar expedição', exp.title || exp.trailName),
          h('div', { class: 'tkp-warn' },
            paid ? `${paid} reserva(s) paga(s) recebem reembolso integral por PIX. ` : '',
            pending ? `${pending} PIX ainda não pago(s) serão cancelados. ` : '',
            'Os viajantes veem o cancelamento em Minhas Reservas. Não há repasse desta expedição.'),
          h('label', { class: 'tkp-lbl', for: 'tkp-why' }, 'Motivo (aparece para os viajantes)'), reason, err,
          h('div', { class: 'tkp-btns' }, h('button', { class: 'tkp-btn sec', type: 'button', onclick: () => m.close() }, 'Voltar'), go));
      })();
    });
  }

  // ─── ponte para as chamadas /api/trpc/ do app ──────────────────────────────
  function trails() {
    if (!trailsPromise) {
      trailsPromise = fetch('/data/trails.json').then((r) => r.json()).then((d) => {
        const arr = Array.isArray(d) ? d : (d.trails || []);
        return new Map(arr.map((t) => [Number(t.id), t]));
      }).catch(() => new Map());
    }
    return trailsPromise;
  }
  async function enrichTrails(list) {
    if (!Array.isArray(list)) return list;
    const map = await trails();
    return list.map((r) => {
      const t = map.get(Number(r.trail && r.trail.id));
      return t ? { ...r, trail: { ...r.trail, name: r.trail.name || t.name, city: t.city, uf: t.uf, imageUrl: t.imageUrl || null } } : r;
    });
  }
  const softNull = (fn) => async (i) => {
    try { return await fn(i); } catch (e) { if (e.code === 'not_ready' || e.code === 'client') return null; throw e; }
  };
  const handlers = {
    'payments.myReservations': softNull(async () => enrichTrails(await rpc('pay_my_reservations'))),
    'payments.cancelReservation': async (i) => {
      const r = await call('/cancelar', { enrollmentId: Number(i.id), reason: i.reason || null });
      if (!r.ok) throw new PayError(r.code, r.error || 'Não foi possível cancelar.');
      return { success: true, message: r.message, refundAmount: r.refundAmount || r.refundValue || 0 };
    },
    'payments.openContestation': async (i) => {
      const reason = i.reason === 'guide_no_show' ? 'guide_no_show' : 'expedition_not_completed';
      const r = await rpc('pay_contest_open', { p_enrollment_id: Number(i.reservationId), p_reason: reason, p_description: i.description || '' });
      if (!r || r.ok === false) throw new PayError('contest', (r && r.error) || 'Não foi possível abrir a contestação.');
      return r;
    },
    'payments.createCheckout': async (i) => {
      const r = await checkout({ expedition: { id: i.expeditionId }, quantity: i.quantity });
      return { checkoutUrl: null, status: r.status };
    },
    'expeditions.getGuideStats': softNull(() => rpc('pay_guide_stats')),
    'expeditions.getGuideReservations': softNull(() => rpc('pay_guide_reservations')),
    'expeditions.getGuidePayouts': softNull(() => rpc('pay_guide_payouts')),
    'guides.getMyVerification': softNull(() => rpc('pay_guide_verification')),
    'guides.savePixData': async (i) => {
      const r = await rpc('pay_guide_save_pix', {
        p_document_type: i.documentType, p_document_number: i.documentNumber, p_pix_key_type: i.pixKeyType, p_pix_key: i.pixKey,
        p_holder_name: i.pixKeyHolderName, p_accept_intermediation: !!i.acceptedIntermediationTerms,
        p_accept_payout: !!i.acceptedPayoutTerms, p_accept_contestation: !!i.acceptedContestationPolicy,
      });
      if (!r || r.ok === false) throw new PayError('pix', (r && r.error) || 'Erro ao salvar dados PIX.');
      return r;
    },
    'expeditions.participate': async (i) => { window.location.href = '/expedicao/?id=' + Number(i.expeditionId); return { success: true }; },
  };

  async function trpcFetch(input, init, fallback, sj) {
    const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
    const after = String(url).split('/api/trpc/')[1] || '';
    const [pathPart, query] = after.split('?');
    const paths = decodeURIComponent(pathPart || '').split(',').filter(Boolean);
    if (!paths.some((p) => handlers[p])) return fallback(input);
    let inputs = {};
    try {
      const method = String((init && init.method) || 'GET').toUpperCase();
      if (method === 'GET') {
        const raw = new URLSearchParams(query || '').get('input');
        if (raw) inputs = JSON.parse(raw);
      } else if (init && init.body) {
        inputs = JSON.parse(init.body);
      }
    } catch { inputs = {}; }
    const enc = (v) => (sj ? sj.serialize(v === undefined ? null : v) : { json: v === undefined ? null : v });
    const out = await Promise.all(paths.map(async (p, i) => {
      const raw = inputs[i] !== undefined ? inputs[i] : inputs[String(i)];
      let inp = raw;
      if (raw && typeof raw === 'object' && 'json' in raw) inp = sj ? sj.deserialize(raw) : raw.json;
      if (!handlers[p]) return { result: { data: enc(null) } };
      try {
        return { result: { data: enc(await handlers[p](inp || {})) } };
      } catch (e) {
        const message = (e && e.message) || 'Erro';
        return { error: enc({ message, code: -32600, data: { code: 'BAD_REQUEST', httpStatus: 400, path: p } }) };
      }
    }));
    return new Response(JSON.stringify(out), { status: 200, headers: { 'Content-Type': 'application/json' } });
  }

  window.__trekkoPay = {
    checkout, resume, resumeByExpedition, cancelByExpedition, contest, removeExpedition, refundText,
    remember(expeditionId, status) { if (status) statusCache.set(Number(expeditionId), status); else statusCache.delete(Number(expeditionId)); },
    isPending(expeditionId) { return statusCache.get(Number(expeditionId)) === 'pending_payment'; },
  };
  window.__trekkoApi = { fetch: trpcFetch, handlers };
})();
