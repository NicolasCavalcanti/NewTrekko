import { useState } from 'preact/hooks';
import { servicos, type Cotacao, type Reserva } from '../servicos';
import { Aviso, Campo, Carregando, Escolha, Falha, Formulario, Janela, dataHora, dia, dinheiro, mensagem, useDados } from '../ui';

const ESTADO: Record<Reserva['status'], [string, string]> = {
  pending_payment: ['Aguardando pagamento', 'espera'], confirmed: ['Confirmada', 'ok'], paid: ['Paga e confirmada', 'ok'], completed: ['Realizada', ''],
  in_dispute: ['Em contestação', 'espera'], refund_pending: ['Reembolso em andamento', 'espera'], refunded: ['Reembolsada', ''],
  cancelled_no_refund: ['Cancelada sem reembolso', 'fim'], expired: ['PIX vencido', 'fim'], cancelled: ['Cancelada', 'fim'],
};
export function Reservas() {
  const r = useDados(() => servicos.pagamentos.minhasReservas());
  const [cancelar, setCancelar] = useState<{ r: Reserva; c: Cotacao } | null>(null), [contestar, setContestar] = useState<Reserva | null>(null);
  const [recado, setRecado] = useState(''), [erro, setErro] = useState('');
  if (r.carregando && !r.v) return <Carregando texto="Buscando suas reservas…" />;
  if (r.erro) return <Falha texto={r.erro} tentar={r.recarregar} />;
  const feito = (t: string) => { setCancelar(null); setContestar(null); setRecado(t); r.recarregar(); };
  return <div class="pilha">
    {recado && <Aviso><p>{recado}</p></Aviso>}{erro && <Falha texto={erro} />}
    {!r.v!.length && <div class="item"><p>Você ainda não tem reservas.</p><p>As expedições abertas aparecem na ficha de cada trilha e na <a href="/expedicao/">lista de expedições</a>.</p></div>}
    {r.v!.map((x) => <article class="item" key={x.id}>
      <div class="item__topo"><h3><a href={`/expedicao/?id=${x.expeditionId}`}>{x.expedition.title ?? x.trail.name}</a></h3><span class={`estado estado--${ESTADO[x.status][1]}`}>{ESTADO[x.status][0]}</span></div>
      <p>{dataHora(x.expedition.startDate)}, com {x.guide.name}. {x.quantity} {x.quantity === 1 ? 'vaga' : 'vagas'}{x.totalAmount > 0 && `, ${dinheiro(x.totalAmount)}`}.</p>
      {x.expedition.meetingPoint && <p><strong>Encontro:</strong> {x.expedition.meetingPoint}</p>}
      {x.canPay && x.payment?.holdExpiresAt && <p>O PIX vale até {dataHora(x.payment.holdExpiresAt)}. Depois disso, a vaga é liberada.</p>}
      {x.status === 'paid' && x.canCancel && <p class="pequeno suave">{x.refundIfCancel > 0 ? `Cancelando até ${dia(x.refundDeadline)}, você recebe ${dinheiro(x.refundIfCancel)} de volta.` : 'O prazo de reembolso integral já passou.'}</p>}
      <div class="acoes">
        {x.canPay && <a class="botao" href={`/expedicao/?id=${x.expeditionId}&pagar=1`}>Pagar agora</a>}
        {x.canCancel && <button type="button" class="botao botao--perigo" onClick={async () => { setErro(''); setRecado(''); try { setCancelar({ r: x, c: await servicos.pagamentos.cotarCancelamento(x.id) }); } catch (e) { setErro(mensagem(e)); } }}>Cancelar reserva</button>}
        {x.canContest && <button type="button" class="botao botao--vazado" onClick={() => setContestar(x)}>Tive um problema</button>}
      </div>
    </article>)}
    {cancelar && <Janela titulo="Cancelar reserva" fechar={() => setCancelar(null)}>
      <p>{cancelar.c.kind === 'refund' ? `Você recebe ${dinheiro(cancelar.c.refund)} de volta, por PIX, na conta de onde pagou.` : cancelar.c.kind === 'no_refund' ? `Faltam menos de ${cancelar.c.refundFullDays} dias para a expedição: ao cancelar agora, você não recebe o valor de volta.` : cancelar.c.kind === 'pending' ? 'O PIX ainda não foi pago. Ao cancelar, o código deixa de valer e a vaga é liberada.' : 'A sua vaga será liberada para outra pessoa.'}</p>
      <Formulario botao="Confirmar cancelamento" enviar={async () => feito(await servicos.pagamentos.cancelar(cancelar.r))}>{null}</Formulario>
    </Janela>}
    {contestar && <Janela titulo="Contestar a reserva" fechar={() => setContestar(null)}>
      <p>O repasse ao guia fica suspenso enquanto a equipe analisa. A contestação pode ser aberta até {contestar.contestUntil && dataHora(contestar.contestUntil)}.</p>
      <Formulario botao="Enviar contestação" enviar={async (d) => feito(await servicos.pagamentos.contestar(contestar.id, d.motivo!, d.relato!))}>
        <Escolha nome="motivo" rotulo="O que aconteceu" opcoes={[['guide_no_show', 'O guia não apareceu'], ['expedition_not_completed', 'A expedição não foi concluída']]} />
        <Campo nome="relato" rotulo="Conte com detalhes" linhas={4} required minLength={10} maxLength={2000} />
      </Formulario>
    </Janela>}
  </div>;
}
