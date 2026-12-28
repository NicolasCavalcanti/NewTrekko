# Inventário de funções

Situação em 28/12/2026. **No ar**: visto no site publicado. **Código**: existe, mas o fluxo real não foi exercido em produção nesta entrega. **Declarada**: só aparece em texto. Nenhum login, reserva, pagamento ou envio de formulário foi feito em produção.

"Prova" é do site novo, em ambiente isolado.

## Público

| Função | Quem e para quê | Entra e sai | Regra e fonte | Sem resultado ou com falha | Antes | Destino | Prova |
|---|---|---|---|---|---|---|---|
| Início e navegação | visitante, começar | busca e atalhos, leva a trilhas, guias, blog | contadores saem dos dados publicados | links funcionam sem JavaScript | no ar | melhorar | `publico.mjs` |
| Catálogo e filtros | visitante, escolher trilha | estado, nível, mês, texto; lista de 31 | estado fica no endereço; canônico sem parâmetros | explica e oferece limpar filtros | no ar | melhorar | `publico.mjs` |
| Ficha de trilha | visitante, decidir e planejar | 31 fichas | `conteudo/trilhas`, com fonte e revisão | campo sem prova sai da placa | no ar | melhorar | build |
| Mapa, Wikiloc e GPX | visitante, chegar | links externos quando existem | origem indicada; não é traçado oficial | sem link, sem botão | no ar | preservar | build |
| Planejamento por mês | visitante, escolher época | mês, lista | época é orientação, não garantia de clima | explica | no ar | melhorar | `publico.mjs` |
| Destinos e temas | visitante, comparar região | 11 páginas | texto próprio e trilhas do catálogo | não se aplica | no ar | melhorar; 1 repetida consolidada | build |
| Busca de guias | visitante, achar profissional | estado, cidade, nome, número, categoria | JSON por estado; validade à vista | orienta outra busca e o portal oficial | no ar | melhorar | `publico.mjs` |
| Registro de guia | visitante, conferir | `/guia/?n=` | separa dado oficial, titular confirmado e conteúdo do guia | sem contato, explica como pedir | no ar | melhorar | `banco-local.mjs` |
| Blog | visitante, aprender | 64 artigos, 4 categorias | decisão por artigo | não se aplica | no ar | melhorar | build |
| Equipamentos | visitante, comparar | 16 páginas; produtos em arquivo | só o administrador inclui; link de afiliado marcado | categoria sem produto mostra só o guia de escolha | no ar | melhorar; ponte `/go/` aposentada | build |
| Contato, ativação, dados | qualquer pessoa | formulário, mensagem gravada | função `formularios`, limite por IP e e-mail | guarda o texto e oferece e-mail | no ar | melhorar | `formularios.test.ts`, `publico.mjs` |
| Consentimento | qualquer pessoa | aceitar, recusar, escolher, mudar | sem escolha: nada de Analytics e anúncio pausado | recusa vale para o site todo | no ar | melhorar | `publico.mjs` |
| Notas e avaliações de guia | viajante | nenhuma no ar | não há dado gravado em produção | | código na `master` | descontinuar por ora: mostrar nota sem avaliação real enganaria. Volta com reserva concluída como condição | build barra nota inventada |

## Conta, guia e pagamento

| Função | Regra e permissão | Falha tratada | Antes | Destino | Prova |
|---|---|---|---|---|---|
| Cadastro, login, recuperar senha | Supabase Auth; volta à página de origem | senha errada, sessão vencida, sem conexão | no ar | melhorar | `jornadas.mjs`, `banco-local.mjs` |
| Favoritos | ficam em `user_metadata.favorites`, mesmo formato | clique sem login salva depois de entrar | no ar | preservar | `jornadas.mjs` |
| Expedições: ver | lista e página por `?id=` | vagas esgotadas, data passada | no ar, sem página que listasse | melhorar: `/expedicao/` lista as abertas | `jornadas.mjs` |
| Expedições: criar e cancelar | só o guia dono | cancelar com pagamento devolve tudo | código | preservar | `jornadas.mjs`, banco |
| Reserva e PIX | 4% de taxa, reembolso integral até 7 dias antes, vaga segura por 30 min | recarregar não duplica; webhook repetido não duplica | no ar | preservar, sem mudar regra | banco 112, função 38 |
| Contestação | até o fim do 2º dia útil depois | motivo obrigatório na decisão | código | preservar | banco |
| Chave PIX e repasses do guia | chave aprovada pela equipe; repasse 2 dias úteis depois | chave recusada mostra motivo | código | preservar | banco, `jornadas.mjs` |

## Operação

| Função | Permissão | Antes | Destino | Prova |
|---|---|---|---|---|
| Painel administrativo | papel no banco | código na `master`, com botões sem ação | refeito: mensagens, perfis, financeiro, equipe | `administracao/testar.py`, `banco-local.mjs` |
| Editar conteúdo | acesso ao GitHub | edição do HTML publicado | arquivo, pull request, testes, publicação | fluxo Conferir |
| Atualizar Cadastur | acesso ao GitHub | script manual que apagava a tabela antes de carregar | carga com validação, troca atômica e volta | `cadastur/testar.py` |
| Exclusão persistente | Central LGPD | script | estendida a carga, desfazer, publicação e volta | `cadastur/testar.py` |
| Publicar e voltar | acesso ao GitHub | push direto na `gh-pages` | fluxo com confirmação | ensaio de 28/12 |

## Integrações

| Serviço | Uso | Situação |
|---|---|---|
| Supabase | contas, dados, funções | no ar |
| Asaas | PIX, repasse, reembolso | no ar |
| Resend | aviso de formulário por e-mail | **falta a chave**; as mensagens ficam gravadas |
| Google Analytics 4 | medição com consentimento | no ar |
| Google AdSense | anúncios | código presente; conta não aprovada |
| Amazon Associados | links de afiliado | no ar, marcados |
| Cloudflare | DNS, proxy, 2 redirecionamentos | no ar |
| GitHub Pages e Actions | hospedagem e fluxos | no ar |
| Netlify | homologação privada | projeto criado |
| Wikiloc, OpenStreetMap, Google Maps | links externos | sem dependência no carregamento |
| Gmail | convite a guias, fora do site | operação separada, sem ligação com o banco do site |
