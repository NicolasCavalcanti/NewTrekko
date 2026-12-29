# Publicar e voltar atrás

Quem decide: Produto (Nico). Quem executa: quem tem acesso de escrita ao GitHub.

## Liberações, uma de cada vez

| Liberação | Condição | Estado em 28/12/2026 |
|---|---|---|
| Site novo no ar | publicação conferida | **feito em 28/12/2026**, commit `18ff7fd0` da `gh-pages` |
| Homologação funcional | jornadas testadas e lidas por uma pessoa na prévia | aprovada pelo Produto em 28/12 |
| Prontidão de publicação | lista abaixo completa | aprovada pelo Produto em 28/12, sem a cópia do banco |
| Conteúdo, indexação e anúncio | `politica-paginas.json` aprovado | proposta pronta |
| Nova revisão do AdSense | conta regularizada e site novo no ar e conferido | aberta |

## Antes do primeiro corte

- [x] Prévia aprovada pelo Produto
- [x] Comparação de `forms` e das funções com a produção ([passos](banco-e-funcoes.md))
- [ ] Cópia do banco: o plano gratuito do Supabase não faz sozinho
- [x] Migrações 008 e 009 aplicadas e primeiro administrador criado
- [x] Segredos `LGPD_REGISTRO` e `LGPD_CHAVE` no GitHub, testados na carga do 3T2026
- [ ] Ambiente `producao` em Settings, Environments, com aprovação de uma pessoa
- [x] Pull requests 214 e 215 juntados na `main`
- [x] Ensaio do fluxo **Publicar** sem erro, na ida e na volta
- [x] Commit que está no ar anotado: `be3c1fad2197cd410a625ff7cd691dcddaccf24b`

Escolha uma manhã de terça a quinta, sem expedição no dia.

## Publicar

GitHub, Actions, **Publicar**, Run workflow.

1. Escreva `ENSAIAR`. O fluxo monta, confere, procura pessoas excluídas e mostra o que mudaria. Nada é trocado.
2. Escreva `PUBLICAR`. Faz o mesmo, troca a `gh-pages`, pede a montagem ao GitHub Pages e espera terminar. O commit para voltar aparece no resumo.

O pedido de montagem é necessário: [segundo o GitHub](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site), um push feito por fluxo não aciona o Pages. Se só essa parte falhar, o site anterior continua no ar; rode `PUBLICAR` de novo.

A Cloudflare guarda JS e CSS por 4 horas; os nomes novos têm código próprio, então não é preciso limpar o cache.

## Conferir em seguida

| O quê | Certo |
|---|---|
| `/`, `/trilhas`, uma ficha, um artigo, `/guias/?uf=BA` | abrem, com o texto completo |
| `/nao-existe` | 404 com caminhos de volta |
| `/trilha/4/`, `/trilhas/sao-paulo/` | chegam ao destino |
| `/robots.txt`, `/sitemap.xml`, `/ads.txt` | 142 endereços no sitemap, sem noindex |
| Código da página inicial | sem `noindex` |
| Aviso de cookies | recusar não chama o Analytics |
| Login com conta real e `/reservas/` | histórico aparece |
| Formulário de contato | mensagem chega à Administração |
| `/administracao/` | recusa conta comum |

Depois de 1, 7 e 28 dias: cobertura e erros no Search Console, reservas, mensagens e rotina de pagamentos.

## Voltar atrás

Volte se: página principal fora do ar, login ou reserva quebrados, `noindex` em página pública, contato pessoal exposto, ou erro de pagamento.

Actions, **Publicar**, `PUBLICAR`, e em `voltar_para` o commit anterior. Só o site volta. O banco não é desfeito: reservas, pagamentos e mensagens recebidos depois da troca ficam, porque a 008 só acrescenta e o site antigo funciona com ela.

Se a conferência de excluídos barrar a volta, quer dizer que a versão antiga tem alguém que pediu para sair. Nesse caso corrija para frente.

Se o próprio GitHub Actions estiver fora: pelo terminal, crie na `gh-pages` um commit com a árvore anterior (`git restore --source=COMMIT --staged --worktree .`), sem forçar o push. Antes, rode `lgpd.py conferir`.

## Ensaio de 28/12/2026

Em um repositório local com a `gh-pages` real, mesma sequência de troca do fluxo:

| Passo | Resultado |
|---|---|
| Publicar a versão nova sobre `be3c1fad` | 756 arquivos, 1 s |
| Voltar a `be3c1fad` | 2 s, árvore idêntica à original (`dcf31db0`) |
| Restaurar base de guias com alguém excluído depois | a pessoa não volta (`testes/cadastur/testar.py`) |

Depois, com `ENSAIAR` dentro do GitHub Actions e o registro de exclusão real:

| Passo | Resultado |
|---|---|
| [Versão nova](https://github.com/NicolasCavalcanti/NewTrekko/actions/runs/52366064057) | 200 páginas sem problema, ninguém excluído, 995 arquivos mudariam |
| [Volta a `be3c1fad`](https://github.com/NicolasCavalcanti/NewTrekko/actions/runs/52366076397) | ninguém excluído na versão antiga: a volta está liberada |

Não ensaiado: a restauração do banco de produção.

## Primeira publicação, 28/12/2026

[Execução](https://github.com/NicolasCavalcanti/NewTrekko/actions/runs/52367154090) em 1 minuto e meio. Para voltar ao site antigo: `voltar_para = be3c1fad2197cd410a625ff7cd691dcddaccf24b`.

| Conferido no ar | Resultado |
|---|---|
| 200 páginas: status, título, canônico, robots e H1 | iguais ao que foi montado |
| 555 arquivos | todos abrem |
| Endereço inexistente | 404 |
| Busca de guias, expedição com preço, senha errada, administração sem login | funcionam com o banco de produção |
| Sem escolha e com recusa no aviso de cookies | nenhuma chamada ao Analytics |
| `/robots.txt` | a Cloudflare ainda entregava o antigo, guardado por 4 horas |

O login do administrador funcionou no mesmo dia. Falta mandar uma mensagem de contato e fazer uma reserva com conta comum.

O link de senha nova depende do Supabase: Authentication, URL Configuration, com `https://www.trekko.com.br` em Site URL e `https://www.trekko.com.br/**` em Redirect URLs. Levava para `localhost:3000`, também no site antigo; corrigido e conferido em 28/12.

## Redirecionamentos

Os 50 endereços aposentados estão em `dados/redirecionamentos.json`, sem cadeia. No GitHub Pages são páginas de passagem com canônico, que o Google trata como redirecionamento, mas não são 301. Em Cloudflare Pages ou Netlify o arquivo `_redirects` do build faz o 301. Mantenha por pelo menos um ano.
