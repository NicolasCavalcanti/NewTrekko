import { useState } from 'preact/hooks';
import { iniciarConta } from '../scripts/conta-topo';
import trilhas from './trilhas-lista';
import { servicos, type Usuario } from './servicos';
import { Entrada } from './telas/entrada';
import { ExpedicoesGuia, Financeiro } from './telas/guia';
import { Reservas } from './telas/reservas';
import { Abas, Aviso, Campo, Carregando, Falha, Formulario, destinoSeguro, mensagem, montar, useDados } from './ui';

const p = new URLSearchParams(location.search);
const voltar = destinoSeguro(p.get('voltar')), favoritar = Number(p.get('favoritar')) || 0;

/** Conclui o que levou a pessoa ao login: salva o favorito pedido e volta para onde ela estava. */
async function concluir(u: Usuario): Promise<Usuario | null> {
  if (favoritar) u = { ...u, favoritos: await servicos.conta.favorito(favoritar, true) };
  if (voltar) { location.replace(voltar); return null; }
  history.replaceState(null, '', '/perfil/');
  iniciarConta();
  return u;
}
function Perfil() {
  const inicio = useDados<Usuario | null | 'indo'>(async () => {
    if (p.get('sair')) { await servicos.conta.sair(); location.replace('/'); return 'indo'; }
    const u = await servicos.conta.atual();
    if (!u) return null;
    return (favoritar || (voltar && p.get('entrar'))) ? (await concluir(u)) ?? 'indo' : u;
  });
  const [novo, setNovo] = useState<Usuario | null>(null), [erro, setErro] = useState('');
  if (inicio.carregando || inicio.v === 'indo') return <Carregando />;
  if (inicio.erro) return <Falha texto={inicio.erro} tentar={inicio.recarregar} />;
  const u = novo ?? (inicio.v as Usuario | null);
  if (!u) return <><Entrada inicial={p.get('cadastrar') ? 'cadastrar' : 'entrar'} voltar={voltar} motivo={favoritar ? 'Entre para salvar a trilha nos favoritos. Você volta para a mesma página.' : voltar ? 'Entre para continuar. Você volta para a mesma página.' : undefined}
    pronto={async (x) => { try { const c = await concluir(x); if (c) setNovo(c); } catch (e) { setErro(mensagem(e)); setNovo(x); } }} /></>;
  return <Painel u={u} mudar={setNovo} aviso={erro} />;
}
function Painel({ u, mudar, aviso }: { u: Usuario; mudar: (u: Usuario) => void; aviso: string }) {
  const itens: [string, string][] = [['dados', 'Meus dados'], ['favoritos', 'Favoritos'], ['reservas', 'Reservas'], ...(u.tipo === 'guide' ? [['expedicoes', 'Minhas expedições'], ['financeiro', 'Financeiro']] as [string, string][] : [])];
  const [aba, setAba] = useState(() => { const t = p.get('tab'); return itens.some(([i]) => i === t) ? t! : 'dados'; });
  const trocar = (t: string) => { setAba(t); history.replaceState(null, '', t === 'dados' ? '/perfil/' : `/perfil/?tab=${t}`); };
  return <div class="pilha">
    <div class="item__topo"><h1>{u.nome}</h1><button type="button" class="botao botao--vazado" onClick={async () => { await servicos.conta.sair(); location.assign('/'); }}>Sair</button></div>
    {aviso && <Falha texto={aviso} />}
    <Abas itens={itens} atual={aba} trocar={trocar} />
    <div role="tabpanel" id="painel" aria-labelledby={`aba-${aba}`}>
      {aba === 'dados' ? <Dados u={u} mudar={mudar} /> : aba === 'favoritos' ? <Favoritos u={u} mudar={mudar} /> : aba === 'reservas' ? <Reservas /> : aba === 'expedicoes' ? <ExpedicoesGuia /> : <Financeiro usuario={u} />}
    </div>
  </div>;
}
function Dados({ u, mudar }: { u: Usuario; mudar: (u: Usuario) => void }) {
  const [ok, setOk] = useState(false);
  return <div class="app__estreito pilha" style="margin-inline:0">
    {ok && <Aviso><p>Dados salvos.</p></Aviso>}
    <Formulario botao="Salvar" enviar={async (d) => { setOk(false); mudar(await servicos.conta.salvar({ nome: d.nome!, bio: d.bio ?? '' })); setOk(true); }}>
      <Campo nome="nome" rotulo="Nome" required maxLength={120} defaultValue={u.nome} autocomplete="name" />
      <Campo nome="email" rotulo="E-mail" value={u.email} disabled ajuda="Para trocar o e-mail, escreva para contato@trekko.com.br." />
      <Campo nome="bio" rotulo="Sobre você" linhas={4} maxLength={1000} defaultValue={u.bio} />
    </Formulario>
    {u.tipo === 'guide' && <p>CADASTUR informado: <strong>{u.cadastur ?? 'nenhum'}</strong>. Para aparecer na busca com seus dados completos, <a href="/guias/ativar-perfil/">peça a ativação do perfil</a>.</p>}
    <p class="pequeno suave">Quer apagar a conta ou corrigir um dado? Use o <a href="/remocao-ou-atualizacao-de-dados/">formulário de dados pessoais</a>.</p>
  </div>;
}
function Favoritos({ u, mudar }: { u: Usuario; mudar: (u: Usuario) => void }) {
  const [erro, setErro] = useState('');
  const lista = u.favoritos.map((id) => trilhas.find((t) => t.id === id)).filter((t) => !!t);
  if (!lista.length) return <p class="item">Nenhuma trilha salva ainda. Abra uma ficha em <a href="/trilhas">Trilhas</a> e use o botão Salvar nos favoritos.</p>;
  return <div class="pilha">{erro && <Falha texto={erro} />}{lista.map((t) => <div class="item item__topo" key={t.id}><h3><a href={t.url}>{t.nome}</a> <span class="suave pequeno">{t.uf}</span></h3><button type="button" class="botao botao--texto" aria-label={`Tirar ${t.nome} dos favoritos`} onClick={async () => { try { mudar({ ...u, favoritos: await servicos.conta.favorito(t.id, false) }); } catch (e) { setErro(mensagem(e)); } }}>Tirar</button></div>)}</div>;
}
montar(<Perfil />);
