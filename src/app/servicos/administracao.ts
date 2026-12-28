import type { ChavePix } from './tipos';

export type Papel = 'admin' | 'atendimento' | 'financeiro';
export interface PainelAdm {
  papel: Papel; mensagens_novas: number; pedidos_de_dados: number; pedido_mais_antigo: string | null; avisos_parados: number; perfis_em_analise: number;
  chaves_pendentes: number; contestacoes_abertas: number; repasses_com_problema: number; reembolsos_com_erro: number; rotina_pagamentos: string | null;
}
export interface Mensagem { id: number; tipo: 'contato' | 'ativar_perfil' | 'dados'; nome: string; email: string; assunto: string; campos: Record<string, string | string[]>; pagina: string | null; status: string; aviso: string; criada_em: string }
export interface PerfilGuia {
  id: number; numero: string; nome: string; uf: string | null; cidade: string | null; regiao: string | null; bio: string | null; trilhas: string | null; whatsapp: string | null;
  titularidade: 'em_analise' | 'confirmada' | 'recusada'; moderacao: 'pendente' | 'aprovada' | 'recusada'; visivel: boolean; mostrar_contato: boolean; nota: string | null;
}
export interface FinanceiroAdm {
  chaves: { user_id: string; email: string; titular: string; tipo_doc: string; documento: string; tipo_chave: string; chave: string; status: ChavePix['pixKeyStatus']; nota: string | null; repasses_retidos: number }[];
  contestacoes: { id: number; status: string; motivo: string; relato: string; aberta_em: string; expedicao: string; guia: string; viajante: string; valor: number; nota: string | null }[];
  repasses: { id: number; status: string; detalhe: string | null; previsto_para: string; expedicao: string; guia: string; liquido: number }[];
  cobrancas: { id: number; status: string; valor: number; reembolso: string | null; erro_reembolso: string | null; criada_em: string; expedicao: string; viajante: string }[];
}
export interface EquipeAdm { pessoas: { email: string; papel: Papel; desde: string }[]; registro: { em: string; email: string | null; acao: string; alvo: string | null }[] }

export interface ServicosAdm {
  painel(): Promise<PainelAdm>;
  mensagens(status: string | null, tipo: string | null): Promise<Mensagem[]>;
  marcarMensagem(id: number, status: string): Promise<unknown>;
  perfis(): Promise<PerfilGuia[]>;
  abrirPerfil(mensagem: number): Promise<unknown>;
  salvarPerfil(id: number, d: Partial<PerfilGuia>): Promise<unknown>;
  excluirPerfil(id: number): Promise<unknown>;
  financeiro(): Promise<FinanceiroAdm>;
  decidirChave(user: string, aprovar: boolean, nota: string): Promise<string>;
  resolverContestacao(id: number, decisao: string, nota: string): Promise<string>;
  equipe(): Promise<EquipeAdm>;
  definirPapel(email: string, papel: string): Promise<string>;
}
async function real(): Promise<ServicosAdm> {
  const { rpc } = await import('./supabase');
  return {
    painel: () => rpc('adm_painel'),
    mensagens: (p_status, p_tipo) => rpc('adm_mensagens', { p_status, p_tipo }),
    marcarMensagem: (p_id, p_status) => rpc('adm_mensagem_marcar', { p_id, p_status }),
    perfis: () => rpc('adm_perfis'),
    abrirPerfil: (p_mensagem) => rpc('adm_perfil_do_pedido', { p_mensagem }),
    salvarPerfil: (p_id, p_dados) => rpc('adm_perfil_salvar', { p_id, p_dados }),
    excluirPerfil: (p_id) => rpc('adm_perfil_excluir', { p_id }),
    financeiro: () => rpc('adm_financeiro'),
    decidirChave: (p_user, p_aprovar, p_nota) => rpc('adm_chave_decidir', { p_user, p_aprovar, p_nota }),
    resolverContestacao: (p_id, p_decisao, p_nota) => rpc('adm_contestacao_resolver', { p_id, p_decisao, p_nota }),
    equipe: () => rpc('adm_equipe'),
    definirPapel: (p_email, p_papel) => rpc('adm_equipe_definir', { p_email, p_papel }),
  };
}
/** A homologação simulada não finge um painel: as ações de equipe só existem com banco de verdade. */
export const adm: ServicosAdm | null = __SIMULADO__ ? null : await real();
