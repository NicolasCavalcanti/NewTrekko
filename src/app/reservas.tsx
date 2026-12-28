import { servicos } from './servicos';
import { Reservas } from './telas/reservas';
import { Carregando, Falha, montar, useDados } from './ui';

function Pagina() {
  const r = useDados(() => servicos.conta.atual());
  if (r.carregando) return <Carregando />;
  if (r.erro) return <Falha texto={r.erro} tentar={r.recarregar} />;
  if (!r.v) { location.replace('/perfil/?entrar=1&voltar=/reservas/'); return <Carregando />; }
  return <div class="pilha"><h1>Minhas reservas</h1><Reservas /></div>;
}
montar(<Pagina />);
