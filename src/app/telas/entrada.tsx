import { useState } from 'preact/hooks';
import { servicos, type Usuario } from '../servicos';
import { Aviso, Campo, Escolha, Formulario } from '../ui';

type Modo = 'entrar' | 'cadastrar' | 'senha';
export function Entrada({ inicial, voltar, pronto, motivo }: { inicial: Modo; voltar: string | null; pronto: (u: Usuario) => void; motivo?: string }) {
  const [modo, setModo] = useState<Modo>(inicial), [tipo, setTipo] = useState('trekker'), [recado, setRecado] = useState('');
  const ir = (m: Modo) => { setModo(m); setRecado(''); };
  const trocar = (m: Modo, t: string) => <button type="button" class="botao botao--texto" onClick={() => ir(m)}>{t}</button>;
  return <div class="app__estreito pilha">
    <h1>{modo === 'entrar' ? 'Entrar' : modo === 'cadastrar' ? 'Criar conta' : 'Criar senha nova'}</h1>
    {motivo && modo !== 'senha' && <Aviso tipo="info"><p>{motivo}</p></Aviso>}
    {servicos.simulado && modo === 'entrar' && <Aviso tipo="info"><p>Contas de teste: <strong>viajante@teste.trekko</strong> e <strong>guia@teste.trekko</strong>, senha <strong>trekko123</strong>.</p></Aviso>}
    {recado ? <Aviso><p>{recado}</p><p>{trocar('entrar', 'Voltar para entrar')}</p></Aviso>
      : modo === 'entrar' ? <Formulario key="e" botao="Entrar" extra={trocar('senha', 'Esqueci a senha')} enviar={async (d) => pronto(await servicos.conta.entrar(d.email!, d.senha!))}>
        <Campo nome="email" rotulo="E-mail" type="email" required autocomplete="email" /><Campo nome="senha" rotulo="Senha" type="password" required autocomplete="current-password" />
      </Formulario>
      : modo === 'cadastrar' ? <Formulario key="c" botao="Criar conta" enviar={async (d) => {
        const r = await servicos.conta.criar({ nome: d.nome!, email: d.email!, senha: d.senha!, tipo: tipo as 'trekker' | 'guide', cadastur: d.cadastur?.replace(/\D/g, ''), voltar: voltar ?? undefined });
        if (r.usuario) pronto(r.usuario); else setRecado(`Enviamos um link de confirmação para ${d.email}. Abra o e-mail para ativar a conta; se não chegar em alguns minutos, veja o spam.`);
      }}>
        <Campo nome="nome" rotulo="Nome completo" required maxLength={120} autocomplete="name" /><Campo nome="email" rotulo="E-mail" type="email" required autocomplete="email" />
        <Campo nome="senha" rotulo="Senha" type="password" required minLength={8} autocomplete="new-password" ajuda="Pelo menos 8 caracteres." />
        <Escolha nome="tipo" rotulo="Como você vai usar o Trekko" value={tipo} onChange={(e) => setTipo(e.currentTarget.value)} opcoes={[['trekker', 'Para fazer trilhas'], ['guide', 'Sou guia e quero publicar expedições']]} />
        {tipo === 'guide' && <Campo nome="cadastur" rotulo="Número do CADASTUR" inputMode="numeric" maxLength={20} ajuda="Informar o número não verifica o perfil: a equipe confere depois." />}
        <p class="pequeno suave">Ao criar a conta, você aceita os <a href="/termos-de-uso/">termos de uso</a> e a <a href="/privacidade/">política de privacidade</a>.</p>
      </Formulario>
      : <Formulario key="s" botao="Enviar link" enviar={async (d) => { await servicos.conta.pedirNovaSenha(d.email!); setRecado(`Se houver uma conta com ${d.email}, o link para criar a senha nova chega em alguns minutos.${servicos.simulado ? ' (Ambiente de teste: nenhum e-mail é enviado.)' : ''}`); }}>
        <Campo nome="email" rotulo="E-mail da conta" type="email" required autocomplete="email" />
      </Formulario>}
    {!recado && <p>{modo === 'cadastrar' ? <>Já tem conta? {trocar('entrar', 'Entrar')}</> : <>Ainda não tem conta? {trocar('cadastrar', 'Criar conta')}</>}</p>}
  </div>;
}
