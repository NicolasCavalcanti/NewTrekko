#!/usr/bin/env bash
# Sobe banco, Supabase falso, Asaas simulado e a função de pagamentos, e roda todas as suítes de servidor.
# Com o site gerado para o banco local em dist-banco/, testa também as telas contra ele:
#   TREKKO_AMBIENTE=homologacao TREKKO_BANCO_URL=http://127.0.0.1:54321 TREKKO_BANCO_CHAVE=anon-test-key npm run build && mv dist dist-banco
# Precisa de Postgres 16, Python com psycopg (PY) e Deno (DENO). Nada sai da máquina.
set -uo pipefail
cd "$(dirname "$0")"; PY="${PY:-python3}"; DENO="${DENO:-deno}"; falhou=0
pids=(); trap 'kill "${pids[@]}" 2>/dev/null' EXIT
suite() { echo "── $1"; shift; "$@" > /tmp/suite.log 2>&1 && tail -n 3 /tmp/suite.log || { falhou=1; grep -E "FAIL|FALHA|rror" /tmp/suite.log | head -20; tail -n 12 /tmp/suite.log; }; }
so="${1:-}"  # "site" roda só a parte do site
[ "$so" = site ] || { ./subir-banco.sh 2>/dev/null && suite 'Banco: pagamentos' "$PY" pagamentos/test_sql.py
./subir-banco.sh 2>/dev/null && suite 'Banco: administração e formulários' "$PY" administracao/testar.py; }
./subir-banco.sh 2>/dev/null
source pagamentos/env.sh
"$PY" pagamentos/fake_supabase.py >/tmp/fake.log 2>&1 & pids+=($!)
"$PY" pagamentos/mock_asaas.py >/tmp/asaas.log 2>&1 & pids+=($!)
"$DENO" run --allow-net --allow-env pagamentos/run_local.ts >/tmp/funcao.log 2>&1 & pids+=($!)
SUPABASE_URL=http://127.0.0.1:54321 "$DENO" run --allow-net --allow-env formularios_local.ts >/tmp/formularios.log 2>&1 & pids+=($!)
for p in 54321 54340 54330 54331; do for _ in $(seq 50); do (exec 3<>/dev/tcp/127.0.0.1/$p) 2>/dev/null && break; sleep .2; done; done
[ "$so" = site ] || { suite 'Função: formulários' "$DENO" test --allow-net --allow-env --allow-read=. formularios.test.ts
suite 'Função: pagamentos' "$PY" pagamentos/test_fn.py; }
# A suíte do site parte de um banco novo: a de pagamentos deixa cobranças e reservas para trás
if [ "$so" != site ] && [ -d ../../dist-banco ]; then kill "${pids[@]}" 2>/dev/null; wait 2>/dev/null; pids=(); ./rodar.sh site || falhou=1; exit $falhou; fi
if [ -d ../../dist-banco ]; then suite 'Site com banco local' node ../../testes/navegador/banco-local.mjs; fi
exit $falhou
