export interface Resposta { ok: boolean; code?: string; campos?: Record<string, string>; simulado?: boolean }
const URL_ENVIO = 'https://nyvfwvydcwmbafzxfozk.supabase.co/functions/v1/formularios/enviar';

export async function enviarFormulario(tipo: string, campos: Record<string, unknown>, isca: string): Promise<Resposta> {
  if (__HOMOLOGACAO__) return { ok: true, simulado: true };
  try {
    const r = await fetch(URL_ENVIO, {
      method: 'POST',
      // text/plain evita a consulta prévia do navegador; o servidor lê como JSON
      headers: { 'Content-Type': 'text/plain;charset=UTF-8' }, credentials: 'omit', signal: AbortSignal.timeout(20000),
      body: JSON.stringify({ tipo, campos, pagina: location.pathname, _honey: isca }),
    });
    const j = await r.json().catch(() => ({ ok: false, code: 'resposta' }));
    return { ...j, ok: r.ok && j.ok === true };
  } catch (e) {
    return { ok: false, code: (e as Error).name === 'TimeoutError' ? 'tempo' : 'rede' };
  }
}
