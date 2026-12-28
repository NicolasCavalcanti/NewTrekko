import { useState } from 'preact/hooks';
import { servicos } from './servicos';
import { adm as servico, type FinanceiroAdm, type Mensagem, type PainelAdm, type PerfilGuia, type ServicosAdm } from './servicos/administracao';
import { Abas, Aviso, Campo, Carregando, Escolha, Falha, Formulario, Janela, dataHora, dia, dinheiro, mensagem, montar, useDados } from './ui';

interface Operacao {
  base: { registros: number; publicadoEm: string; competencia: string | null; ultimaImportacao: string | null };
  conteudo: { tipo: string; titulo: string; url: string; data: string | null; arquivo: string }[];
  paginas: { tipo: string; publicar: boolean; indexar: boolean; anunciar: boolean; motivo: string }[];
}
const op: Operacao = JSON.parse(document.getElementById('operacao')!.textContent!);
const REPO = 'https://github.com/NicolasCavalcanti/newtrekko';
const TIPO: Record<string, string> = { contato: 'Contato', ativar_perfil: 'Ativação de perfil', dados: 'Dados pessoais' };
const adm = servico as ServicosAdm;

function Pagina() {
  const r = useDados(async () => {
    const u = await servicos.conta.atual();
    if (!u) return 'entrar' as const;
    return servico ? await adm.painel() : 'simulado' as const;
  });
  if (r.carregando && !r.v) return <Carregando />;
  if (r.erro) return <div class="pilha"><h1>Administração</h1><Falha texto={r.erro} tentar={r.recarregar} /></div>;
  if (r.v === 'entrar') { location.replace('/perfil/?entrar=1&voltar=/administracao/'); return <Carregando />; }
  return <Painel p={r.v === 'simulado' ? null : r.v!} recarregar={r.recarregar} />;
}
function Painel({ p, recarregar }: { p: PainelAdm | null; recarregar: () => void }) {
  const ve = (x: string) => !!p && (p.papel === 'admin' || p.papel === x);
  const itens = ([['resumo', 'Resumo', !!p], ['mensagens', 'Mensagens', ve('atendimento')], ['perfis', 'Perfis de guia', ve('atendimento')], ['financeiro', 'Financeiro', ve('financeiro')], ['conteudo', 'Conteúdo e dados', true], ['equipe', 'Equipe', p?.papel === 'admin']] as [string, string, boolean][]).filter((x) => x[2]).map(([a, b]) => [a, b] as [string, string]);
  const [aba, setAba] = useState(() => { const h = location.hash.slice(1); return itens.some(([i]) => i === h) ? h : itens[0]![0]; });
  const trocar = (t: string) => { setAba(t); history.replaceState(null, '', `#${t}`); };
  return <div class="pilha"><h1>Administração</h1>
    {!p && <Aviso tipo="info"><p>Este ambiente não tem banco próprio, então mensagens, perfis e pagamentos não aparecem aqui.</p></Aviso>}
    <Abas itens={itens} atual={aba} trocar={trocar} />
    <div role="tabpanel" id="painel" aria-labelledby={`aba-${aba}`}>
      {aba === 'resumo' ? <Resumo p={p!} ir={trocar} /> : aba === 'mensagens' ? <Mensagens mudou={recarregar} /> : aba === 'perfis' ? <Perfis mudou={recarregar} /> : aba === 'financeiro' ? <Financeiro mudou={recarregar} /> : aba === 'conteudo' ? <Conteudo /> : <Equipe />}
    </div></div>;
}
function Resumo({ p, ir }: { p: PainelAdm; ir: (t: string) => void }) {
  const at = p.papel !== 'financeiro', fi = p.papel !== 'atendimento';
  const linhas: [number, string, string, boolean][] = [
    [p.pedidos_de_dados, 'pedidos sobre dados pessoais sem resposta', 'mensagens', at], [p.mensagens_novas - p.pedidos_de_dados, 'outras mensagens novas', 'mensagens', at],
    [p.perfis_em_analise, 'perfis de guia em análise', 'perfis', at], [p.chaves_pendentes, 'chaves PIX para conferir', 'financeiro', fi],
    [p.contestacoes_abertas, 'contestações abertas', 'financeiro', fi], [p.repasses_com_problema, 'repasses parados', 'financeiro', fi], [p.reembolsos_com_erro, 'reembolsos com erro', 'financeiro', fi]];
  const fila = linhas.filter(([n, , , v]) => v && n > 0), rotina = p.rotina_pagamentos ? (Date.now() - new Date(p.rotina_pagamentos).getTime()) / 6e4 : Infinity;
  return <div class="pilha">
    {fila.length ? <ul class="pilha" style="list-style:none;padding:0">{fila.map(([n, t, a]) => <li class="item item__topo"><p><strong>{n}</strong> {t}</p><button type="button" class="botao botao--vazado" onClick={() => ir(a)}>Abrir</button></li>)}</ul> : <p class="item">Nada esperando por você.</p>}
    {at && p.pedido_mais_antigo && <p>O pedido sobre dados mais antigo é de {dia(p.pedido_mais_antigo)}. O site promete resposta em até 10 dias úteis.</p>}
    {p.avisos_parados > 0 && <Falha texto={`${p.avisos_parados} avisos por e-mail não saíram. As mensagens estão guardadas aqui; confira a chave do Resend.`} />}
    {fi && rotina > 30 && <Falha texto={p.rotina_pagamentos ? `A rotina de pagamentos não roda desde ${dataHora(p.rotina_pagamentos)}. O normal é a cada 10 minutos.` : 'A rotina de pagamentos ainda não rodou neste banco.'} />}
  </div>;
}
function Acao({ rotulo, fazer, perigo }: { rotulo: string; fazer: () => Promise<unknown>; perigo?: boolean }) {
  const [e, setE] = useState<string | null>(null), [ocupado, setO] = useState(false);
  return <><button type="button" class={`botao ${perigo ? 'botao--perigo' : 'botao--vazado'}`} disabled={ocupado} onClick={async () => { setO(true); setE(null); try { await fazer(); } catch (x) { setE(mensagem(x)); } setO(false); }}>{rotulo}</button>{e && <Falha texto={e} />}</>;
}
function Mensagens({ mudou }: { mudou: () => void }) {
  const [status, setS] = useState('nova'), [tipo, setT] = useState('');
  const r = useDados(() => adm.mensagens(status || null, tipo || null), [status, tipo]);
  const feito = () => { r.recarregar(); mudou(); };
  return <div class="pilha"><div class="dupla"><Escolha nome="status" rotulo="Situação" value={status} onChange={(e) => setS(e.currentTarget.value)} opcoes={[['nova', 'Novas'], ['respondida', 'Respondidas'], ['arquivada', 'Arquivadas'], ['spam', 'Spam'], ['', 'Todas']]} />
    <Escolha nome="tipo" rotulo="Formulário" value={tipo} onChange={(e) => setT(e.currentTarget.value)} opcoes={[['', 'Todos'], ...Object.entries(TIPO)] as [string, string][]} /></div>
    {r.carregando && !r.v ? <Carregando /> : r.erro ? <Falha texto={r.erro} tentar={r.recarregar} /> : !r.v!.length ? <p class="item">Nenhuma mensagem com este filtro.</p> : r.v!.map((m: Mensagem) => <article class="item" key={m.id}>
      <div class="item__topo"><h3>{m.assunto}</h3><span class="estado">{TIPO[m.tipo]}, {dataHora(m.criada_em)}</span></div>
      <dl class="registro">{Object.entries(m.campos).map(([k, v]) => <div><dt>{k.replace(/_/g, ' ')}</dt><dd style="white-space:pre-wrap">{Array.isArray(v) ? v.join(', ') : v}</dd></div>)}</dl>
      <div class="acoes"><a class="botao" href={`mailto:${encodeURIComponent(m.email)}?subject=${encodeURIComponent(`Re: ${m.assunto}`)}`}>Responder por e-mail</a>
        {m.tipo === 'ativar_perfil' && m.status === 'nova' && <Acao rotulo="Abrir perfil para análise" fazer={async () => { await adm.abrirPerfil(m.id); await adm.marcarMensagem(m.id, 'respondida'); feito(); }} />}
        {m.status !== 'respondida' && <Acao rotulo="Marcar como respondida" fazer={async () => { await adm.marcarMensagem(m.id, 'respondida'); feito(); }} />}
        {m.status === 'nova' && <Acao rotulo="Spam" fazer={async () => { await adm.marcarMensagem(m.id, 'spam'); feito(); }} />}{m.status !== 'arquivada' && <Acao rotulo="Arquivar" fazer={async () => { await adm.marcarMensagem(m.id, 'arquivada'); feito(); }} />}</div>
      {m.tipo === 'dados' && <p class="pequeno suave">Pedido de remoção: confirme a identidade, registre na Central LGPD e rode a importação do Cadastur. Só marcar aqui não tira a pessoa do site.</p>}
    </article>)}</div>;
}
function Perfis({ mudou }: { mudou: () => void }) {
  const r = useDados(() => adm.perfis()), [ed, setEd] = useState<PerfilGuia | null>(null), [ex, setEx] = useState<PerfilGuia | null>(null);
  const feito = () => { setEd(null); setEx(null); r.recarregar(); mudou(); };
  if (r.carregando && !r.v) return <Carregando />;
  if (r.erro) return <Falha texto={r.erro} tentar={r.recarregar} />;
  return <div class="pilha">{!r.v!.length && <p class="item">Nenhum perfil aberto. Eles nascem dos pedidos de ativação, na aba Mensagens.</p>}
    {r.v!.map((p) => <article class="item" key={p.id}><div class="item__topo"><h3>{p.nome}</h3><span class={`estado estado--${p.visivel ? 'ok' : 'espera'}`}>{p.visivel ? 'No site' : 'Oculto'}</span></div>
      <p>CADASTUR {p.numero}, {p.cidade}/{p.uf}. Titularidade {p.titularidade.replace('em_analise', 'em análise')}, conteúdo {p.moderacao}{p.mostrar_contato ? ', contato visível' : ', contato oculto'}.</p>
      <div class="acoes"><button type="button" class="botao botao--vazado" onClick={() => setEd(p)}>Analisar</button><a class="botao botao--texto" href={`/guia/?n=${p.numero}`}>Ver registro</a><button type="button" class="botao botao--perigo" onClick={() => setEx(p)}>Excluir</button></div></article>)}
    {ed && <Janela titulo={ed.nome} fechar={() => setEd(null)}><p class="pequeno">Titularidade: confira no portal do CADASTUR se o número é desta pessoa e se o contato informado é dela.</p>
      <Formulario botao="Salvar análise" enviar={async (d) => { await adm.salvarPerfil(ed.id, { nome: d.nome, cidade: d.cidade, regiao: d.regiao, bio: d.bio, trilhas: d.trilhas, titularidade: d.titularidade as PerfilGuia['titularidade'], moderacao: d.moderacao as PerfilGuia['moderacao'], visivel: d.visivel === 'on', mostrar_contato: d.contato === 'on', nota: d.nota }); feito(); }}>
        <Campo nome="nome" rotulo="Nome público" required maxLength={160} defaultValue={ed.nome} /><div class="dupla"><Campo nome="cidade" rotulo="Cidade" defaultValue={ed.cidade ?? ''} /><Campo nome="regiao" rotulo="Região" defaultValue={ed.regiao ?? ''} /></div>
        <Campo nome="bio" rotulo="Experiência" linhas={5} defaultValue={ed.bio ?? ''} /><Campo nome="trilhas" rotulo="Trilhas" linhas={3} defaultValue={ed.trilhas ?? ''} />
        <div class="dupla"><Escolha nome="titularidade" rotulo="Titularidade" defaultValue={ed.titularidade} opcoes={[['em_analise', 'Em análise'], ['confirmada', 'Confirmada'], ['recusada', 'Recusada']]} /><Escolha nome="moderacao" rotulo="Conteúdo" defaultValue={ed.moderacao} opcoes={[['pendente', 'Pendente'], ['aprovada', 'Aprovado'], ['recusada', 'Recusado']]} /></div>
        <label class="opcao"><input type="checkbox" name="visivel" defaultChecked={ed.visivel} /> Mostrar no site</label><label class="opcao"><input type="checkbox" name="contato" defaultChecked={ed.mostrar_contato} /> Mostrar WhatsApp, Instagram e site (o guia autorizou)</label>
        <Campo nome="nota" rotulo="Nota interna" linhas={2} defaultValue={ed.nota ?? ''} />
      </Formulario></Janela>}
    {ex && <Janela titulo="Excluir perfil" fechar={() => setEx(null)}><p>O texto e os contatos de {ex.nome} são apagados. O registro importado do CADASTUR continua até a pessoa entrar na lista de remoção.</p><Formulario botao="Excluir" enviar={async () => { await adm.excluirPerfil(ex.id); feito(); }}>{null}</Formulario></Janela>}</div>;
}
function Tabela({ nome, cab, children }: { nome: string; cab: string[]; children: preact.ComponentChildren }) {
  return <div class="tabela" tabIndex={0} role="region" aria-label={nome}><table><thead><tr>{cab.map((c) => <th>{c}</th>)}</tr></thead><tbody>{children}</tbody></table></div>;
}
function Financeiro({ mudou }: { mudou: () => void }) {
  const r = useDados(() => adm.financeiro()), [chave, setChave] = useState<[FinanceiroAdm['chaves'][0], boolean] | null>(null), [cont, setCont] = useState<FinanceiroAdm['contestacoes'][0] | null>(null), [recado, setRecado] = useState('');
  const feito = (t: string) => { setChave(null); setCont(null); setRecado(t); r.recarregar(); mudou(); };
  if (r.carregando && !r.v) return <Carregando />;
  if (r.erro) return <Falha texto={r.erro} tentar={r.recarregar} />;
  const f = r.v!, pend = f.chaves.filter((c) => c.status === 'pending'), abertas = f.contestacoes.filter((c) => c.status === 'open');
  return <div class="pilha">{recado && <Aviso><p>{recado}</p></Aviso>}
    <section class="item"><h2 style="font-size:var(--t-3)">Chaves PIX para conferir</h2>{pend.length ? pend.map((c) => <div class="pilha"><p><strong>{c.titular}</strong> ({c.email}). {c.tipo_doc?.toUpperCase()} {c.documento}. Chave {c.tipo_chave}: {c.chave}.{c.repasses_retidos > 0 && ` ${c.repasses_retidos} repasse(s) esperando.`}</p><div class="acoes"><button type="button" class="botao" onClick={() => setChave([c, true])}>Aprovar</button><button type="button" class="botao botao--perigo" onClick={() => setChave([c, false])}>Recusar</button></div></div>) : <p>Nenhuma chave esperando.</p>}</section>
    <section class="item"><h2 style="font-size:var(--t-3)">Contestações abertas</h2>{abertas.length ? abertas.map((c) => <div class="pilha"><p><strong>{c.expedicao}</strong>, guia {c.guia}. {c.viajante} pagou {dinheiro(Number(c.valor))} e diz: {c.motivo === 'guide_no_show' ? 'o guia não apareceu' : 'a expedição não foi concluída'}.</p><blockquote>{c.relato}</blockquote><p><button type="button" class="botao" onClick={() => setCont(c)}>Decidir</button></p></div>) : <p>Nenhuma contestação aberta.</p>}</section>
    <section class="item"><h2 style="font-size:var(--t-3)">Repasses</h2>{f.repasses.length ? <Tabela nome="Repasses" cab={['Expedição', 'Guia', 'Situação', 'Previsto', 'Líquido']}>{f.repasses.map((p) => <tr><td>{p.expedicao}</td><td>{p.guia}</td><td>{p.status}{p.detalhe && <><br /><span class="pequeno suave">{p.detalhe}</span></>}</td><td>{dia(p.previsto_para)}</td><td class="num">{dinheiro(Number(p.liquido))}</td></tr>)}</Tabela> : <p>Nenhum repasse.</p>}</section>
    <section class="item"><h2 style="font-size:var(--t-3)">Cobranças</h2>{f.cobrancas.length ? <Tabela nome="Cobranças" cab={['Expedição', 'Viajante', 'Situação', 'Reembolso', 'Valor']}>{f.cobrancas.map((c) => <tr><td>{c.expedicao}<br /><span class="pequeno suave">{dataHora(c.criada_em)}</span></td><td>{c.viajante}</td><td>{c.status}</td><td>{c.reembolso ?? ''}{c.erro_reembolso && <><br /><span class="pequeno">{c.erro_reembolso}</span></>}</td><td class="num">{dinheiro(Number(c.valor))}</td></tr>)}</Tabela> : <p>Nenhuma cobrança.</p>}</section>
    {chave && <Janela titulo={chave[1] ? 'Aprovar chave PIX' : 'Recusar chave PIX'} fechar={() => setChave(null)}><p>{chave[1] ? `Confirme que a chave está no nome e no documento de ${chave[0].titular}. Repasses retidos saem na próxima rotina.` : 'O guia lê o motivo no painel dele e pode cadastrar outra chave.'}</p>
      <Formulario botao={chave[1] ? 'Aprovar' : 'Recusar'} enviar={async (d) => feito(await adm.decidirChave(chave[0].user_id, chave[1], d.nota ?? ''))}><Campo nome="nota" rotulo={chave[1] ? 'Como você conferiu' : 'Motivo'} required={!chave[1]} minLength={5} maxLength={300} /></Formulario></Janela>}
    {cont && <Janela titulo="Decidir contestação" fechar={() => setCont(null)}><Formulario botao="Confirmar decisão" enviar={async (d) => feito(await adm.resolverContestacao(cont.id, d.decisao!, d.nota!))}><Escolha nome="decisao" rotulo="Decisão" opcoes={[['reembolsar', `Reembolsar ${dinheiro(Number(cont.valor))} ao viajante`], ['liberar', 'Liberar o valor para o guia']]} /><Campo nome="nota" rotulo="O que motivou a decisão" linhas={3} required minLength={5} maxLength={1000} /></Formulario></Janela>}</div>;
}
function Conteudo() {
  const [tipo, setTipo] = useState('');
  const itens = op.conteudo.filter((c) => !tipo || c.tipo === tipo).sort((a, b) => (a.data ?? '').localeCompare(b.data ?? ''));
  return <div class="pilha">
    <section class="item"><h2 style="font-size:var(--t-3)">Base do CADASTUR</h2><p>{op.base.registros.toLocaleString('pt-BR')} registros, publicados em {dia(op.base.publicadoEm)}. Competência: {op.base.competencia ?? 'não registrada na importação antiga'}. Última importação pelo novo processo: {op.base.ultimaImportacao ? dia(op.base.ultimaImportacao) : 'ainda não houve'}.</p><p><a href={`${REPO}/actions/workflows/cadastur.yml`}>Ver as execuções e rodar agora</a></p></section>
    <section class="item"><h2 style="font-size:var(--t-3)">Publicar, indexar e anunciar</h2><Tabela nome="Política por tipo de página" cab={['Tipo', 'Publicada', 'Nos buscadores', 'Com anúncio', 'Motivo']}>{op.paginas.map((p) => <tr><td>{p.tipo}</td><td>{p.publicar ? 'Sim' : 'Não'}</td><td>{p.indexar ? 'Sim' : 'Não'}</td><td>{p.anunciar ? 'Sim' : 'Não'}</td><td class="pequeno">{p.motivo}</td></tr>)}</Tabela><p><a href={`${REPO}/edit/main/dados/politica-paginas.json`}>Mudar as regras</a></p></section>
    <section class="item"><h2 style="font-size:var(--t-3)">Conteúdo, do mais antigo ao mais novo</h2><Escolha nome="t" rotulo="Tipo" value={tipo} onChange={(e) => setTipo(e.currentTarget.value)} opcoes={[['', 'Todos'], ...[...new Set(op.conteudo.map((c) => c.tipo))].map((t) => [t, t] as [string, string])]} />
      <Tabela nome="Conteúdo" cab={['Página', 'Tipo', 'Revisão', '']}>{itens.map((c) => <tr><td><a href={c.url}>{c.titulo}</a></td><td>{c.tipo}</td><td>{c.data ? (c.data.length === 7 ? c.data.split('-').reverse().join('/') : dia(c.data)) : 'sem data'}</td><td><a href={`${REPO}/edit/main/${c.arquivo}`} aria-label={`Editar ${c.titulo}`}>Editar</a></td></tr>)}</Tabela>
      <p class="pequeno suave">Editar abre o arquivo no GitHub. A mudança só vai ao ar depois dos testes e da publicação. Produtos recomendados ficam em <a href={`${REPO}/edit/main/dados/produtos.json`}>dados/produtos.json</a>.</p></section></div>;
}
const ACOES: Record<string, string> = { equipe: 'mudou a equipe', mensagem: 'atualizou a mensagem', perfil: 'analisou o perfil', perfil_aberto: 'abriu o perfil', perfil_excluido: 'excluiu o perfil', chave_pix: 'decidiu a chave PIX', contestacao: 'decidiu a contestação' };
function Equipe() {
  const r = useDados(() => adm.equipe()), [recado, setRecado] = useState('');
  if (r.carregando && !r.v) return <Carregando />;
  if (r.erro) return <Falha texto={r.erro} tentar={r.recarregar} />;
  return <div class="pilha">{recado && <Aviso><p>{recado}</p></Aviso>}<section class="item"><h2 style="font-size:var(--t-3)">Quem tem acesso</h2><ul>{r.v!.pessoas.map((p) => <li>{p.email}: {p.papel}</li>)}</ul>
    <Formulario botao="Salvar acesso" enviar={async (d) => { setRecado(await adm.definirPapel(d.email!, d.papel!)); r.recarregar(); }}><Campo nome="email" rotulo="E-mail da conta" type="email" required /><Escolha nome="papel" rotulo="Papel" opcoes={[['atendimento', 'Atendimento: mensagens e perfis'], ['financeiro', 'Financeiro: PIX, repasses e contestações'], ['admin', 'Administrador: tudo'], ['', 'Retirar o acesso']]} /></Formulario></section>
    <section class="item"><h2 style="font-size:var(--t-3)">Últimas ações</h2>{r.v!.registro.length ? <ul>{r.v!.registro.map((x) => <li>{dataHora(x.em)}: {x.email ?? 'SQL Editor'} {ACOES[x.acao] ?? x.acao} {x.alvo}</li>)}</ul> : <p>Nenhuma ação registrada.</p>}</section></div>;
}
montar(<Pagina />);
