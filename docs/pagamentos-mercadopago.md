# Pagamento por PIX com o Mercado Pago — documentação técnica

Construído em 09/12/2026 sobre a conta Mercado Pago que o Trekko já tem. Regras definidas pelo Nicolas: só PIX, recebimento na conta do Trekko (CNPJ 62.286.383/0001-63), reembolso integral até 7 dias antes da expedição, repasse ao guia por PIX depois de 2 dias úteis do fim da expedição, 4% de taxa do Trekko e tarifa do PIX descontadas do guia.

Substitui a primeira versão (Asaas, branch `claude/pagamentos-asaas`), que nunca foi ativada.

## Estado

| Parte | Onde | Situação |
|---|---|---|
| Telas do app (`-c1209b` + `assets/trekko-pay-c1209b.js`) | `gh-pages` | **No ar.** Sem o servidor, "Pagar e Reservar" mostra "abrem em breve" e não reserva nada. |
| Banco (`supabase/migrations/004_pagamentos_mercadopago.sql`) | esta branch | Testado localmente; **não aplicado** no Supabase. |
| Rotina (`005_agendamento_pagamentos.sql`) | esta branch | Aplicar depois da 004 e da função. |
| Função `pagamentos` (`supabase/functions/pagamentos/index.ts`) | esta branch | Testada localmente; **não publicada**. Publicar com "Verify JWT" desligado (a notificação do Mercado Pago não traz JWT; a função autentica cada rota sozinha). |
| Textos legais | `supabase/tests/pagamentos/legal_pagamentos.py` | Rascunho para revisão; publicar na ativação. |

## Integração com o Mercado Pago

API **Orders** (Checkout Transparente), só PIX:

| Ação | Chamada | Detalhes |
|---|---|---|
| Gerar o PIX | `POST /v1/orders` | `type: online`, `processing_mode: automatic`, `total_amount` em texto, `external_reference: trekko-enr-<reserva>-chg-<cobrança>`, `payer.email` (só o e-mail da conta), um pagamento `{id: pix, type: bank_transfer}` com `expiration_time: PT30M` (mínimo do Mercado Pago: 30 min). `X-Idempotency-Key` aleatória por cobrança. Resposta: `qr_code`, `qr_code_base64`, `ticket_url`. |
| Consultar | `GET /v1/orders/{id}` | Única fonte de verdade: a função nunca usa o corpo da notificação. |
| Cancelar PIX não pago | `POST /v1/orders/{id}/cancel` | Se o Mercado Pago recusar (já pago, vencido), a função consulta a order e aplica o que ela disser — PIX pago durante o cancelamento vira reembolso automático. |
| Reembolso total | `POST /v1/orders/{id}/refund` (sem corpo) | Chave de idempotência fixa `refund-<order>`: repetir nunca devolve duas vezes. Prazo do Mercado Pago: 180 dias da aprovação. |
| Diagnóstico | `GET /users/me` | Só confere acesso e `site_id = MLB`. |
| Notificações | tópico **Order (Mercado Pago)** em Suas integrações → Webhooks | Assinatura `x-signature` (`ts`, `v1` = HMAC-SHA256 de `id:<data.id>;request-id:<x-request-id>;ts:<ts>;` com a assinatura secreta). Com o segredo configurado, notificação sem assinatura válida recebe 401. |

Situações da order → banco (`svc_apply_order`, idempotente por `order + situação`):

| Order | Efeito |
|---|---|
| `action_required` / `created` / `processing` | nada (PIX aguardando) |
| `processed` / `accredited` | pago: reserva confirmada; tarifa gravada; se a reserva já tinha sido cancelada ou a vaga acabou, reembolso automático |
| `refunded`, `processed` / `refunded` | reembolso concluído (inclusive feito à mão no painel do Mercado Pago) |
| `processed` / `partially_refunded` | marcado para conferência manual |
| `charged_back` | devolvido pelo banco de quem pagou (MED): reserva cancelada, fora do repasse |
| `expired`, `canceled`, `failed` | PIX encerrado; vaga liberada |

**Ambiente de testes.** Com as credenciais de teste, o Mercado Pago aprova sozinho a order cujo `payer.first_name` é `APRO`. A função faz isso só quando `MERCADOPAGO_ENV=test` e `billing.settings.test_autopay` está ligado (`billing.aprovar_pix_de_teste(false)` desliga, para testar vencimento e cancelamento). O banco (`billing.settings.mp_env`) e a função (`MERCADOPAGO_ENV`) precisam concordar; se não, o checkout é recusado sem criar nada.

**Segredos da função:** `MERCADOPAGO_ACCESS_TOKEN`, `MERCADOPAGO_ENV` (`test` | `production`), `MERCADOPAGO_WEBHOOK_SECRET`. O nome do token é o mesmo usado pela função antiga `create-mp-checkout` (Checkout Pro), que o site publicado não chama mais; se ela estiver publicada no Supabase, convém apagá-la.

## Repasse aos guias

O Mercado Pago tem API de saída de dinheiro (Payouts), mas em produção ela exige assinar cada pedido com uma chave registrada pela equipe de Integrações do Mercado Pago. Até isso existir, o repasse é **liberado pelo sistema e enviado pelo Trekko**:

1. Depois do prazo de contestação, a rotina recalcula o repasse da expedição e, se a chave PIX do guia estiver aprovada, marca o repasse como liberado (`processing`) com valor, titular e chave congelados.
2. `select * from billing.repasses_a_pagar;` lista o que pagar. O Trekko envia o PIX pelo app do Mercado Pago, confere que o nome do recebedor é o titular cadastrado e registra: `select billing.marcar_repasse_pago(<id>, '<identificador do PIX>');` (confirma também a titularidade da chave).
3. Se o PIX não sair: `select billing.marcar_repasse_falhou(<id>, '<motivo>', true);` — com `true`, a chave volta para análise; depois de nova aprovação, o repasse volta para a fila sozinho.

Valores: `bruto − tarifa do PIX − 4%`. A tarifa é 0,99% por PIX (preço público do Checkout Transparente), gravada em cada cobrança no momento do pagamento; `billing.definir_tarifa_pix(<percentual>)` ajusta para as próximas. Exemplo: 2 vagas de R$ 300 → 600 − 5,94 − 24 = **R$ 570,06**.

## Prazos

Reembolso integral se `data da expedição − hoje ≥ 7 dias` (horário de Brasília). Opcional (desligado): arrependimento do CDC art. 49 — integral até 7 dias depois do pagamento se faltarem ≥ 48 h (`billing.ativar_arrependimento(true)`). Contestação: da data da expedição até 0h do dia seguinte ao 2º dia útil depois do fim (feriados nacionais bancários 2026–2031 em `billing.holidays`). Repasse: liberado na primeira rotina depois desse horário.

## Segurança

- Tabelas de dinheiro no esquema privado `billing`, fora da API; o site só usa funções `pay_*` (usuário logado, sempre filtradas por `auth.uid()`), e a função do servidor usa `svc_*` (só `service_role`).
- Travas no banco: expedição paga não aceita inscrição direta (antes confirmava sem pagar); reserva com cobrança não é apagada; expedição com dinheiro não muda de data, não é cancelada por fora e não é apagada; vagas mantidas pelo banco; o guia não aprova a própria chave.
- O Trekko não pede nem guarda CPF de quem paga: o Mercado Pago só recebe o e-mail da conta.
- Toda decisão vem da API do Mercado Pago lida com o token do Trekko; notificações forjadas não confirmam nada. Reembolso com chave de idempotência fixa por order.
- O dinheiro nunca sai sozinho para terceiros: reembolsos voltam para quem pagou (o Mercado Pago devolve o PIX à origem) e repasses só saem pelas mãos do Trekko.

## Operação (SQL Editor)

| Para | Comando |
|---|---|
| Ligar/desligar pagamentos pelo site | `select billing.ativar_pagamentos(true);` |
| Ambiente | `select billing.definir_ambiente('test' \| 'production');` |
| Aprovação automática dos PIX de teste | `select billing.aprovar_pix_de_teste(true \| false);` |
| Tarifa do PIX | `select billing.definir_tarifa_pix(0.99);` |
| Chaves PIX dos guias | `select * from billing.painel_chaves_pix;` → `billing.aprovar_chave_pix(user_id, 'nota')` / `billing.recusar_chave_pix(user_id, 'motivo')` |
| Repasses a pagar | `select * from billing.repasses_a_pagar;` → `billing.marcar_repasse_pago(id, 'E2E…')` / `billing.marcar_repasse_falhou(id, 'motivo', true)` |
| Contestações | `select * from billing.painel_contestacoes;` → `billing.resolver_contestacao(id, 'reembolsar' \| 'liberar', 'nota')` |
| Reembolso por fora da regra | `select billing.reembolsar_reserva(reserva_id, 'motivo');` |
| Reembolso recusado pelo Mercado Pago, devolvido à mão | `select billing.marcar_reembolso_manual(reserva_id, 'comprovante');` |
| Cobranças | `select * from billing.painel_cobrancas;` |
| Saúde | `GET https://nyvfwvydcwmbafzxfozk.supabase.co/functions/v1/pagamentos/saude` |

## Testes

Ver `supabase/tests/pagamentos/README.md`. Resultado em 09/12/2026: banco 125/125, função ponta a ponta 46/46, telas no navegador 56/56, site 44/44, app logado 29/29.
