# Gerador do site do Trekko (layout de 15/12/2026)

Scripts que montaram a versão publicada na `gh-pages` em 15/12/2026. Esta branch só guarda as ferramentas: nada aqui vai para o ar.

## Como funciona

- **Entrada:** a versão anterior do site, commit `e95a5c6` da `gh-pages` (`BASE` em `build/comum.py`).
- **Saída:** um clone da `gh-pages` (`OUT` em `build/comum.py`).
- **Rodar:** ajuste os caminhos no topo de `build/comum.py` e em `build/tudo.sh` e execute `./tudo.sh`. Pode rodar quantas vezes quiser: o resultado é o mesmo.

| Arquivo | O que faz |
|---|---|
| `comum.py` | cabeçalho, rodapé, fotos, créditos, cores |
| `paginas.py` | páginas mantidas: categorias de equipamento, hubs de trilha, institucionais |
| `novas.py`, `artigos.py` | blog e artigos; `artigos.py` tem as correções de texto de 15/12 |
| `novas2.py` | início e lista de trilhas |
| `novas6.py` | fichas de trilha |
| `novas3.py` | busca de guias, perfil do guia, telas do app, 404 e cópia do app com as mudanças |
| `novas5.py` | índice de equipamentos |
| `novas4.py` | sobre, créditos, dados JSON, limpeza e sitemap |
| `caixa.py` | títulos em caixa normal e e-mails protegidos da troca da Cloudflare |
| `testes.py` | auditoria estática: links, imagens, âncoras, títulos, anúncios, sitemap |

## O que não sai do gerador

Editar direto na `gh-pages`: `assets/trekko-layout-v2.css`, `assets/trekko-conta-v1.js`, `assets/trekko-guias-v1.js`, `assets/trekko-guia-v1.js`, `assets/trekko-trilhas-v1.js`, `assets/fontes/`, `images/fotos/` e `data/guias/`.

A Cloudflare guarda JS e CSS por 4 horas: ao mudar um desses arquivos, publique com **nome novo** e troque a referência nas páginas.

## LGPD: quem pediu exclusão não volta

`tools/lgpd.py` guarda a regra: nenhuma carga de guias roda sem consultar o registro de supressão da Central LGPD. `tools/guias_dados.py` e `build/novas3.py` param com erro se ele faltar ou se a chave não bater. Exporte `supressao.jsonl` e `chave.jsonl` para uma pasta fora deste clone (o repositório é público) e aponte `LGPD_REGISTRO` e `LGPD_CHAVE`.

    python3 tools/lgpd.py conferir --site /caminho/do/clone-da-gh-pages    # procura excluídos no site
    python3 tools/lgpd_testes.py                                           # testes, com dados fictícios

## Depois de cada sincronização do CADASTUR

    python3 tools/guias_dados.py /caminho/do/clone-da-gh-pages --gravar

Refaz `data/guias/<uf>.json` e `data/guia/<n>.json` a partir de `data/guides.json` e mostra as contas. Atualize com elas o texto e a tabela de `/guias/`.

## Testes

`tools/ghp_server.py <pasta> <porta>` imita o GitHub Pages. Com ele no ar na porta 8765, `fluxo.py` passa pelos caminhos do visitante, `varre.py <largura>` abre todas as páginas e `sair.py` e `r404.py` conferem a saída da conta e os endereços antigos. Precisam do Playwright e do Chrome.
