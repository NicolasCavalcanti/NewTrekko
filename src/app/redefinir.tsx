import { useState } from 'preact/hooks';
import { servicos } from './servicos';
import { Aviso, Campo, Carregando, Falha, Formulario, montar, useDados } from './ui';

function Pagina() {
  const r = useDados(() => servicos.conta.emRecuperacao()), [ok, setOk] = useState(false);
  if (r.carregando) return <Carregando />;
  if (r.erro) return <Falha texto={r.erro} tentar={r.recarregar} />;
  return <div class="app__estreito pilha"><h1>Criar senha nova</h1>
    {ok ? <Aviso><p>Senha trocada. <a href="/perfil/">Ir para o meu perfil</a></p></Aviso>
      : !r.v ? <Aviso tipo="info"><p>Este link venceu ou já foi usado. <a href="/perfil/?entrar=1">Peça um novo</a> em Esqueci a senha.</p></Aviso>
      : <Formulario botao="Salvar senha" enviar={async (d) => { if (d.senha !== d.repetir) throw new Error('As duas senhas não são iguais.'); await servicos.conta.trocarSenha(d.senha!); setOk(true); }}>
        <Campo nome="senha" rotulo="Senha nova" type="password" required minLength={8} autocomplete="new-password" ajuda="Pelo menos 8 caracteres." /><Campo nome="repetir" rotulo="Repita a senha" type="password" required minLength={8} autocomplete="new-password" />
      </Formulario>}
  </div>;
}
montar(<Pagina />);
