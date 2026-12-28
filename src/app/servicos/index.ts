import type { Servicos } from './tipos';
export * from './tipos';
/** Na versão de produção o simulador nem entra no pacote: a condição é resolvida na geração. */
export const servicos: Servicos = __HOMOLOGACAO__
  ? (await import('./simulador')).servicosSimulados
  : (await import('./supabase')).servicosSupabase;
