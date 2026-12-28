# Critérios de aceite

Situação em 28/12/2026. **Atende**: provado em ambiente isolado. **Parcial**: falta o que está escrito. **Aberto**: ainda não dá para provar.

| ID | Critério | Situação | Prova e o que falta |
|---|---|---|---|
| AC-01 | Todo endereço e função tem destino | Atende | [200 endereços](inventario/enderecos.csv), nenhum sem destino; [funções](inventario/funcional.md) |
| AC-02 | Build reproduzível | Atende | clone limpo, `npm ci && npm run build`, saída idêntica à da pasta de trabalho |
| AC-03 | Jornadas em celular e computador | Parcial | 33 testes do site público, 23 de jornadas e 11 com banco local. **Falta** uma pessoa percorrer a prévia |
| AC-04 | Link direto, recarga e navegação iguais | Atende | HTML pronto no servidor em todo modelo; teste sem JavaScript |
| AC-05 | Importação de lote real íntegra | Parcial | [ensaio com o 3T2026 real](operacao/cadastur.md#ensaio-de-leitura-do-3t2026): 47.304 linhas, dentro de todos os limites medidos. **Falta** gravar, com o registro LGPD |
| AC-06 | Repetir o lote não duplica nem destrói | Atende | segunda leitura do 3T2026 real não mudou nada; gravação repetida testada com dados inventados |
| AC-07 | Arquivo ruim não derruba a base | Atende | vazio, corrompido, coluna faltando e variação anormal: base anterior intacta |
| AC-08 | Excluído não volta | Atende | carga, desfazer, regeneração e publicação testadas com registro de teste. A conferência com o registro real roda na publicação |
| AC-09 | Contato restrito não vaza | Atende | build barra e-mail e telefone nos dados de guias; `perfil_publico` só devolve o autorizado |
| AC-10 | Indexação e anúncio independentes | Atende | `dados/politica-paginas.json`, conferida em cada página pelo build |
| AC-11 | Sitemap, canônico, robots e status coerentes | Atende | varredura das 200 páginas; 142 no sitemap. Linha de base conferida no site atual em 28/12: 156 endereços em 200, canônico e robots iguais aos do inventário. Repetir após a troca |
| AC-12 | Conteúdo revisado | Parcial | 64 artigos com decisão registrada. **Falta** revisão de profissional de saúde em 10 deles (publicados com aviso e sem anúncio) |
| AC-13 | Contadores batem com os dados | Atende | contadores saem da mesma lista; build compara guias com o manifesto |
| AC-14 | Consentimento funciona | Atende | antes, recusa, aceite, escolha e mudança testados. **Conferir** exigência de CMP certificada se houver público da Europa |
| AC-15 | Pagamento testado isolado | Atende | 112 testes de banco e 38 da função, com Asaas simulado: estados, retomada, repetição, cancelamento, contestação e repasse |
| AC-16 | Endereços mudados chegam ao destino | Atende | 50 regras sem cadeia, conferidas pelo build |
| AC-17 | Volta ensaiada | Parcial | site: árvore idêntica após a volta. Base de guias: excluído não volta. **Falta** testar cópia do banco de produção |
| AC-18 | Dossiê do AdSense completo | Parcial | pronto no plano entregue ao responsável. **Falta** a parte da conta |

## Pendências

| Prioridade | Pendência | Responsável | Depende de |
|---|---|---|---|
| P0 | Comparar 006 e a função `formularios` com produção | Engenharia | acesso ao painel do Supabase |
| P0 | Cópia do banco antes do corte | Operação (Nico) | conexão do Supabase |
| P0 | Segredos LGPD no GitHub | Dados (Nico) | Central LGPD |
| P0 | Gravar o 3T2026 | Dados | segredos LGPD |
| P1 | Ler a [prévia](https://trekko-homologacao.netlify.app) e aprovar o pull request | Produto (Nico) | login da Netlify |
| P1 | Aplicar 008 e criar administrador | Operação (Nico) | comparação da 006 |
| P1 | Chave do Resend | Operação (Nico) | conta no Resend e DNS |
| P1 | Decidir a hospedagem | Produto (Nico) | [arquitetura](arquitetura.md) |
| P1 | Definir profissional que revisa saúde | Conteúdo (Nico) | contratação ou parceria |
| P1 | Verificação em duas etapas nas contas de operação | Operação (Nico) | |
| P2 | Consolidar 5 pares de artigos parecidos | Conteúdo | buscas de cada um no Search Console |
| P2 | Conferir números divergentes da Pedra do Baú | Conteúdo | resposta do monumento |
| P2 | Fichas novas em Minas (Cipó, Lapinha a Tabuleiro) | Conteúdo | base estável |
| P2 | Limpar o histórico do Git | Engenharia | decisão: muda os códigos dos commits |
| P2 | Prazo de guarda das mensagens | Produto (Nico) | decisão |
