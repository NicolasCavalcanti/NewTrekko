# Conteúdo

## Editar

1. Administração, aba **Conteúdo e dados**, botão **Editar** (abre o arquivo no GitHub), ou direto em `conteudo/`.
2. Salve em uma branch e abra um pull request. O fluxo **Conferir** valida cabeçalho, links, imagens e política.
3. Aprovado o pull request, rode **Publicar**.

`situacao: rascunho` mantém o item fora do site, da busca, do sitemap e dos contadores. Hoje há uma trilha em rascunho.

## Ficha de trilha

Precisa de foto, título e descrição para busca, resumo, data de revisão e pelo menos uma fonte; sem isso o build falha. Regras:

- Diga se a distância é só de ida ou ida e volta, e se é aproximada.
- Dado sem fonte sai ou aparece como não confirmado.
- Preço de ingresso, abertura e exigência de guia levam a data e o endereço oficial.
- Nunca afirme que um guia atende uma trilha só porque está registrado no mesmo estado.
- Mudar `revisado` sem reler a página não é revisão.

## Artigo

Todo artigo publicado tem uma entrada em `dados/auditoria-artigos.json` com decisão, o que foi feito e responsável. Decisões: `manter`, `atualizar`, `consolidar`, `reescrever`, `retirar`.

- Para consolidar ou retirar: mova o que for útil, apague o arquivo e registre o endereço antigo em `dados/redirecionamentos.json`.
- Não escreva relato de campo, teste de equipamento, depoimento ou credencial que não existiu.
- A assinatura "Equipe Trekko" é da empresa. Use nome de pessoa só quando ela escreveu ou revisou.

**AdSense.** Toda página leva a etiqueta `google-adsense-account`, que diz ao Google de quem é o site e não carrega anúncio. O código de anúncio só entra em ficha de trilha e artigo, conforme `dados/politica-paginas.json`. O build confere os dois contra o `ads.txt`.

**Saúde e primeiros socorros.** Dez artigos têm `saude: true`: mostram o aviso "sem revisão de profissional de saúde" e ficam sem anúncio. Depois de uma revisão de verdade, por pessoa com registro profissional: identifique a pessoa e a data no artigo, retire a marca `saude` e a exceção em `dados/politica-paginas.json`.

## Checklist de revisão

| Tipo | Quem revisa | De quanto em quanto tempo |
|---|---|---|
| Ingresso, abertura, exigência de guia | Editorial (Nico) | 3 meses, e antes de feriado prolongado |
| Ficha de trilha completa | Editorial (Nico) | 6 meses |
| Saúde e segurança | Profissional de saúde (a definir) | antes de liberar anúncio e a cada 12 meses |
| Artigos de destino e planejamento | Editorial (Nico) | 12 meses |
| Equipamentos e produtos | Administrador | 3 meses |
| Páginas legais | Produto (Nico) | quando a regra ou o produto mudar |

Antes de aprovar: a página responde ao que o título promete? Cada número tem fonte? Há promessa de segurança, "garantido", "o melhor"? Foto é do lugar citado e tem crédito? O texto alternativo descreve a cena?
