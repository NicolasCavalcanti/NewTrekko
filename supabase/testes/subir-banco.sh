#!/usr/bin/env bash
# Sobe um Postgres 16 descartável com o esquema do projeto, sem tocar no Supabase.
# Uso: supabase/testes/subir-banco.sh   (depois: DSN "host=/tmp/pgt port=54329 user=postgres dbname=trekko")
set -euo pipefail
aqui="$(cd "$(dirname "$0")" && pwd)"; bin="${PG_BIN:-/usr/lib/postgresql/16/bin}"; dir="${PG_DIR:-/tmp/pgt}"
como() { if [ "$(id -u)" = 0 ]; then runuser -u postgres -- "$@"; else "$@"; fi; }
if [ ! -d "$dir/dados" ]; then
  mkdir -p "$dir"; [ "$(id -u)" = 0 ] && chown postgres "$dir"
  como "$bin/initdb" -D "$dir/dados" -U postgres -A trust >/dev/null
fi
como "$bin/pg_ctl" -D "$dir/dados" status >/dev/null 2>&1 || como "$bin/pg_ctl" -D "$dir/dados" -w -l "$dir/log" -o "-p 54329 -k $dir -c listen_addresses=127.0.0.1 -c fsync=off" start >/dev/null
sql() { psql -h "$dir" -p 54329 -U postgres -v ON_ERROR_STOP=1 -q "$@"; }
sql -d postgres -c 'drop database if exists trekko with (force)' -c "create database trekko encoding 'UTF8' locale 'C.UTF-8' template template0" 2>/dev/null
for f in "$aqui"/pagamentos/local/0*.sql "$aqui"/../migrations/004_*.sql "$aqui"/../migrations/006_*.sql "$aqui"/../migrations/008_*.sql "$aqui"/../migrations/009_*.sql "$aqui"/../migrations/010_*.sql; do sql -d trekko -f "$f" >/dev/null; done
echo "Banco de teste pronto em $dir (porta 54329)."
