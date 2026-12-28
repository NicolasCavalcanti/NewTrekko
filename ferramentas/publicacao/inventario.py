#!/usr/bin/env python3
"""Compara o site no ar com a versão nova, endereço por endereço, e grava docs/inventario/enderecos.csv.

    python3 ferramentas/publicacao/inventario.py <cópia da gh-pages> dist-producao

Lê os arquivos publicados, não a rede: o status HTTP de cada endereço é o que o GitHub Pages dá para o arquivo.
"""
import csv, json, os, re, sys
antigo, novo = sys.argv[1:3]
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
ORIGEM = 'https://www.trekko.com.br'

def paginas(raiz):
    r = {}
    for pasta, _, nomes in os.walk(raiz):
        if '.git' in pasta: continue
        for n in nomes:
            if not n.endswith('.html'): continue
            rel = os.path.relpath(os.path.join(pasta, n), raiz)
            url = '/' + (rel[:-10] if rel.endswith('index.html') else rel[:-5])
            h = open(os.path.join(raiz, rel), encoding='utf-8').read()
            pega = lambda e: (re.search(e, h) or [None, ''])[1]
            r[url] = dict(robots=pega(r'<meta[^>]+name="robots"[^>]+content="([^"]*)"') or 'sem marcação',
                          canonico=pega(r'<link[^>]+rel="canonical"[^>]+href="([^"]*)"').replace(ORIGEM, ''),
                          passagem='http-equiv="refresh"' in h, tipo=pega(r'data-tipo="([^"]+)"'),
                          anuncio='adsbygoogle.js' in h)
    return r

def fonte(u, tipo):
    s = u.strip('/').split('/')[-1]
    return {'ficha': f'conteudo/trilhas/{s}.md', 'artigo': f'conteudo/artigos/{s}.md', 'categoria-blog': f'conteudo/categorias/{s}.md',
            'hub': 'conteudo/destinos/', 'equipamento': 'conteudo/equipamentos/', 'redirecionamento': 'dados/redirecionamentos.json'}.get(tipo, 'src/pages/ e conteudo/paginas/')

regras = {r['de']: r for r in json.load(open(os.path.join(RAIZ, 'dados/redirecionamentos.json')))['regras']}
no_mapa = lambda raiz: {m.replace(ORIGEM, '') or '/' for m in re.findall(r'<loc>([^<]+)</loc>', open(os.path.join(raiz, 'sitemap.xml')).read())}
a, n, ma, mn = paginas(antigo), paginas(novo), no_mapa(antigo), no_mapa(novo)
sim = lambda b: 'sim' if b else 'não'
linhas, contas = [], {}
for u in sorted(set(a) | set(n) | set(regras)):
    x, y, r = a.get(u), n.get(u), regras.get(u)
    if u == '/404': destino, motivo = 'preservar', 'página de erro'
    elif r: destino, motivo = 'consolidar', r['motivo']
    elif x and y: destino, motivo = 'melhorar', 'mesmo endereço, refeito a partir das fontes'
    elif y: destino, motivo = 'novo', 'não existia no ar'
    else: destino, motivo = 'SEM DESTINO', ''
    contas[destino] = contas.get(destino, 0) + 1
    linhas.append([u, ('redireciona' if x['passagem'] else '404' if u == '/404' else '200') if x else '404', x['robots'] if x else '', x['canonico'] if x else '', sim(u in ma), sim(x and x['anuncio']),
                   destino, r['para'] if r else u, y['tipo'] if y else '', y['robots'] if y else '', y['canonico'] if y else '', sim(u in mn), sim(y and y['anuncio'] ), fonte(u, y['tipo'] if y else ''), motivo])
saida = os.path.join(RAIZ, 'docs/inventario/enderecos.csv')
os.makedirs(os.path.dirname(saida), exist_ok=True)
with open(saida, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow('endereco,status_hoje,robots_hoje,canonico_hoje,sitemap_hoje,anuncio_hoje,destino,endereco_novo,modelo_novo,robots_novo,canonico_novo,sitemap_novo,anuncio_novo,fonte,motivo'.split(','))
    w.writerows(linhas)
print(len(linhas), 'endereços:', contas)
print('perdem anúncio:', sum(l[5] == 'sim' and l[12] == 'não' for l in linhas), '| ganham:', sum(l[5] == 'não' and l[12] == 'sim' for l in linhas))
print('mudam de indexação:', [l[0] for l in linhas if l[1] == '200' and (l[4] != l[11])])
sys.exit('SEM DESTINO' in contas)
