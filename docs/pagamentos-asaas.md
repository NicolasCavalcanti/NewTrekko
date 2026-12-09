# Pagamento por PIX com o Asaas — documentação técnica

Construído em 09/12/2026. Regras definidas pelo Nicolas: só PIX, conta Asaas no CNPJ do Trekko (62.286.383/0001-63), reembolso integral até 7 dias antes da expedição, repasse ao guia por PIX depois de 2 dias úteis do fim da expedição, 4% de taxa do Trekko e tarifa do Asaas descontadas do guia.

**Asaas × Mercado Pago (09/12/2026).** No mesmo dia foi construída e testada uma versão para o Mercado Pago (conta que o Trekko já tinha; branch `claude/pagamentos-mercadopago`, `docs/pagamentos-mercadopago.md`). Comparadas as duas, o Nicolas ficou com o **Asaas**: tarifa fixa por PIX recebido (R$ 1,99; R$ 0,99 nos 3 primeiros meses) contra 0,99% do valor no Mercado Pago, mais barata para o guia em reservas acima de cerca de R$ 200; repasse automático aos guias pela API, com validação de saque (no Mercado Pago, só com a API Payouts liberada pela equipe de Integrações deles; sem ela, PIX manual pelo app, e o próprio Mercado Pago avisa que repassar valores de terceiros pelo Pix da conta PJ dispara alertas antifraude). A versão Mercado Pago fica guardada, sem uso.

## Estado

| Parte | Onde | Situação |
|---|---|---|
| Telas do app (`-c1209a` + `assets/trekko-pay-c1209a.js`) | `gh-pages` (`a9acd84`, iguais às de `e61c60a`; de volta depois de cerca de 1h20 com a versão Mercado Pago `-c1209b`) | **No ar.** Com os pagamentos desligados, "Pagar e Reservar" mostra "abrem em breve" e não reserva nada. |
| Banco (`supabase/migrations/004_pagamentos_asaas.sql`) | esta branch | **Aplicado** no Supabase em 09/12/2026 (~22:11 UTC, SQL Editor), arquivo do commit `d054cc6` conferido por SHA-256. `billing.settings`: `asaas_env = sandbox`, `payments_enabled = false`. |
| Rotina (`005_agendamento_pagamentos.sql`) | esta branch | **Aplicada** em 09/12/2026: job `trekko-pagamentos-rotina` (`*/10 * * * *`). O `pg_net` ficou no esquema `public` (funções em `net`); nas próximas instalações, prefira `create extension pg_net with schema extensions`. |
| Função `pagamentos` (`supabase/functions/pagamentos/index.ts`) | esta branch | **Publicada** em 09/12/2026 pelo editor do painel, com "Verify JWT with legacy secret" desligado; `/pagamentos/saude` responde `ok` (sandbox). Faltam os segredos do Asaas. |
| Textos legais | `docs` do projeto / script `legal_pagamentos.py` (sessão) | Rascunho para revisão; publicar na ativação. |

Antes da 004, o banco tinha 1 expedição ("Inaugural", id 2), 0 inscrições e 0 chaves PIX de guia; as definições anteriores de `enroll_in_expedition` e `cancel_enrollment` estão no doc do projeto `supabase-tabelas-25nov2026`. A função antiga `create-mp-checkout` e o segredo `MERCADOPAGO_ACCESS_TOKEN` continuam no projeto, sem uso pelo site. A função usa `SUPABASE_SERVICE_ROLE_KEY`, que o painel já marca como legada: se o projeto desligar as chaves legadas, trocar por `SUPABASE_SECRET_KEYS`.

## Como funciona

**Viajante.** Na página da expedição paga, "Pagar e Reservar" abre o modal: resumo, regra de cancelamento com a data-limite, nome e CPF de quem paga (só na primeira vez), aceite dos Termos. "Gerar PIX" chama `POST /pagamentos/checkout`: o banco cria a inscrição `pending_payment` (segura as vagas por 30 min) e a cobrança; a função cria o cliente e a cobrança PIX no Asaas e devolve QR Code e copia-e-cola. O modal consulta `/status` a cada 4 s; a confirmação chega pelo webhook `PAYMENT_RECEIVED` (ou, se o webhook atrasar, pela consulta ao Asaas). Cancelar em Minhas Reservas mostra antes quanto volta.

**Guia.** No painel Financeiro, salva CPF/CNPJ, titular, chave PIX e aceita os três termos (`pay_guide_save_pix`). A chave fica "em análise" até o Trekko aprovar (`billing.aprovar_chave_pix`). "Remover" numa expedição com pagamento cancela tudo e reembolsa os viajantes (`/guia/cancelar-expedicao`).

**Dinheiro.** O PIX cai na conta Asaas do Trekko. A rotina (a cada 10 min) libera PIX vencidos, envia reembolsos e, depois do prazo de contestação, transfere ao guia `bruto − tarifa Asaas − 4%`. Exemplo: 2 vagas de R$ 300 pagas em 2 PIX → 600 − 2 × 0,99 − 24 = R$ 574,02.

**Prazos.** Reembolso integral se `data da expedição − hoje ≥ 7 dias` (horário de Brasília). Opcional (desligado): arrependimento do CDC art. 49 — integral até 7 dias depois do pagamento se faltarem ≥ 48 h (`billing.ativar_arrependimento(true)`). Contestação: da data da expedição até 0h do dia seguinte ao 2º dia útil depois do fim (feriados nacionais bancários 2026–2031 em `billing.holidays`). Repasse: primeira rotina depois desse horário.

## Segurança

- Tabelas de dinheiro no esquema privado `billing`, fora da API; o site só usa funções `pay_*` (usuário logado, sempre filtradas por `auth.uid()`), e a função do servidor usa `svc_*` (só `service_role`).
- Travas no banco: expedição paga não aceita inscrição direta (antes confirmava sem pagar); reserva com cobrança não é apagada; expedição com dinheiro não muda de data, não é cancelada por fora e não é apagada; vagas mantidas pelo banco (o app mandava `available_spots = capacity` ao editar); o guia não aprova a própria chave.
- **Validação de saque** (`/validacao-saque`): o Asaas pergunta antes de cada transferência/estorno. Só aprova repasse que o Trekko iniciou, com o mesmo valor, a mesma chave e titular compatível com o CPF/CNPJ do guia (`***.143.689-**`); estorno só se foi pedido pelo Trekko e no valor pedido; outro saque só com `billing.autorizar_saque_manual(valor)`. Quem roubar a chave de API não consegue tirar dinheiro.
- Webhooks e validação autenticados pelo header `asaas-access-token` (comparação em tempo constante). Eventos idempotentes pelo `id`.
- Repasse nunca é reenviado sozinho quando o resultado é incerto: vai para `review` (conferir no painel do Asaas).
- CPF de quem paga não é guardado (só os 4 últimos dígitos); notificações do Asaas desligadas para o cliente (`notificationDisabled`).

## Segredos da função (o dono da conta cola no Supabase)

| Nome | Valor |
|---|---|
| `ASAAS_API_KEY` | chave de API do Asaas (sandbox ou produção) |
| `ASAAS_ENV` | `sandbox` ou `production` |
| `ASAAS_WEBHOOK_TOKEN` | token aleatório (32+ caracteres), o mesmo configurado no webhook do Asaas |
| `ASAAS_VALIDATION_TOKEN` | opcional; token do mecanismo de validação de saque (se vazio, usa o do webhook) |

O banco precisa estar no mesmo ambiente: `select billing.definir_ambiente('sandbox')` / `('production')`. Se não estiver, a função recusa o checkout antes de criar qualquer coisa ("Pagamento indisponível no momento (configuração do Asaas)"), para que um PIX real nunca apareça como teste. `GET /pagamentos/saude` mostra se tudo confere, sem dados pessoais.

## Publicação (com autorização do Nicolas)

1. SQL Editor: colar `004_pagamentos_asaas.sql` (idempotente) e rodar.
2. Edge Functions → nova função `pagamentos` com o conteúdo de `index.ts`, **sem** "Verify JWT" (a função autentica sozinha), ou `supabase functions deploy pagamentos --no-verify-jwt --project-ref nyvfwvydcwmbafzxfozk`.
3. Segredos acima.
4. SQL Editor: `005_agendamento_pagamentos.sql`.
5. Asaas → Integrações → Webhooks: URL `https://nyvfwvydcwmbafzxfozk.supabase.co/functions/v1/pagamentos/webhook`, token = `ASAAS_WEBHOOK_TOKEN`, eventos de cobrança (`PAYMENT_*`) e de transferência (`TRANSFER_*`).
6. Asaas → Integrações → Mecanismos de segurança → validação de saque: URL `.../pagamentos/validacao-saque`, token, e marcar também estornos Pix.
7. `select billing.ativar_pagamentos(true);`

## Administração (SQL Editor)

```sql
select * from billing.painel_chaves_pix;                  -- chaves PIX dos guias (pendentes primeiro)
select billing.aprovar_chave_pix('<user_id>', 'CADASTUR conferido');
select billing.recusar_chave_pix('<user_id>', 'motivo');
select * from billing.painel_contestacoes;
select billing.resolver_contestacao(<id>, 'reembolsar' | 'liberar', 'nota');
select billing.reembolsar_reserva(<enrollment_id>, 'motivo');  -- reembolso integral manual
select billing.marcar_reembolso_manual(<enrollment_id>, 'comprovante');  -- reembolso recusado pelo Asaas: rodar ANTES de devolver à mão
select * from billing.painel_repasses;                    -- status 'review' = conferir no Asaas
select * from billing.painel_cobrancas;
select * from billing.painel_validacoes;                  -- decisões da validação de saque
select billing.autorizar_saque_manual(1500.00, 30, 'retirada da taxa');  -- antes de sacar pelo app do Asaas
select billing.ativar_pagamentos(false);                  -- pausa novas cobranças
update billing.settings set payouts_enabled = false;      -- pausa repasses
```

## Arquivos

- `supabase/migrations/004_pagamentos_asaas.sql` — 2.098 linhas, gerado de um modelo + feriados.
- `supabase/migrations/005_agendamento_pagamentos.sql` — pg_cron + pg_net.
- `supabase/functions/pagamentos/index.ts` — Deno, sem dependências.
- `supabase/tests/pagamentos/` — kit de testes (ver README): 112 testes no banco, 38 de ponta a ponta, 53 no navegador.

## Limites conhecidos

- Sem e-mails próprios (confirmação, lembrete, aviso ao guia): o viajante vê tudo em Minhas Reservas; o guia, no painel.
- Formato da chave PIX de celular no Asaas não está documentado: a função manda DDD+número e, se o Asaas recusar, repete com +55.
- No sandbox o estorno fica pendente até ser concluído pela API; a função conclui sozinha (`/v3/sandbox/payment/{id}/refund/confirm`) cerca de 9 s depois de pedir, só quando `ASAAS_ENV=sandbox`.
- Tarifa da transferência PIX ao guia (se houver) é a do Asaas; o valor transferido é o líquido calculado.
- Plano gratuito do Supabase pausa o projeto sem uso: com dinheiro envolvido, usar o plano Pro.
- Nota fiscal da taxa de 4% e tributação da intermediação: decidir com o contador.
