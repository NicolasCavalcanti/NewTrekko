import { useEffect, useState } from 'preact/hooks';
import trilhas from './trilhas-lista';
import { evento } from '../scripts/medicao';
import { servicos, type Expedicao, type InfoPagamento, type Pix, type Usuario } from './servicos';
import { Aviso, Campo, Carregando, Falha, Formulario, dataHora, dia, dinheiro, mensagem, montar, useDados, valorDoPreco } from './ui';

const q = new URLSearchParams(location.search), id = Number(q.get('id')) || 0;
const preco = (e: Expedicao) => (valorDoPreco(e.preco) ? `${dinheiro(valorDoPreco(e.preco))} por pessoa` : 'Gratuita');

function Lista() {
  const r = useDados(() => servicos.expedicoes.abertas());
  return <div class="pilha"><h1>Expedições abertas</h1><p class="chamada">Saídas publicadas por guias com conta no Trekko. Quem conduz e responde pela atividade é o guia.</p>
    {r.carregando ? <Carregando /> : r.erro ? <Falha texto={r.erro} tentar={r.recarregar} />
      : !r.v!.length ? <div class="item"><p>Nenhuma expedição aberta neste momento.</p><p>Você pode <a href="/guias/">procurar um guia pelo CADASTUR</a> ou escolher uma <a href="/trilhas">trilha</a>.</p></div>
      : [...r.v!].sort((a, b) => a.inicio.localeCompare(b.inicio)).map((e) => <article class="item" key={e.id}><h2 style="font-size:var(--t-3)"><a href={`/expedicao/?id=${e.id}`}>{e.titulo ?? e.trilha}</a></h2><p>{dataHora(e.inicio)}, com {e.guia}. {preco(e)}. {e.vagas > 0 ? `${e.vagas} ${e.vagas === 1 ? 'vaga' : 'vagas'}` : 'Lotada'}.</p></article>)}</div>;
}
function Detalhe() {
  const r = useDados(async () => {
    const [e, u] = await Promise.all([servicos.expedicoes.uma(id), servicos.conta.atual()]);
    if (e) document.title = `${e.titulo ?? e.trilha} | Trekko`;
    return { e, u };
  });
  if (r.carregando && !r.v) return <Carregando />;
  if (r.erro) return <Falha texto={r.erro} tentar={r.recarregar} />;
  const { e, u } = r.v!;
  if (!e) return <div class="pilha"><h1>Expedição não encontrada</h1><p>Ela pode ter sido removida pelo guia. <a href="/expedicao/">Ver as expedições abertas</a></p></div>;
  const t = trilhas.find((x) => x.id === e.trilhaId), passou = new Date(e.inicio) < new Date();
  return <div class="duas"><div class="pilha">
    <div><h1>{e.titulo ?? e.trilha}</h1><p class="chamada">{dataHora(e.inicio)}{e.fim && ` até ${dataHora(e.fim)}`}</p></div>
    <dl class="registro"><div><dt>Trilha</dt><dd>{t ? <a href={t.url}>{t.nome} ({t.uf})</a> : e.trilha}</dd></div><div><dt>Guia</dt><dd>{e.guia}</dd></div><div><dt>Vagas</dt><dd>{e.vagas} de {e.capacidade} livres</dd></div><div><dt>Valor</dt><dd>{preco(e)}</dd></div></dl>
    {e.notas && <section><h2>O que o guia informa</h2>{e.notas.split(/\n+/).map((l) => <p>{l}</p>)}</section>}
    <p class="pequeno suave">O Trekko não confere cada expedição. Antes de reservar, veja o registro da pessoa no <a href="/guias/">CADASTUR</a> e leia o <a href="/aviso-de-responsabilidade/">aviso de responsabilidade</a>.</p>
  </div><aside class="item" aria-label="Reserva">{passou ? <p>Esta expedição já aconteceu.</p> : <Reservar e={e} u={u} mudou={r.recarregar} />}</aside></div>;
}
function Reservar({ e, u, mudou }: { e: Expedicao; u: Usuario | null; mudou: () => void }) {
  const pago = valorDoPreco(e.preco) > 0, volta = encodeURIComponent(`/expedicao/?id=${e.id}`);
  if (!u) return <div class="pilha"><h2 style="font-size:var(--t-3)">Reservar vaga</h2><p>Entre na sua conta para reservar. Você volta para esta página.</p><a class="botao" href={`/perfil/?entrar=1&voltar=${volta}`}>Entrar para reservar</a><a href={`/perfil/?cadastrar=1&voltar=${volta}`}>Criar conta</a></div>;
  if (u.id === e.guiaId) return <p>Esta expedição é sua. <a href="/perfil/?tab=expedicoes">Gerenciar no painel</a></p>;
  return pago ? <Paga e={e} u={u} mudou={mudou} /> : <Gratuita e={e} mudou={mudou} />;
}
const Vagas = ({ max, v, set }: { max: number; v: number; set: (n: number) => void }) => <Campo nome="vagas" rotulo="Quantas vagas" type="number" required min={1} max={max} value={v} onInput={(x) => set(Math.min(max, Math.max(1, Number(x.currentTarget.value) || 1)))} />;
function Gratuita({ e, mudou }: { e: Expedicao; mudou: () => void }) {
  const r = useDados(() => servicos.expedicoes.inscricao(e.id)), [n, setN] = useState(1);
  if (r.carregando && !r.v) return <Carregando />;
  if (r.erro) return <Falha texto={r.erro} tentar={r.recarregar} />;
  if (r.v) return <Aviso><p>Sua inscrição está confirmada: {r.v.vagas} {r.v.vagas === 1 ? 'vaga' : 'vagas'}.</p><p><a href="/reservas/">Ver minhas reservas</a></p></Aviso>;
  if (e.vagas < 1) return <p>Não há mais vagas.</p>;
  return <div class="pilha"><h2 style="font-size:var(--t-3)">Inscrever-se</h2><p>Saída gratuita.</p><Formulario botao="Confirmar inscrição" enviar={async () => { await servicos.expedicoes.inscrever(e.id, n); r.recarregar(); mudou(); }}><Vagas max={Math.min(10, e.vagas)} v={n} set={setN} /></Formulario></div>;
}
function Paga({ e, u, mudou }: { e: Expedicao; u: Usuario; mudou: () => void }) {
  const r = useDados(() => servicos.pagamentos.info(e.id)), [n, setN] = useState(1), [pix, setPix] = useState<Pix | null>(null), [erro, setErro] = useState('');
  const gerar = async (d: { vagas: number; nome: string; cpf?: string }) => { const x = await servicos.pagamentos.gerarPix({ expedicaoId: e.id, ...d }); setPix(x); evento('begin_checkout', { value: x.amount, currency: 'BRL' }); };
  const i: InfoPagamento | undefined = r.v;
  useEffect(() => {
    if (i?.enrollment?.status === 'pending_payment' && !pix) gerar({ vagas: i.enrollment.spots, nome: i.customerName ?? u.nome }).catch((x) => setErro(mensagem(x)));
  }, [i]);
  if (r.carregando && !i) return <Carregando />;
  if (r.erro) return <Falha texto={r.erro} tentar={r.recarregar} />;
  if (!i!.enabled || !i!.unitPrice) return <p>O pagamento pelo site está indisponível para esta expedição. <a href="/contato/">Fale com a equipe</a>.</p>;
  if (i!.enrollment && ['paid', 'confirmed'].includes(i!.enrollment.status)) return <Aviso><p>Reserva paga e confirmada.</p><p><a href="/reservas/">Ver minhas reservas</a></p></Aviso>;
  if (pix) return <Cobranca pix={pix} pagou={() => { evento('purchase', { value: pix.amount, currency: 'BRL', transaction_id: String(pix.enrollmentId) }); r.recarregar(); mudou(); }} refazer={() => { setPix(null); r.recarregar(); mudou(); }} />;
  if (i!.enrollment?.status === 'pending_payment') return erro ? <Falha texto={erro} tentar={() => { setErro(''); r.recarregar(); }} /> : <Carregando texto="Abrindo o seu PIX…" />;
  if (i!.available < 1) return <p>Não há mais vagas.</p>;
  const max = Math.min(i!.maxSpots, i!.available), sem = Date.now() > new Date(`${i!.refundDeadline}T23:59:59-03:00`).getTime();
  return <div class="pilha"><h2 style="font-size:var(--t-3)">Reservar com PIX</h2>
    <Formulario botao={`Gerar PIX de ${dinheiro(n * i!.unitPrice)}`} enviar={(d) => gerar({ vagas: n, nome: d.nome!, cpf: d.cpf?.replace(/\D/g, '') })}>
      <Vagas max={max} v={n} set={setN} />
      <Campo nome="nome" rotulo="Nome de quem paga" required minLength={3} maxLength={120} defaultValue={i!.customerName ?? u.nome} autocomplete="name" />
      {i!.needCpf && <Campo nome="cpf" rotulo="CPF" required inputMode="numeric" maxLength={14} pattern="[0-9.\-]{11,14}" ajuda="Exigido para emitir a cobrança. Vai para a processadora do PIX (Asaas) e não aparece para o guia." />}
      <p class="pequeno">{sem ? 'Faltam poucos dias para a saída: o prazo de reembolso integral já passou.' : `Cancelando até ${dia(i!.refundDeadline)}, você recebe o valor integral de volta.`} O código vale por {i!.holdMinutes} minutos.</p>
    </Formulario></div>;
}
function Cobranca({ pix, pagou, refazer }: { pix: Pix; pagou: () => void; refazer: () => void }) {
  const [resta, setResta] = useState(1), [copiado, setCopiado] = useState(''), [venceu, setVenceu] = useState(false), [falhas, setFalhas] = useState(0);
  useEffect(() => {
    let vivo = true, t = 0, n = 0;
    const relogio = setInterval(() => setResta(Math.max(0, new Date(pix.holdExpiresAt).getTime() - Date.now())), 1000);
    const ver = async () => {
      if (!document.hidden) try { const s = await servicos.pagamentos.situacao(pix.enrollmentId); if (!vivo) return; setFalhas(0); if (s.paid) return pagou(); if (s.expired) return setVenceu(true); } catch { if (vivo) setFalhas((x) => x + 1); }
      if (vivo) t = window.setTimeout(ver, Math.min(4000 + 500 * n++, 15000));
    };
    t = window.setTimeout(ver, 4000);
    return () => { vivo = false; clearTimeout(t); clearInterval(relogio); };
  }, []);
  if (venceu) return <div class="pilha"><Aviso tipo="info"><p>O PIX venceu e a vaga foi liberada.</p></Aviso><button class="botao" type="button" onClick={refazer}>Tentar de novo</button></div>;
  const s = Math.floor(resta / 1000);
  return <div class="pilha"><h2 style="font-size:var(--t-3)">Pague {dinheiro(pix.amount)} com PIX</h2>
    {servicos.simulado && <Aviso tipo="info"><p>Ambiente de teste: não pague. A confirmação simulada chega em alguns segundos.</p></Aviso>}
    {pix.pixImage && <img class="pix__qr" src={pix.pixImage.startsWith('data:') ? pix.pixImage : `data:image/png;base64,${pix.pixImage}`} alt="QR code do PIX" width="220" height="220" />}
    {pix.pixPayload && <><label for="pix-codigo">Código copia e cola</label><textarea id="pix-codigo" class="pix__codigo" readOnly rows={4} value={pix.pixPayload} onFocus={(x) => x.currentTarget.select()} />
      <button type="button" class="botao" onClick={async () => { try { await navigator.clipboard.writeText(pix.pixPayload!); setCopiado('Código copiado.'); } catch { setCopiado('Selecione o código acima e copie.'); } }}>Copiar código</button></>}
    <p role="status">{copiado}</p>
    {resta > 1 && <p>Vale por {Math.floor(s / 60)}:{String(s % 60).padStart(2, '0')}. A página confirma sozinha quando o pagamento cair.</p>}
    {falhas > 2 && <Falha texto="Não estamos conseguindo consultar o pagamento. Se você já pagou, a reserva é confirmada mesmo assim e aparece em Minhas reservas." />}
    <p><a href="/reservas/">Ver minhas reservas</a></p></div>;
}
montar(id ? <Detalhe /> : <Lista />);
