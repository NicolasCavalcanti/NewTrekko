#!/usr/bin/env bash
# Sobe banco, Supabase falso, Asaas simulado e a função de pagamentos, e roda todas as suítes de servidor.
# Precisa de Postgres 16, Python com psycopg (PY) e Deno (DENO). Nada sai da máquina.
set -uo pipefail
cd "$(dirname "$0")"; PY="${PY:-python3}"; DENO="${DENO:-deno}"; falhou=0
pids=(); trap 'kill "${pids[@]}" 2>/dev/null' EXIT
suite() { echo "── $1"; shift; "$@" > /tmp/suite.log 2>&1 && tail -n 3 /tmp/suite.log || { falhou=1; grep -E "FAIL|FALHA|rror" /tmp/suite.log | head -20; tail -n 5 /tmp/suite.log; }; }
./subir-banco.sh 2>/dev/null && suite 'Banco: pagamentos' "$PY" pagamentos/test_sql.py
./subir-banco.sh 2>/dev/null && suite 'Banco: administração e formulários' "$PY" administracao/testar.py
./subir-banco.sh 2>/dev/null
source pagamentos/env.sh
"$PY" pagamentos/fake_supabase.py >/tmp/fake.log 2>&1 & pids+=($!)
"$PY" pagamentos/mock_asaas.py >/tmp/asaas.log 2>&1 & pids+=($!)
"$DENO" run --allow-net --allow-env pagamentos/run_local.ts >/tmp/funcao.log 2>&1 & pids+=($!)
for p in 54321 54340 54330; do for _ in $(seq 50); do (exec 3<>/dev/tcp/127.0.0.1/$p) 2>/dev/null && break; sleep .2; done; done
suite 'Função: formulários' "$DENO" test --allow-net --allow-env formularios.test.ts
suite 'Função: pagamentos' "$PY" pagamentos/test_fn.py
exit $falhou
