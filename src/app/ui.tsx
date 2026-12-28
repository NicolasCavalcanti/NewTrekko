import { render, type ComponentChildren, type InputHTMLAttributes, type JSX, type SelectHTMLAttributes, type TextareaHTMLAttributes } from 'preact';
import { useEffect, useRef, useState } from 'preact/hooks';

export const dinheiro = (n: number) => n.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
export const valorDoPreco = (p: string | null) => (p ? Number(p.replace(/[^\d.,]/g, '').replace(/\.(?=\d{3})/g, '').replace(',', '.')) || 0 : 0);
export const dataHora = (iso: string) => new Date(iso).toLocaleString('pt-BR', { timeZone: 'America/Sao_Paulo', day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit' });
/** Aceita data pura ("2027-01-10") sem escorregar um dia por causa do fuso. */
export const dia = (iso: string) => new Date(iso.length === 10 ? `${iso}T12:00:00-03:00` : iso).toLocaleDateString('pt-BR', { timeZone: 'America/Sao_Paulo', day: 'numeric', month: 'long', year: 'numeric' });
export const mensagem = (e: unknown) => (e instanceof Error ? e.message : 'Não deu certo agora. Tente de novo em instantes.');
/** Só caminhos do próprio site: "voltar" nunca leva para fora. */
export const destinoSeguro = (v: string | null) => (v && /^\/(?![/\\])/.test(v) ? v : null);

export function montar(no: JSX.Element) { const alvo = document.getElementById('app')!; alvo.replaceChildren(); render(no, alvo); }

/** Carrega dados e devolve estado com "tentar de novo". */
export function useDados<T>(buscar: () => Promise<T>, deps: unknown[] = []) {
  const [e, setE] = useState<{ v?: T; erro?: string; carregando: boolean }>({ carregando: true });
  const [n, setN] = useState(0);
  useEffect(() => {
    let vivo = true;
    setE((x) => ({ ...x, carregando: true, erro: undefined }));
    buscar().then((v) => vivo && setE({ v, carregando: false }), (x) => vivo && setE({ erro: mensagem(x), carregando: false }));
    return () => { vivo = false; };
  }, [...deps, n]);
  return { ...e, recarregar: () => setN((x) => x + 1) };
}
export function Carregando({ texto = 'Carregando…' }: { texto?: string }) { return <p class="carregando" role="status">{texto}</p>; }
export function Falha({ texto, tentar }: { texto: string; tentar?: () => void }) {
  return <div class="aviso aviso--erro" role="alert"><p>{texto}</p>{tentar && <p><button type="button" class="botao botao--vazado" onClick={tentar}>Tentar de novo</button></p>}</div>;
}
export function Aviso({ tipo = 'ok', children }: { tipo?: 'ok' | 'info' | 'erro'; children: ComponentChildren }) { return <div class={`aviso aviso--${tipo}`} role="status">{children}</div>; }

type CampoP = InputHTMLAttributes<HTMLInputElement> & { rotulo: string; ajuda?: string; nome: string; linhas?: number };
export function Campo({ rotulo, ajuda, nome, linhas, ...p }: CampoP) {
  const id = `c-${nome}`, comum = { id, name: nome, 'aria-describedby': ajuda ? `${id}-a` : undefined };
  return <div class="campo"><label for={id}>{rotulo}{!p.required && <span class="campo__opcional"> (opcional)</span>}</label>
    {linhas ? <textarea rows={linhas} {...comum} {...(p as unknown as TextareaHTMLAttributes<HTMLTextAreaElement>)} /> : <input {...comum} {...p} />}
    {ajuda && <p class="campo__ajuda" id={`${id}-a`}>{ajuda}</p>}</div>;
}
export function Escolha({ rotulo, nome, opcoes, ...p }: { rotulo: string; nome: string; opcoes: [string, string][] } & SelectHTMLAttributes<HTMLSelectElement>) {
  return <div class="campo"><label for={`c-${nome}`}>{rotulo}</label><select id={`c-${nome}`} name={nome} {...p}>{opcoes.map(([v, r]) => <option value={v}>{r}</option>)}</select></div>;
}
/** Formulário com botão que trava durante o envio e erro anunciado. */
export function Formulario({ enviar, botao, children, extra }: { enviar: (d: Record<string, string>) => Promise<void>; botao: string; children: ComponentChildren; extra?: ComponentChildren }) {
  const [ocupado, setOcupado] = useState(false), [erro, setErro] = useState('');
  return <form class="formulario" onSubmit={async (e) => {
    e.preventDefault(); if (ocupado) return;
    setOcupado(true); setErro('');
    const d = Object.fromEntries([...new FormData(e.currentTarget as HTMLFormElement)].map(([k, v]) => [k, String(v).trim()]));
    try { await enviar(d); } catch (x) { setErro(mensagem(x)); } finally { setOcupado(false); }
  }}>{children}{erro && <Falha texto={erro} />}<div class="acoes"><button class="botao" type="submit" disabled={ocupado}>{ocupado ? 'Aguarde…' : botao}</button>{extra}</div></form>;
}
export function Janela({ titulo, fechar, children }: { titulo: string; fechar: () => void; children: ComponentChildren }) {
  const r = useRef<HTMLDialogElement>(null);
  useEffect(() => { r.current?.showModal(); }, []);
  return <dialog ref={r} class="janela" aria-labelledby="janela-t" onClose={fechar}><div class="pilha"><div class="item__topo"><h2 id="janela-t" style="font-size:var(--t-4)">{titulo}</h2><button type="button" class="botao botao--texto" onClick={() => r.current?.close()}>Fechar</button></div>{children}</div></dialog>;
}
export function Abas({ itens, atual, trocar }: { itens: [string, string][]; atual: string; trocar: (id: string) => void }) {
  return <div class="abas" role="tablist">{itens.map(([id, r], i) => <button type="button" role="tab" id={`aba-${id}`} aria-selected={id === atual} aria-controls="painel" tabIndex={id === atual ? 0 : -1} onClick={() => trocar(id)}
    onKeyDown={(e) => { const p = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0; if (!p) return; const n = itens[(i + p + itens.length) % itens.length]![0]; trocar(n); document.getElementById(`aba-${n}`)?.focus(); }}>{r}</button>)}</div>;
}
