export interface Usuario {
  id: string; nome: string; email: string; tipo: 'trekker' | 'guide'; bio: string; cadastur: string | null; foto: string | null; favoritos: number[];
}
export interface Expedicao {
  id: number; guiaId: string; guia: string; trilhaId: number; trilha: string; titulo: string | null; inicio: string; fim: string | null;
  capacidade: number; vagas: number; preco: string | null; encontro: string | null; notas: string | null; status: string;
}
export type DadosExpedicao = Pick<Expedicao, 'trilhaId' | 'trilha' | 'titulo' | 'inicio' | 'fim' | 'capacidade' | 'preco' | 'encontro' | 'notas'>;
export interface Reserva {
  id: number; expeditionId: number; quantity: number; totalAmount: number; createdAt: string;
  status: 'pending_payment' | 'confirmed' | 'paid' | 'completed' | 'in_dispute' | 'refund_pending' | 'refunded' | 'cancelled_no_refund' | 'expired' | 'cancelled';
  expedition: { id: number; title: string | null; startDate: string; endDate: string | null; meetingPoint: string | null; status: string };
  trail: { id: number; name: string | null }; guide: { name: string | null };
  payment: { status: string; holdExpiresAt: string | null; refundValue: number | null; disputeStatus: string | null } | null;
  canPay: boolean; canCancel: boolean; refundIfCancel: number; refundDeadline: string; canContest: boolean; contestUntil: string | null;
}
export interface InfoPagamento {
  ok: boolean; enabled: boolean; unitPrice: number | null; available: number; tripDate: string; refundDeadline: string; refundFullDays: number;
  withdrawal: { enabled: boolean; days: number; minHours: number }; holdMinutes: number; maxSpots: number; isGuide: boolean;
  needCpf: boolean; docLast4: string | null; customerName: string | null; enrollment: { id: number; status: string; spots: number } | null; error?: string;
}
export interface Pix { enrollmentId: number; amount: number; spots: number; holdExpiresAt: string; pixPayload: string | null; pixImage: string | null }
export interface SituacaoPix extends Partial<Pix> { paid: boolean; expired: boolean }
export interface Cotacao { ok: boolean; canCancel: boolean; refund: number; amount: number; kind: 'pending' | 'free' | 'refund' | 'no_refund'; refundFullDays: number }
export interface ChavePix {
  pixKeyType?: string; pixKey: string | null; pixKeyStatus: 'pending' | 'active' | 'inactive' | null; pixKeyHolderName?: string | null;
  documentType?: string | null; documentNumber?: string | null; reviewNote?: string | null; complete?: boolean;
}
export interface NovaChave { documentType: string; documentNumber: string; pixKeyType: string; pixKey: string; holderName: string; intermediacao: boolean; repasse: boolean; contestacao: boolean }
export interface VendaGuia { id: number; expeditionTitle: string; expeditionDate: string; status: string; userName: string; quantity: number; totalAmount: number; netAmount: number }
export interface Repasse { id: number; expeditionTitle: string; status: string; statusDetail: string | null; scheduledDate: string; completedAt: string | null; grossAmount: number; asaasFees: number; platformFee: number; netAmount: number }
export interface Ganhos { completedPayouts: number; pendingPayouts: number; totalEarnings: number }
export interface NovaConta { nome: string; email: string; senha: string; tipo: 'trekker' | 'guide'; cadastur?: string; voltar?: string }

/** Tudo o que as telas podem pedir. As telas não conhecem o Supabase; erros chegam como Error com texto para a pessoa. */
export interface Servicos {
  simulado: boolean;
  conta: {
    atual(): Promise<Usuario | null>;
    entrar(email: string, senha: string): Promise<Usuario>;
    criar(d: NovaConta): Promise<{ usuario: Usuario | null; confirmarEmail: boolean }>;
    sair(): Promise<void>;
    pedirNovaSenha(email: string): Promise<void>;
    trocarSenha(senha: string): Promise<void>;
    /** Verdadeiro quando o link do e-mail abriu uma sessão de recuperação válida. */
    emRecuperacao(): Promise<boolean>;
    salvar(d: { nome: string; bio: string; foto?: string | null }): Promise<Usuario>;
    favorito(trilhaId: number, sim: boolean): Promise<number[]>;
  };
  expedicoes: {
    abertas(): Promise<Expedicao[]>;
    uma(id: number): Promise<Expedicao | null>;
    doGuia(): Promise<Expedicao[]>;
    criar(d: DadosExpedicao): Promise<Expedicao>;
    alterar(id: number, d: DadosExpedicao): Promise<Expedicao>;
    remover(id: number): Promise<string>;
    participantes(id: number): Promise<{ nome: string; vagas: number; status: string }[]>;
    inscricao(id: number): Promise<{ vagas: number; status: string } | null>;
    inscrever(id: number, vagas: number): Promise<void>;
  };
  pagamentos: {
    info(expedicaoId: number): Promise<InfoPagamento>;
    gerarPix(d: { expedicaoId: number; vagas: number; nome: string; cpf?: string }): Promise<Pix>;
    situacao(reservaId: number): Promise<SituacaoPix>;
    minhasReservas(): Promise<Reserva[]>;
    cotarCancelamento(reservaId: number): Promise<Cotacao>;
    cancelar(r: Reserva): Promise<string>;
    contestar(reservaId: number, motivo: string, relato: string): Promise<string>;
  };
  guia: { chave(): Promise<ChavePix | null>; salvarChave(d: NovaChave): Promise<string>; vendas(): Promise<VendaGuia[]>; repasses(): Promise<Repasse[]>; ganhos(): Promise<Ganhos> };
}
