import { createClient, type User } from '@supabase/supabase-js';
import type { DadosExpedicao, Expedicao, InfoPagamento, Pix, Servicos, Usuario } from './tipos';

const URL_BANCO = 'https://nyvfwvydcwmbafzxfozk.supabase.co';
// Chave pública (anon): só permite o que as regras de acesso do banco liberam.
const CHAVE_PUBLICA = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im55dmZ3dnlkY3dtYmFmenhmb3prIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzU1MDQ4MDQsImV4cCI6MjA5MTA4MDgwNH0.K5F9BhwMpcSU_NsrAdm7ITOBKt_kTO0wKuEp8qvigO0';
export const banco = createClient(URL_BANCO, CHAVE_PUBLICA);

const CONEXAO = 'Não foi possível falar com o servidor. Confira sua conexão e tente de novo.';
function traduzir(m: string): string {
  if (/Invalid login credentials/i.test(m)) return 'E-mail ou senha incorretos.';
  if (/not confirmed/i.test(m)) return 'Confirme seu e-mail antes de entrar. O link está na sua caixa de entrada ou no spam.';
  if (/already (been )?registered/i.test(m)) return 'Este e-mail já tem conta. Entre ou peça uma senha nova.';
  if (/rate limit|only request this/i.test(m)) return 'Muitos pedidos em pouco tempo. Espere alguns minutos e tente de novo.';
  if (/password should|weak/i.test(m)) return 'Use uma senha com pelo menos 8 caracteres, misturando letras e números.';
  if (/different from the old/i.test(m)) return 'A senha nova precisa ser diferente da atual.';
  if (/session|jwt|token/i.test(m)) return 'Sua sessão terminou. Entre de novo para continuar.';
  if (/fetch|network|timeout/i.test(m)) return CONEXAO;
  // Mensagens escritas em português pelas travas do banco passam como estão
  return /[ãçõáéíóúê]|não|vaga/i.test(m) ? m : 'Não deu certo agora. Tente de novo em instantes.';
}
const falhar = (e: { message?: string } | null | undefined): never => { throw new Error(traduzir(e?.message ?? '')); };

function usuario(u: User): Usuario {
  const m = u.user_metadata ?? {};
  return {
    id: u.id, nome: m.name ?? u.email?.split('@')[0] ?? 'Viajante', email: u.email ?? '', tipo: m.userType === 'guide' ? 'guide' : 'trekker',
    bio: m.bio ?? '', cadastur: m.cadasturNumber ?? null, foto: m.photoUrl ?? null, favoritos: Array.isArray(m.favorites) ? m.favorites.map(Number) : [],
  };
}
async function logado(): Promise<User> {
  const { data } = await banco.auth.getUser();
  if (!data.user) throw new Error('Entre na sua conta para continuar.');
  return data.user;
}
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Linha = any;
const expedicao = (r: Linha): Expedicao => ({
  id: r.id, guiaId: r.guide_id, guia: r.guide_name ?? 'Guia', trilhaId: r.trail_id, trilha: r.trail_name ?? '', titulo: r.title, inicio: r.start_date, fim: r.end_date,
  capacidade: r.capacity, vagas: r.available_spots, preco: r.price, encontro: r.meeting_point, notas: r.notes, status: r.status,
});
const paraBanco = (d: DadosExpedicao) => ({
  trail_id: d.trilhaId, trail_name: d.trilha, title: d.titulo, start_date: d.inicio, end_date: d.fim, capacity: d.capacidade, price: d.preco, meeting_point: d.encontro, notes: d.notas,
});
async function rpc<T>(nome: string, args: Record<string, unknown> = {}): Promise<T> {
  const { data, error } = await banco.rpc(nome, args);
  if (error) falhar(error);
  if (data && typeof data === 'object' && (data.ok === false || data.success === false)) throw new Error(data.error ?? 'Não deu certo agora.');
  return data as T;
}
async function funcao<T>(caminho: string, corpo: unknown): Promise<T> {
  const { data } = await banco.auth.getSession();
  if (!data.session) throw new Error('Sua sessão terminou. Entre de novo para continuar.');
  let r: Response;
  try {
    r = await fetch(`${URL_BANCO}/functions/v1/pagamentos${caminho}`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', apikey: CHAVE_PUBLICA, Authorization: `Bearer ${data.session.access_token}` },
      body: JSON.stringify(corpo), signal: AbortSignal.timeout(30000),
    });
  } catch { throw new Error(CONEXAO); }
  const j = await r.json().catch(() => null);
  if (!j?.ok) throw new Error(j?.error ?? 'O pagamento não respondeu. Nada foi cobrado: tente de novo.');
  return j as T;
}

export const servicosSupabase: Servicos = {
  simulado: false,
  conta: {
    async atual() {
      const { data: s } = await banco.auth.getSession();
      if (!s.session) return null;
      const { data } = await banco.auth.getUser();
      return data.user ? usuario(data.user) : null;
    },
    async entrar(email, senha) {
      const { data, error } = await banco.auth.signInWithPassword({ email, password: senha });
      return error || !data.user ? falhar(error) : usuario(data.user);
    },
    async criar(d) {
      const { data, error } = await banco.auth.signUp({
        email: d.email, password: d.senha,
        options: {
          emailRedirectTo: `${location.origin}/perfil/${d.voltar ? `?voltar=${encodeURIComponent(d.voltar)}` : ''}`,
          data: { numericId: Date.now(), name: d.nome, userType: d.tipo, cadasturNumber: d.cadastur || null, cadasturValidated: 0, bio: null, photoUrl: null },
        },
      });
      if (error || !data.user) return falhar(error);
      // O Supabase responde com a lista vazia quando o e-mail já existe
      if (!data.session && data.user.identities?.length === 0) throw new Error('Este e-mail já tem conta. Entre ou peça uma senha nova.');
      return { usuario: data.session ? usuario(data.user) : null, confirmarEmail: !data.session };
    },
    async sair() { await banco.auth.signOut({ scope: 'local' }); },
    async pedirNovaSenha(email) {
      const { error } = await banco.auth.resetPasswordForEmail(email, { redirectTo: `${location.origin}/redefinir-senha/` });
      if (error) falhar(error);
    },
    async trocarSenha(senha) { const { error } = await banco.auth.updateUser({ password: senha }); if (error) falhar(error); },
    async emRecuperacao() { const { data } = await banco.auth.getSession(); return !!data.session; },
    async salvar(d) {
      const { data, error } = await banco.auth.updateUser({ data: { name: d.nome, bio: d.bio, ...(d.foto !== undefined && { photoUrl: d.foto }) } });
      return error || !data.user ? falhar(error) : usuario(data.user);
    },
    async favorito(id, sim) {
      const u = usuario(await logado());
      const novos = sim ? [...new Set([...u.favoritos, id])] : u.favoritos.filter((x) => x !== id);
      const { error } = await banco.auth.updateUser({ data: { favorites: novos } });
      if (error) falhar(error);
      return novos;
    },
  },
  expedicoes: {
    async abertas() {
      const { data, error } = await banco.from('expeditions').select('*').in('status', ['active', 'published']).gte('start_date', new Date().toISOString()).order('start_date');
      if (error) falhar(error);
      return (data ?? []).map(expedicao);
    },
    async uma(id) {
      const { data, error } = await banco.from('expeditions').select('*').eq('id', id).maybeSingle();
      if (error) falhar(error);
      return data ? expedicao(data) : null;
    },
    async doGuia() {
      const u = await logado();
      const { data, error } = await banco.from('expeditions').select('*').eq('guide_id', u.id).neq('status', 'cancelled').order('start_date');
      if (error) falhar(error);
      return (data ?? []).map(expedicao);
    },
    async criar(d) {
      const u = await logado();
      const { data, error } = await banco.from('expeditions').insert({ ...paraBanco(d), guide_id: u.id, guide_name: usuario(u).nome, available_spots: d.capacidade, status: 'active' }).select().single();
      return error ? falhar(error) : expedicao(data);
    },
    // O banco recalcula as vagas e impede mudar a data de expedição com reserva paga
    async alterar(id, d) {
      const { data, error } = await banco.from('expeditions').update(paraBanco(d)).eq('id', id).select().single();
      return error ? falhar(error) : expedicao(data);
    },
    async remover(id) {
      const r = await funcao<{ message: string }>('/guia/cancelar-expedicao', { expeditionId: id });
      return r.message;
    },
    async participantes(id) {
      const { data, error } = await banco.from('enrollments').select('user_name, spots, status').eq('expedition_id', id).neq('status', 'cancelled').order('created_at');
      if (error) falhar(error);
      return (data ?? []).map((x: Linha) => ({ nome: x.user_name ?? 'Viajante', vagas: x.spots, status: x.status }));
    },
    async inscricao(id) {
      const u = await logado();
      const { data } = await banco.from('enrollments').select('spots, status').eq('expedition_id', id).eq('user_id', u.id).neq('status', 'cancelled').maybeSingle();
      return data ? { vagas: data.spots, status: data.status } : null;
    },
    async inscrever(id, vagas) {
      const u = await logado();
      await rpc('enroll_in_expedition', { p_expedition_id: id, p_user_id: u.id, p_user_name: usuario(u).nome, p_user_email: u.email, p_spots: vagas });
    },
  },
  pagamentos: {
    info: (id) => rpc<InfoPagamento>('pay_checkout_info', { p_expedition_id: id }),
    gerarPix: (d) => funcao<Pix>('/checkout', { expeditionId: d.expedicaoId, spots: d.vagas, name: d.nome, cpf: d.cpf }),
    async situacao(id) {
      const r = await funcao<Linha>('/status', { enrollmentId: id });
      return { ...r, paid: r.chargeStatus === 'paid', expired: r.enrollmentStatus === 'cancelled' };
    },
    minhasReservas: () => rpc('pay_my_reservations'),
    cotarCancelamento: (id) => rpc('pay_cancel_quote', { p_enrollment_id: id }),
    async cancelar(r) {
      if (!r.payment) {
        const u = await logado();
        await rpc('cancel_enrollment', { p_expedition_id: r.expeditionId, p_user_id: u.id });
        return 'Inscrição cancelada.';
      }
      return (await funcao<{ message?: string }>('/cancelar', { enrollmentId: r.id })).message ?? 'Reserva cancelada.';
    },
    async contestar(id, motivo, relato) { return (await rpc<{ message: string }>('pay_contest_open', { p_enrollment_id: id, p_reason: motivo, p_description: relato })).message; },
  },
  guia: {
    chave: () => rpc('pay_guide_verification'),
    async salvarChave(d) {
      return (await rpc<{ message: string }>('pay_guide_save_pix', {
        p_document_type: d.documentType, p_document_number: d.documentNumber, p_pix_key_type: d.pixKeyType, p_pix_key: d.pixKey, p_holder_name: d.holderName,
        p_accept_intermediation: d.intermediacao, p_accept_payout: d.repasse, p_accept_contestation: d.contestacao,
      })).message;
    },
    vendas: () => rpc('pay_guide_reservations'),
    repasses: () => rpc('pay_guide_payouts'),
    ganhos: () => rpc('pay_guide_stats'),
  },
};
