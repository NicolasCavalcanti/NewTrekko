# Testes do pagamento por PIX (Asaas)

Rodam sem tocar no Supabase nem no Asaas de verdade:

| Peça | Porta | Arquivo |
|---|---|---|
| Postgres 16 local com o esquema de produção (`local/00`–`03`) + `004` | 54329 | `local/*.sql`, `../../migrations/004_pagamentos_asaas.sql` |
| Supabase falso (GoTrue + PostgREST mínimo + repasse para a função) | 54321 | `fake_supabase.py` |
| Asaas simulado (cobranças, QR, estorno, transferências, webhooks e validação de saque) | 54340 | `mock_asaas.py` |
| Função `pagamentos` em Deno | 54330 | `run_local.ts` + `env.sh` |

Suítes:
- `test_sql.py` — regras no banco (112 testes): vagas, travas, checkout, webhooks, cancelamentos, arrependimento, expiração, cancelamento pelo guia, repasses, validação de saque, contestação, reembolso feito à mão, permissões.
- `test_fn.py` — ponta a ponta pela função (38 testes): site → função → banco ← webhooks/validação do Asaas, inclusive banco e função em ambientes diferentes.
- `test_browser_pay.py` — telas do app no Chrome (53 testes), com a cópia local do site servida na 8765.

Os scripts usam os caminhos da sessão de trabalho (`/tmp/pgt`, `/home/claude/newtrekko`); ajuste antes de rodar em outra máquina.
`trekko-pay.fonte.js` é a fonte do `assets/trekko-pay-c1209a.js` publicado na `gh-pages`; `app_pagamentos_patch.py` gerou o app `-c1209a`.
