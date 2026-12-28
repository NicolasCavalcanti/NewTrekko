/** Leitura da sessão guardada pelo próprio site neste navegador. Só para decidir o que mostrar: quem autoriza é o servidor. */
export const CHAVE_SESSAO = __SIMULADO__ ? 'trekko-homologacao-sessao' : `sb-${new URL(__BANCO__.url).hostname.split('.')[0]}-auth-token`;
export interface SessaoLida { user: { id: string; user_metadata?: { name?: string; favorites?: number[] } } }
export function lerSessao(): SessaoLida | null {
  try {
    const s = JSON.parse(localStorage.getItem(CHAVE_SESSAO) ?? 'null');
    const v = s?.currentSession ?? s;
    return v?.user ? v : null;
  } catch { return null; }
}
