/**
 * Substituto do servidor para a homologação. Guarda tudo no navegador de quem testa, não fala com nenhum
 * serviço externo e imita as mesmas regras do banco (prazo de reembolso, vagas, chave PIX em análise).
 * Só entra no pacote quando o site é gerado com TREKKO_AMBIENTE=homologacao.
 */
import type { ChavePix, DadosExpedicao, Expedicao, Reserva, Servicos, Usuario } from './tipos';
import { CHAVE_SESSAO } from '../../scripts/sessao';

const DB = 'trekko-homologacao-dados';
interface Conta extends Usuario { senha: string; chave: ChavePix | null }
interface Inscricao { id: number; exp: number; user: string; nome: string; vagas: number; valor: number; status: Reserva['status']; criada: string; expira: string | null }
interface Dados { contas: Conta[]; exps: Expedicao[]; insc: Inscricao[]; seq: number }

const dia = (n: number, h = 7) => { const d = new Date(); d.setDate(d.getDate() + n); d.setHours(h, 0, 0, 0); return d.toISOString(); };
const GUIA_TESTE = 'guia-de-teste';
function inicial(): Dados {
  const base = { guiaId: GUIA_TESTE, guia: 'Guia de teste', fim: null, encontro: 'Centro de visitantes, às 7h (exemplo)', notas: 'Expedição fictícia, só para testar a reserva.', status: 'active' };
  return {
    seq: 10,
    contas: [
      { id: GUIA_TESTE, nome: 'Guia de teste', email: 'guia@teste.trekko', senha: 'trekko123', tipo: 'guide', bio: '', cadastur: '00000000000', foto: null, favoritos: [], chave: null },
      { id: 'viajante-de-teste', nome: 'Viajante de teste', email: 'viajante@teste.trekko', senha: 'trekko123', tipo: 'trekker', bio: '', cadastur: null, foto: null, favoritos: [5], chave: null },
    ],
    exps: [
      { ...base, id: 1, trilhaId: 4, trilha: 'Pedra do Baú', titulo: 'Pedra do Baú com via ferrata (teste)', inicio: dia(20), capacidade: 8, vagas: 6, preco: '150,00' },
      { ...base, id: 2, trilhaId: 5, trilha: 'Pico da Bandeira', titulo: 'Nascer do sol no Pico da Bandeira (teste)', inicio: dia(4, 1), capacidade: 10, vagas: 1, preco: '220,00' },
      { ...base, id: 3, trilhaId: 14, trilha: 'Morro Dois Irmãos', titulo: 'Saída gratuita no Dois Irmãos (teste)', inicio: dia(12), capacidade: 12, vagas: 12, preco: null },
    ],
    insc: [],
  };
}
let d: Dados;
try { d = JSON.parse(localStorage.getItem(DB) ?? 'null') ?? inicial(); } catch { d = inicial(); }
const gravar = () => localStorage.setItem(DB, JSON.stringify(d));
gravar();
const espera = () => new Promise((r) => setTimeout(r, 250));
const idSessao = (): string | null => { try { return JSON.parse(localStorage.getItem(CHAVE_SESSAO) ?? 'null')?.user?.id ?? null; } catch { return null; } };
const publica = ({ senha: _s, chave: _c, ...u }: Conta): Usuario => u;
const eu = (): Conta => { const c = d.contas.find((x) => x.id === idSessao()); if (!c) throw new Error('Sua sessão terminou. Entre de novo para continuar.'); return c; };
function abrirSessao(c: Conta) {
  localStorage.setItem(CHAVE_SESSAO, JSON.stringify({ user: { id: c.id, user_metadata: { name: c.nome, favorites: c.favoritos } } }));
  return publica(c);
}
const valor = (p: string | null) => (p ? Number(p.replace(/\./g, '').replace(',', '.')) || 0 : 0);
const diasAte = (iso: string) => Math.round((new Date(iso).setHours(0, 0, 0, 0) - new Date().setHours(0, 0, 0, 0)) / 864e5);
const menos = (iso: string, n: number) => { const x = new Date(iso); x.setDate(x.getDate() - n); return x.toISOString().slice(0, 10); };
const exp = (id: number) => { const e = d.exps.find((x) => x.id === id); if (!e) throw new Error('Expedição não encontrada.'); return e; };
function vencer() {
  for (const i of d.insc) if (i.status === 'pending_payment' && i.expira && new Date(i.expira) < new Date()) { i.status = 'expired'; exp(i.exp).vagas += i.vagas; }
}
function ver(i: Inscricao): Reserva {
  const e = d.exps.find((x) => x.id === i.exp)!, ate = diasAte(e.inicio), pago = i.status === 'paid';
  return {
    id: i.id, expeditionId: e.id, quantity: i.vagas, totalAmount: i.valor, createdAt: i.criada, status: i.status,
    expedition: { id: e.id, title: e.titulo, startDate: e.inicio, endDate: e.fim, meetingPoint: ['paid', 'confirmed'].includes(i.status) ? e.encontro : null, status: e.status },
    trail: { id: e.trilhaId, name: e.trilha }, guide: { name: e.guia },
    payment: i.valor ? { status: pago ? 'paid' : 'pending', holdExpiresAt: i.expira, refundValue: i.status === 'refunded' ? i.valor : null, disputeStatus: null } : null,
    canPay: i.status === 'pending_payment', canCancel: ['pending_payment', 'confirmed', 'paid'].includes(i.status) && ate > 0,
    refundIfCancel: pago && ate >= 7 ? i.valor : 0, refundDeadline: menos(e.inicio, 7), canContest: false, contestUntil: null,
  };
}
const minha = (id: number) => { const i = d.insc.find((x) => x.id === id && x.user === eu().id); if (!i) throw new Error('Reserva não encontrada.'); return i; };

export const servicosSimulados: Servicos = {
  simulado: true,
  conta: {
    async atual() { await espera(); const c = d.contas.find((x) => x.id === idSessao()); return c ? publica(c) : null; },
    async entrar(email, senha) {
      await espera(); const c = d.contas.find((x) => x.email === email.trim().toLowerCase() && x.senha === senha);
      if (!c) throw new Error('E-mail ou senha incorretos.');
      return abrirSessao(c);
    },
    async criar(n) {
      await espera();
      if (d.contas.some((x) => x.email === n.email.toLowerCase())) throw new Error('Este e-mail já tem conta. Entre ou peça uma senha nova.');
      const c: Conta = { id: `teste-${d.seq++}`, nome: n.nome, email: n.email.toLowerCase(), senha: n.senha, tipo: n.tipo, bio: '', cadastur: n.cadastur || null, foto: null, favoritos: [], chave: null };
      d.contas.push(c); gravar();
      return { usuario: abrirSessao(c), confirmarEmail: false };
    },
    async sair() { localStorage.removeItem(CHAVE_SESSAO); },
    async pedirNovaSenha() { await espera(); },
    async trocarSenha(s) { eu().senha = s; gravar(); },
    async emRecuperacao() { return !!idSessao(); },
    async salvar(n) { await espera(); const c = eu(); c.nome = n.nome; c.bio = n.bio; if (n.foto !== undefined) c.foto = n.foto; gravar(); return abrirSessao(c); },
    async favorito(id, sim) { const c = eu(); c.favoritos = sim ? [...new Set([...c.favoritos, id])] : c.favoritos.filter((x) => x !== id); gravar(); abrirSessao(c); return c.favoritos; },
  },
  expedicoes: {
    async abertas() { await espera(); return d.exps.filter((e) => e.status === 'active' && diasAte(e.inicio) >= 0); },
    async uma(id) { await espera(); return d.exps.find((e) => e.id === id && e.status !== 'cancelled') ?? null; },
    async doGuia() { await espera(); return d.exps.filter((e) => e.guiaId === eu().id && e.status !== 'cancelled'); },
    async criar(n: DadosExpedicao) { const c = eu(); const e: Expedicao = { ...n, id: d.seq++, guiaId: c.id, guia: c.nome, vagas: n.capacidade, status: 'active' }; d.exps.push(e); gravar(); return e; },
    async alterar(id, n) {
      const e = exp(id), ocupadas = e.capacidade - e.vagas;
      if (n.capacidade < ocupadas) throw new Error(`A capacidade não pode ser menor que as vagas já reservadas (${ocupadas}).`);
      if (n.inicio !== e.inicio && d.insc.some((i) => i.exp === id && i.status === 'paid')) throw new Error('Esta expedição já tem reservas com pagamento: a data não pode mudar.');
      Object.assign(e, n, { vagas: n.capacidade - ocupadas }); gravar(); return e;
    },
    async remover(id) {
      let n = 0; for (const i of d.insc) if (i.exp === id && ['paid', 'pending_payment', 'confirmed'].includes(i.status)) { if (i.status === 'paid') n++; i.status = i.status === 'paid' ? 'refunded' : 'cancelled'; }
      exp(id).status = 'cancelled'; gravar(); return n ? `Expedição removida. ${n} reserva(s) com reembolso integral (simulado).` : 'Expedição removida.';
    },
    async participantes(id) { vencer(); return d.insc.filter((i) => i.exp === id && ['paid', 'pending_payment', 'confirmed'].includes(i.status)).map((i) => ({ nome: i.nome, vagas: i.vagas, status: i.status })); },
    async inscricao(id) { vencer(); const i = d.insc.find((x) => x.exp === id && x.user === eu().id && ['paid', 'pending_payment', 'confirmed'].includes(x.status)); return i ? { vagas: i.vagas, status: i.status } : null; },
    async inscrever(id, vagas) {
      await espera(); const e = exp(id), c = eu(); if (e.vagas < vagas) throw new Error('Vagas insuficientes.');
      e.vagas -= vagas; d.insc.push({ id: d.seq++, exp: id, user: c.id, nome: c.nome, vagas, valor: 0, status: 'confirmed', criada: new Date().toISOString(), expira: null }); gravar();
    },
  },
  pagamentos: {
    async info(id) {
      await espera(); vencer(); const e = exp(id), c = eu(), i = d.insc.find((x) => x.exp === id && x.user === c.id && ['pending_payment', 'paid', 'confirmed'].includes(x.status));
      return { ok: true, enabled: true, unitPrice: valor(e.preco), available: e.vagas, tripDate: e.inicio.slice(0, 10), refundDeadline: menos(e.inicio, 7), refundFullDays: 7, withdrawal: { enabled: true, days: 7, minHours: 48 }, holdMinutes: 30, maxSpots: 10, isGuide: e.guiaId === c.id, needCpf: true, docLast4: null, customerName: c.nome, enrollment: i ? { id: i.id, status: i.status, spots: i.vagas } : null };
    },
    async gerarPix(n) {
      await espera(); vencer(); const e = exp(n.expedicaoId), c = eu();
      let i = d.insc.find((x) => x.exp === e.id && x.user === c.id && x.status === 'pending_payment');
      if (!i) {
        if (e.vagas < n.vagas) throw new Error('Vagas insuficientes.');
        i = { id: d.seq++, exp: e.id, user: c.id, nome: c.nome, vagas: n.vagas, valor: valor(e.preco) * n.vagas, status: 'pending_payment', criada: new Date().toISOString(), expira: new Date(Date.now() + 30 * 6e4).toISOString() };
        e.vagas -= n.vagas; d.insc.push(i); gravar();
      }
      return { enrollmentId: i.id, amount: i.valor, spots: i.vagas, holdExpiresAt: i.expira!, pixPayload: 'CODIGO-DE-TESTE-NAO-E-UM-PIX', pixImage: null };
    },
    // Oito segundos depois de gerado, o "pagamento" cai: dá para ver a tela esperar e confirmar
    async situacao(id) { vencer(); const i = minha(id); if (i.status === 'pending_payment' && Date.now() - new Date(i.criada).getTime() > 8000) i.status = 'paid'; gravar(); return { paid: i.status === 'paid', expired: i.status === 'expired' }; },
    async minhasReservas() { await espera(); vencer(); gravar(); const u = eu().id; return d.insc.filter((i) => i.user === u).map(ver).reverse(); },
    async cotarCancelamento(id) { const r = ver(minha(id)); return { ok: true, canCancel: r.canCancel, refund: r.refundIfCancel, amount: r.totalAmount, kind: r.status === 'pending_payment' ? 'pending' : !r.payment ? 'free' : r.refundIfCancel ? 'refund' : 'no_refund', refundFullDays: 7 }; },
    async cancelar(r) { await espera(); const i = minha(r.id), v = ver(i); exp(i.exp).vagas += i.vagas; i.status = i.status !== 'paid' ? 'cancelled' : v.refundIfCancel ? 'refunded' : 'cancelled_no_refund'; gravar(); return i.status === 'refunded' ? 'Reserva cancelada. Reembolso integral (simulado).' : 'Reserva cancelada.'; },
    async contestar() { return 'Contestação aberta (simulada).'; },
  },
  guia: {
    async chave() { await espera(); return eu().chave; },
    async salvarChave(n) { await espera(); eu().chave = { pixKeyType: n.pixKeyType, pixKey: n.pixKey, pixKeyStatus: 'pending', pixKeyHolderName: n.holderName, documentType: n.documentType, documentNumber: n.documentNumber, complete: true }; gravar(); return 'Dados PIX salvos. O Trekko confere a titularidade antes do primeiro repasse.'; },
    async vendas() { const g = eu().id; return d.insc.filter((i) => exp(i.exp).guiaId === g && i.valor > 0).map((i) => ({ id: i.id, expeditionTitle: exp(i.exp).titulo ?? '', expeditionDate: exp(i.exp).inicio, status: i.status === 'pending_payment' ? 'pending' : i.status, userName: i.nome.split(' ')[0]!, quantity: i.vagas, totalAmount: i.valor, netAmount: i.status === 'paid' ? i.valor * 0.96 - 0.99 : 0 })); },
    async repasses() { return []; },
    async ganhos() { const g = eu().id, v = d.insc.filter((i) => exp(i.exp).guiaId === g && i.status === 'paid'); return { completedPayouts: 0, pendingPayouts: v.reduce((s, i) => s + i.valor * 0.96 - 0.99, 0), totalEarnings: v.reduce((s, i) => s + i.valor, 0) }; },
  },
};
