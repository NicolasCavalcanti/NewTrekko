#!/usr/bin/env python3
"""Refaz os arquivos que a busca e o perfil de guias usam, a partir de data/guides.json.

Rodar dentro de um clone da gh-pages, sempre que data/guides.json mudar (sincronização do CADASTUR):
    python3 guias_dados.py /caminho/do/clone            # só confere e mostra as contas
    python3 guias_dados.py /caminho/do/clone --gravar   # grava os arquivos

LGPD: só roda com o registro de supressão exportado da Central LGPD (ver lgpd.py). Quem pediu exclusão sai de
data/guides.json e dos arquivos abaixo, mesmo que a planilha nova do CADASTUR traga a pessoa de volta.

Cria:
  data/guias/<uf>.json   lista por estado: [nome, número, cidade, validade, categorias em bits, motorista, verificado]
  data/guia/<n>.json     perfis agrupados pelo resto da divisão do número por 97
Os contatos só saem no perfil de quem tem isVerified = true. Os demais ficam sem contato.
As contas da página /guias/ (texto e tabela por estado) são mostradas no fim para atualizar à mão.
"""
import collections, datetime, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lgpd
BIT = {'Guia Regional': 1, 'Excursão Nacional - Brasil / América do Sul': 2, 'Atrativo Natural': 4, 'Excursão Internacional': 8, 'Atrativo Cultural': 16}
def bits(g): return sum(BIT.get(c, 0) for c in set(g.get('categories') or []))
def numero(g):
    bruto = str(g['cadasturNumber']).strip().strip('"'); return bruto, re.sub(r'\D', '', bruto)
def grava(p, d): json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
def main(raiz, gravar):
    reg = lgpd.exigir()  # para aqui se o registro de supressão não estiver disponível
    antes, depois = lgpd.remover(reg, raiz, gravar)
    G = reg.sem_excluidos(json.load(open(os.path.join(raiz, 'data/guides.json'), encoding='utf-8')))
    print(f'LGPD: registro consultado; {antes - depois} registro(s) fora por pedido de exclusão')
    uf, perfil, fora = collections.defaultdict(list), collections.defaultdict(dict), collections.Counter()
    for g in G:
        bruto, n = numero(g); assert re.fullmatch(r'\d{5,14}', n), ('número fora do formato', bruto)
        b = bits(g); v = 1 if g.get('isVerified') else 0; m = 1 if g.get('isDriverGuide') else 0; val = str(g.get('validUntil') or '')[:10]
        for c in g.get('categories') or []:
            if c not in BIT: fora[c] += 1
        uf[(g.get('uf') or '').lower()].append([g.get('name') or '', bruto, g.get('city') or '', val, b, m, v])
        r = [g.get('name') or '', g.get('uf') or '', g.get('city') or '', val, b, m]
        if v or bruto != n: r += [v] + ([g.get('email') or '', g.get('phone') or '', g.get('website') or ''] if v else ['', '', '']) + ([bruto] if bruto != n else [])
        perfil[int(n) % 97][n] = r
    for l in uf.values(): l.sort(key=lambda r: r[0])
    if gravar:
        for d in ('data/guias', 'data/guia'):
            shutil.rmtree(os.path.join(raiz, d), ignore_errors=True); os.makedirs(os.path.join(raiz, d))
        for k, l in uf.items(): grava(os.path.join(raiz, f'data/guias/{k}.json'), l)
        for k, d in perfil.items(): grava(os.path.join(raiz, f'data/guia/{k}.json'), d)
    hoje = datetime.date.today().isoformat()
    print('registros:', len(G), '| com validade em dia hoje:', sum(1 for g in G if str(g.get('validUntil') or '')[:10] >= hoje), '| categorias fora do mapa:', dict(fora))
    print('por estado:', {k.upper(): [len(l), sum(1 for r in l if r[3] >= hoje)] for k, l in sorted(uf.items())})
    print('gravado' if gravar else 'nada gravado (use --gravar)'); return uf, perfil
if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1], '--gravar' in sys.argv)
