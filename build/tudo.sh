#!/bin/bash
# Monta o site inteiro a partir da base no ar. Ordem importa: a limpeza e os títulos vêm no fim.
set -e
cd /home/claude/work/build
python3 -W ignore paginas.py
python3 novas.py
python3 novas2.py | tail -1
python3 novas6.py
python3 novas3.py
python3 novas5.py
python3 -W ignore novas4.py
python3 caixa.py
