#!/usr/bin/env bash
# Gera e confere as duas versões que os testes usam: dist-producao/ e dist/ (homologação simulada)
set -euo pipefail
npm run --silent build > /tmp/build-producao.log 2>&1 || { tail -40 /tmp/build-producao.log; exit 1; }
rm -rf dist-producao; mv dist dist-producao; tail -2 /tmp/build-producao.log
npm run --silent build:homologacao > /tmp/build-homologacao.log 2>&1 || { tail -40 /tmp/build-homologacao.log; exit 1; }
tail -2 /tmp/build-homologacao.log
