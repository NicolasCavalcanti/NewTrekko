# Arquitetura

## Produção em 28/12/2026 (antes desta versão)

| Item | Valor |
|---|---|
| Branch e commit | `gh-pages`, `be3c1fad2197cd410a625ff7cd691dcddaccf24b`, de 16/12/2026 |
| Hospedagem | GitHub Pages. Um push na `gh-pages` publica |
| Domínio e CDN | www.trekko.com.br, DNS e proxy na Cloudflare. JS e CSS ficam 4 horas em cache; HTML não fica |
| Banco | Supabase, projeto `nyvfwvydcwmbafzxfozk`: contas, expedições, reservas, pagamentos e formulários |
| Pagamentos | Função `pagamentos` com Asaas (PIX), no ar desde 10/12/2026 |
| Formulários | Função `formularios`, no ar desde 10/12/2026. **O código-fonte dela e as migrações 006 e 007 não estavam no GitHub** |

Fontes reconciliadas:

| Branch | O que tinha | O que foi aproveitado |
|---|---|---|
| `gh-pages` | site publicado, editado à mão | todo o conteúdo, fotos e dados (extração em `ferramentas/migracao/extrair.py`) |
| `master` | aplicação React com servidor tRPC que não está no ar | referência das telas; nada copiado |
| `claude/gerador-site` | scripts que refaziam parte das páginas | regras de geração e proteção LGPD |
| `claude/pagamentos-asaas` | migrações 001 a 005, função e testes de pagamento | tudo, sem mudar regras comerciais |
| `main` | cópia antiga, não publicada | nada. Ainda traz pessoas já excluídas no `data/guides.json`; o arquivo sai com esta versão, mas continua no histórico do Git |

## Versão nova

| Camada | Escolha | Motivo |
|---|---|---|
| Páginas públicas | Astro, HTML pronto no build | texto, títulos e links existem sem JavaScript, e um erro de conta ou pagamento não derruba o conteúdo |
| Conta, reservas, administração | Preact, só nessas páginas | pacote pequeno; carrega depois do conteúdo |
| Conteúdo | Markdown com cabeçalho validado | histórico de revisão e edição pelo navegador, no GitHub |
| Guias | JSON por estado, gerado de `dados/cadastur/` | a busca baixa só o estado pedido |
| Banco e funções | o mesmo Supabase | preserva contas, reservas e pagamentos sem migração de dados |

```
conteudo/       trilhas, artigos, destinos, equipamentos, páginas, categorias
dados/          fotos e licenças, produtos, política de páginas, redirecionamentos, auditoria, base do Cadastur
src/            modelos, componentes, estilos, scripts e aplicação
supabase/       migrações, funções e testes de servidor
ferramentas/    importação do Cadastur, conferência do build, inventário, migração
testes/         navegador e Cadastur
.github/        conferir (todo pull request), publicar (à mão), cadastur (semanal)
```

A homologação usa `TREKKO_AMBIENTE=homologacao`: tudo com noindex, sem anúncio nem Analytics. Sem `TREKKO_BANCO_URL`, contas, reservas e PIX são simulados no navegador. O build recusa a homologação apontada para o banco de produção.

## Sistema visual

Medidas e cores em `src/estilos/tokens.css`; componentes em `src/estilos/componentes.css`.

| Uso | Valor |
|---|---|
| Ação principal e links | floresta `#2d6a4f` |
| Cabeçalho, rodapé e destaque | mata `#1b4332` |
| Informação técnica | petróleo `#1e3a5f` |
| Fundos quentes | areia `#e7d9c0` e areia clara `#f8f4eb` |
| Detalhe | terra `#7c4b2a` |
| Títulos e texto | Sora e Inter, servidas pelo próprio site |

- Texto em `#26312b`, um pouco mais escuro e esverdeado que o grafite `#333` do guia da marca, para ganhar contraste sobre a areia.
- O nível da trilha tem cor e palavra; a cor nunca aparece sozinha.
- Botões: `botao` (ação principal), `botao--vazado` (secundária), `botao--texto` (terciária), `botao--perigo` (apaga ou recusa).
- Avisos: `aviso`, `aviso--ok`, `aviso--info`, `aviso--erro`. Estados: `estado--ok`, `estado--espera`.
- Alvos de toque, foco visível e contraste seguem WCAG 2.2 AA; a conferência automática roda em 18 modelos, em 390 e 1280 px.

## Orçamento por página

Medido em laboratório (celular simulado, 4G lento, processador 4 vezes mais lento, sem anúncios), em 28/12/2026: maior elemento visível entre 0,70 e 2,29 s, deslocamento de layout 0 e bloqueio entre 46 e 115 ms. Limites no teste `testes/navegador/desempenho.mjs`. **Não há dado de campo** desta versão: LCP, INP e CLS reais só depois da publicação.

## Decisão em aberto: hospedagem

Os [limites do GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) dizem que o serviço não é destinado a hospedar negócio online ou comércio eletrônico. Ele também não faz redirecionamento 301 nem permite cabeçalhos próprios. O Trekko vende reservas, então vale planejar a saída. O build já produz `_redirects`, aceito por Cloudflare Pages e Netlify. A troca de hospedagem é decisão de produto e não foi feita.
