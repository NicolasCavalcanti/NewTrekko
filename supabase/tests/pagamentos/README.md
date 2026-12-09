# Testes do pagamento por PIX (Mercado Pago)

Rodam sem tocar no Supabase nem no Mercado Pago de verdade:

| Peça | Porta | Arquivo |
|---|---|---|
| Postgres 16 local com o esquema de produção (`local/00`–`03`) + `004` | 54329 | `local/*.sql`, `../../migrations/004_pagamentos_mercadopago.sql` |
| Supabase falso (GoTrue + PostgREST mínimo + repasse para a função) | 54321 | `fake_supabase.py` |
| Mercado Pago simulado (API Orders: PIX, consulta, cancelamento, reembolso, `/users/me`, notificações assinadas) | 54340 | `mock_mp.py` |
| Função `pagamentos` em Deno | 54330 | `run_local.ts` + `env.sh` |

Suítes:
- `test_sql.py` — regras no banco (125 testes): vagas, travas, checkout, situações da order, cancelamentos, arrependimento, expiração, cancelamento pelo guia, repasse liberado e marcado como pago, reembolsos recusados, tarifa, contestação, permissões.
- `test_fn.py` — ponta a ponta pela função (46 testes): site → função → banco ← notificações do Mercado Pago (assinatura, consulta quando a notificação não chega, QR assíncrono, PIX pago durante o cancelamento, aprovação automática no teste, ambiente trocado).
- `test_browser_pay.py` — telas do app no Chrome (56 testes), com a cópia local do site servida na 8765.

Os scripts usam os caminhos da sessão de trabalho (`/tmp/pgt`, `/home/claude/newtrekko`); ajuste antes de rodar em outra máquina.
`trekko-pay.fonte.js` é a fonte do `assets/trekko-pay-c1209b.js` publicado na `gh-pages`; `app_pagamentos_patch.py` gerou o app `-c1209b` a partir do `-c1208r`.
