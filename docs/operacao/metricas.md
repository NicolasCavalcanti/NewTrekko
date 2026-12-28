# Métricas

Google Analytics 4, só depois do aceite. Nenhum evento leva nome, e-mail, telefone, documento ou texto digitado.

| Evento | Quando |
|---|---|
| `page_view` | página aberta, com `page_type` igual ao modelo |
| `trail_click`, `trail_filter`, `favorite_add`, `favorite_remove` | ficha aberta por um cartão; filtro usado; favorito |
| `guide_search` | busca de guia, com estado e se houve resultado |
| `map_click`, `wikiloc_click` | saída para mapa ou traçado |
| `affiliate_click` | clique em produto, com a loja |
| `form_submit` | formulário aceito, com o tipo |
| `begin_checkout`, `purchase` | PIX gerado e pago |

Marque `form_submit`, `begin_checkout` e `purchase` como eventos principais no GA4.

## Acompanhar

| Pergunta | Onde | Quando |
|---|---|---|
| Páginas úteis estão indexadas? | Search Console, Páginas | semanal no primeiro mês |
| Que buscas trazem gente? | Search Console, Desempenho, por página e consulta | mensal |
| O site está rápido de verdade? | Search Console, Core Web Vitals | mensal; metas p75: LCP 2,5 s, INP 200 ms, CLS 0,1 |
| Busca sem resultado | GA4, `trail_filter` e `guide_search` com zero | mensal, vira pauta |
| Mensagens e perfis parados | Administração, Resumo | diário |
| Base de guias velha | Administração, Conteúdo e dados | a cada trimestre |
| Pagamentos | Administração, Financeiro | diário enquanto houver expedição |

Não há monitor externo de disponibilidade nem coleta de erros do navegador. Serviço novo é decisão à parte; até lá, a fila da Administração e o aviso de falha do GitHub Actions são os alertas.
