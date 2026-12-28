# Trekko

Fonte única do site www.trekko.com.br: conteúdo, modelos, aplicação, banco, importação do Cadastur, testes e publicação.

```bash
npm ci
npm run dev                 # http://localhost:4321
npm run build               # versão de produção em dist/, já conferida
npm run build:homologacao   # sem indexação, sem anúncios, com contas simuladas
npm run gerar               # as duas versões que os testes usam
npm run teste:navegador     # site público e jornadas
npm run teste:cadastur      # precisa de: pip install -r ferramentas/cadastur/requisitos.txt
npm run teste:servidor      # precisa de Postgres 16, psycopg e Deno
```

Precisa de Node 22. O build falha se houver link quebrado, imagem ausente, página fora da política, endereço atual sem substituto, contato de guia nos dados, segredo no pacote ou artigo sem decisão editorial.

| Quero | Onde |
|---|---|
| Editar uma trilha, artigo ou página | `conteudo/`, regras em [conteúdo](docs/operacao/conteudo.md) |
| Mudar produtos recomendados | `dados/produtos.json` |
| Decidir o que é indexado e o que tem anúncio | `dados/politica-paginas.json` |
| Entender como o site é montado | [arquitetura](docs/arquitetura.md) |
| Atender mensagens, perfis e pagamentos | [administração](docs/operacao/administracao.md) |
| Atualizar a base de guias | [Cadastur](docs/operacao/cadastur.md) |
| Atender pedido de correção ou remoção | [correção e exclusão](docs/operacao/correcao-e-exclusao.md) |
| Publicar ou voltar atrás | [publicação](docs/operacao/publicacao.md) |
| Mexer no banco e nas funções | [banco e funções](docs/operacao/banco-e-funcoes.md) |
| Ver o que existia e para onde foi | [funções](docs/inventario/funcional.md) e [endereços](docs/inventario/enderecos.csv) |
| Conferir os critérios de aceite | [aceite](docs/aceite.md) |

Este repositório é público. Nunca entram aqui: planilha bruta do Cadastur, registro e chave de exclusão (LGPD), contatos de guias, chaves de API.
