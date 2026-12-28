import { useState } from 'preact/hooks';
import trilhas from '../trilhas-lista';
import { servicos, type Expedicao, type Usuario } from '../servicos';
import { Aviso, Campo, Carregando, Escolha, Falha, Formulario, Janela, dataHora, dia, dinheiro, useDados, valorDoPreco } from '../ui';

const paraCampo = (iso: string | null) => (iso ? new Date(new Date(iso).getTime() - 3 * 36e5).toISOString().slice(0, 16) : '');
const doCampo = (v: string) => new Date(`${v}:00-03:00`).toISOString();

function FormExpedicao({ e, fim }: { e: Expedicao | null; fim: (t: string) => void }) {
  return <Formulario botao={e ? 'Salvar mudanças' : 'Publicar expedição'} enviar={async (d) => {
    const inicio = doCampo(d.inicio!), final = d.fim ? doCampo(d.fim) : null, preco = valorDoPreco(d.preco || null);
    if (new Date(inicio) < new Date()) throw new Error('A data de saída já passou. Escolha uma data futura.');
    if (final && final < inicio) throw new Error('A volta não pode ser antes da saída.');
    if (d.preco && !preco) throw new Error('Confira o valor: use só números, como 150,00. Para saída gratuita, deixe em branco.');
    const dados = { trilhaId: Number(d.trilha), trilha: trilhas.find((t) => t.id === Number(d.trilha))!.nome, titulo: d.titulo || null, inicio, fim: final, capacidade: Number(d.capacidade), preco: preco ? preco.toFixed(2).replace('.', ',') : null, encontro: d.encontro || null, notas: d.notas || null };
    if (e) await servicos.expedicoes.alterar(e.id, dados); else await servicos.expedicoes.criar(dados);
    fim(e ? 'Expedição atualizada.' : 'Expedição publicada. Ela já aparece na ficha da trilha.');
  }}>
    <Escolha nome="trilha" rotulo="Trilha" defaultValue={e?.trilhaId} required opcoes={trilhas.map((t) => [String(t.id), `${t.nome} (${t.uf})`])} />
    <Campo nome="titulo" rotulo="Título" maxLength={120} defaultValue={e?.titulo ?? ''} />
    <div class="dupla"><Campo nome="inicio" rotulo="Saída" type="datetime-local" required defaultValue={paraCampo(e?.inicio ?? null)} ajuda="Horário de Brasília." /><Campo nome="fim" rotulo="Volta" type="datetime-local" defaultValue={paraCampo(e?.fim ?? null)} /></div>
    <div class="dupla"><Campo nome="capacidade" rotulo="Vagas" type="number" min={1} max={60} required defaultValue={e?.capacidade ?? 8} /><Campo nome="preco" rotulo="Valor por pessoa (R$)" inputMode="decimal" defaultValue={e?.preco ?? ''} ajuda="Em branco: saída gratuita." /></div>
    <Campo nome="encontro" rotulo="Ponto de encontro" maxLength={300} defaultValue={e?.encontro ?? ''} ajuda="Aparece para quem reservou. Não coloque telefone nem endereço particular." />
    <Campo nome="notas" rotulo="O que está incluído e o que levar" linhas={4} maxLength={2000} defaultValue={e?.notas ?? ''} />
  </Formulario>;
}

export function ExpedicoesGuia() {
  const r = useDados(() => servicos.expedicoes.doGuia());
  const [aberta, setAberta] = useState<Expedicao | 'nova' | null>(null), [remover, setRemover] = useState<Expedicao | null>(null), [quem, setQuem] = useState<Expedicao | null>(null), [recado, setRecado] = useState('');
  const feito = (t: string) => { setAberta(null); setRemover(null); setRecado(t); r.recarregar(); };
  if (r.carregando && !r.v) return <Carregando />;
  if (r.erro) return <Falha texto={r.erro} tentar={r.recarregar} />;
  return <div class="pilha">
    {recado && <Aviso><p>{recado}</p></Aviso>}
    <p><button type="button" class="botao" onClick={() => setAberta('nova')}>Nova expedição</button></p>
    {!r.v!.length && <p class="item">Você ainda não publicou expedições. Para receber por reservas pagas, cadastre antes a sua chave PIX na aba Financeiro.</p>}
    {r.v!.map((e) => <article class="item" key={e.id}>
      <div class="item__topo"><h3><a href={`/expedicao/?id=${e.id}`}>{e.titulo ?? e.trilha}</a></h3><span class="estado">{e.capacidade - e.vagas} de {e.capacidade} vagas ocupadas</span></div>
      <p>{dataHora(e.inicio)}. {valorDoPreco(e.preco) ? `${dinheiro(valorDoPreco(e.preco))} por pessoa` : 'Gratuita'}.</p>
      <div class="acoes"><button type="button" class="botao botao--vazado" onClick={() => setAberta(e)}>Editar</button><button type="button" class="botao botao--vazado" onClick={() => setQuem(e)}>Participantes</button><button type="button" class="botao botao--perigo" onClick={() => setRemover(e)}>Remover</button></div>
    </article>)}
    {aberta && <Janela titulo={aberta === 'nova' ? 'Nova expedição' : 'Editar expedição'} fechar={() => setAberta(null)}><FormExpedicao e={aberta === 'nova' ? null : aberta} fim={feito} /></Janela>}
    {remover && <Janela titulo="Remover expedição" fechar={() => setRemover(null)}><p>A expedição sai do site e todas as reservas são canceladas. Quem já pagou recebe reembolso integral. Isso não pode ser desfeito.</p><Formulario botao="Remover e avisar" enviar={async () => feito(await servicos.expedicoes.remover(remover.id))}>{null}</Formulario></Janela>}
    {quem && <Janela titulo="Participantes" fechar={() => setQuem(null)}><Participantes id={quem.id} /></Janela>}
  </div>;
}
function Participantes({ id }: { id: number }) {
  const r = useDados(() => servicos.expedicoes.participantes(id));
  if (r.carregando) return <Carregando />;
  if (r.erro) return <Falha texto={r.erro} tentar={r.recarregar} />;
  return r.v!.length ? <ul>{r.v!.map((p) => <li>{p.nome}, {p.vagas} {p.vagas === 1 ? 'vaga' : 'vagas'}{p.status === 'pending_payment' && ' (aguardando pagamento)'}</li>)}</ul> : <p>Ninguém reservou ainda.</p>;
}

const VENDA: Record<string, string> = { pending: 'Aguardando PIX', free: 'Gratuita', paid: 'Paga', completed: 'Realizada', released: 'Liberada para repasse', paid_out: 'Repassada', refunded: 'Reembolsada', contested: 'Em contestação', retained: 'Cancelada sem reembolso', cancelled: 'Cancelada', expired: 'PIX vencido' };
const REPASSE: Record<string, string> = { scheduled: 'Agendado', processing: 'Em processamento', completed: 'Concluído', failed: 'Não concluído' };
export function Financeiro({ usuario }: { usuario: Usuario }) {
  const r = useDados(() => Promise.all([servicos.guia.chave(), servicos.guia.ganhos(), servicos.guia.vendas(), servicos.guia.repasses()]));
  const [editar, setEditar] = useState(false), [recado, setRecado] = useState(''), [doc, setDoc] = useState('cpf'), [tipo, setTipo] = useState('cpf');
  if (r.carregando && !r.v) return <Carregando />;
  if (r.erro) return <Falha texto={r.erro} tentar={r.recarregar} />;
  const [chave, ganhos, vendas, repasses] = r.v!;
  const temChave = !!chave?.pixKey && chave.complete;
  return <div class="pilha">
    {recado && <Aviso><p>{recado}</p></Aviso>}
    <div class="numeros"><div><strong>{dinheiro(ganhos.totalEarnings)}</strong>vendidos</div><div><strong>{dinheiro(ganhos.pendingPayouts)}</strong>a receber</div><div><strong>{dinheiro(ganhos.completedPayouts)}</strong>já recebidos</div></div>
    <section class="item"><div class="item__topo"><h3>Chave PIX para receber</h3>{temChave && <span class={`estado estado--${chave.pixKeyStatus === 'active' ? 'ok' : chave.pixKeyStatus === 'inactive' ? 'fim' : 'espera'}`}>{chave.pixKeyStatus === 'active' ? 'Aprovada' : chave.pixKeyStatus === 'inactive' ? 'Recusada' : 'Em análise'}</span>}</div>
      {temChave && !editar ? <><p>{chave.pixKey}, em nome de {chave.pixKeyHolderName}.</p>{chave.reviewNote && chave.pixKeyStatus === 'inactive' && <p><strong>Motivo:</strong> {chave.reviewNote}</p>}<p><button type="button" class="botao botao--vazado" onClick={() => setEditar(true)}>Trocar chave</button></p></>
        : <><p>O repasse sai 2 dias úteis depois do fim da expedição, menos 4% de taxa do Trekko e a tarifa do PIX. {temChave && 'Trocar a chave faz o cadastro voltar para análise.'}</p>
          <Formulario botao="Salvar dados PIX" extra={temChave && <button type="button" class="botao botao--texto" onClick={() => setEditar(false)}>Desistir</button>} enviar={async (d) => {
            setRecado(await servicos.guia.salvarChave({ documentType: d.documento_tipo!, documentNumber: d.documento!, pixKeyType: d.chave_tipo!, pixKey: d.chave!, holderName: d.titular!, intermediacao: d.t1 === 'on', repasse: d.t2 === 'on', contestacao: d.t3 === 'on' })); setEditar(false); r.recarregar();
          }}>
            <div class="dupla"><Escolha nome="documento_tipo" rotulo="Documento" value={doc} onChange={(e) => setDoc(e.currentTarget.value)} opcoes={[['cpf', 'CPF'], ['cnpj', 'CNPJ']]} /><Campo nome="documento" rotulo={`Número do ${doc.toUpperCase()}`} required inputMode="numeric" maxLength={20} /></div>
            <Campo nome="titular" rotulo="Nome do titular no banco" required minLength={3} maxLength={120} defaultValue={usuario.nome} />
            <div class="dupla"><Escolha nome="chave_tipo" rotulo="Tipo de chave" value={tipo} onChange={(e) => setTipo(e.currentTarget.value)} opcoes={[['cpf', 'CPF'], ['cnpj', 'CNPJ'], ['email', 'E-mail'], ['phone', 'Celular'], ['random', 'Aleatória']]} /><Campo nome="chave" rotulo="Chave PIX" required maxLength={120} /></div>
            <div class="pilha" style="gap:.25rem"><label class="opcao"><input type="checkbox" name="t1" required /> O Trekko recebe o pagamento e repassa a minha parte.</label><label class="opcao"><input type="checkbox" name="t2" required /> O repasse vai só para conta no meu CPF ou CNPJ.</label><label class="opcao"><input type="checkbox" name="t3" required /> Reserva contestada fica retida até a análise.</label></div>
          </Formulario></>}
    </section>
    <section class="item"><h3>Vendas</h3>{vendas.length ? <div class="tabela" tabIndex={0} role="region" aria-label="Vendas"><table><thead><tr><th>Expedição</th><th>Viajante</th><th>Situação</th><th class="num">Valor</th><th class="num">Você recebe</th></tr></thead><tbody>{vendas.map((v) => <tr><td>{v.expeditionTitle}<br /><span class="pequeno suave">{dia(v.expeditionDate)}</span></td><td>{v.userName}, {v.quantity}</td><td>{VENDA[v.status] ?? v.status}</td><td class="num">{dinheiro(v.totalAmount)}</td><td class="num">{dinheiro(v.netAmount)}</td></tr>)}</tbody></table></div> : <p>As reservas pagas aparecem aqui.</p>}</section>
    <section class="item"><h3>Repasses</h3>{repasses.length ? <div class="tabela" tabIndex={0} role="region" aria-label="Repasses"><table><thead><tr><th>Expedição</th><th>Situação</th><th>Previsto para</th><th class="num">Líquido</th></tr></thead><tbody>{repasses.map((p) => <tr><td>{p.expeditionTitle}</td><td>{REPASSE[p.status] ?? p.status}{p.statusDetail && <><br /><span class="pequeno suave">{p.statusDetail}</span></>}</td><td>{dia(p.scheduledDate)}</td><td class="num">{dinheiro(p.netAmount)}</td></tr>)}</tbody></table></div> : <p>Nenhum repasse por enquanto.</p>}</section>
  </div>;
}
