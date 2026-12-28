# Publicar e voltar atrás

Quem decide: Produto (Nico). Quem executa: quem tem acesso de escrita ao GitHub.

## Liberações, uma de cada vez

| Liberação | Condição | Estado em 28/12/2026 |
|---|---|---|
| Homologação funcional | jornadas testadas e lidas por uma pessoa na prévia | testes prontos; falta a leitura |
| Prontidão de publicação | lista abaixo completa | aberta |
| Conteúdo, indexação e anúncio | `politica-paginas.json` aprovado | proposta pronta |
| Nova revisão do AdSense | conta regularizada e site novo no ar e conferido | aberta |

## Antes do primeiro corte

- [ ] Prévia lida no celular e no computador
- [ ] Cópia do banco e comparação de `forms` e da função ([passos](banco-e-funcoes.md))
- [x] Migrações 008 e 009 aplicadas e primeiro administrador criado
- [ ] Segredos `LGPD_REGISTRO` e `LGPD_CHAVE` no GitHub
- [ ] Ambiente `producao` em Settings, Environments, com aprovação de uma pessoa
- [ ] Pull request 214 aprovado e juntado na `main` com "Squash and merge"
- [ ] Commit que está no ar anotado: `be3c1fad2197cd410a625ff7cd691dcddaccf24b`

Escolha uma manhã de terça a quinta, sem expedição no dia.

## Publicar

GitHub, Actions, **Publicar**, Run workflow, escreva `PUBLICAR`. O fluxo monta, confere, procura pessoas excluídas e troca a `gh-pages`. O endereço para voltar aparece no resumo.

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

Não ensaiado: o fluxo dentro do GitHub Actions, que só funciona depois que estiver na `main`, e a restauração do banco de produção.

## Redirecionamentos

Os 50 endereços aposentados estão em `dados/redirecionamentos.json`, sem cadeia. No GitHub Pages são páginas de passagem com canônico, que o Google trata como redirecionamento, mas não são 301. Em Cloudflare Pages ou Netlify o arquivo `_redirects` do build faz o 301. Mantenha por pelo menos um ano.
