#!/usr/bin/env python3
"""Testes do registro de supressão, com dados fictícios: python3 tools/lgpd_testes.py"""
import base64, json, os, subprocess, sys, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); import lgpd
ok = falhou = 0
def t(nome, cond):
    global ok, falhou; ok += bool(cond); falhou += not cond; print(('ok   ' if cond else 'FALHA'), nome)
def grava(p, docs): open(p, 'w', encoding='utf-8').write('\n'.join(json.dumps(d) for d in docs))
def roda(*a, **env): return subprocess.run([sys.executable, *a], capture_output=True, text=True, env={**{k: v for k, v in os.environ.items() if not k.startswith('LGPD_')}, **env})
with tempfile.TemporaryDirectory() as d:
    k1, k2, r = (os.path.join(d, n) for n in ('chave.jsonl', 'outra.jsonl', 'supressao.jsonl'))
    grava(k1, [{'id': 'hmac', 'data': {'k': base64.b64encode(os.urandom(32)).decode()}}]); grava(k2, [{'id': 'hmac', 'data': {'k': base64.b64encode(os.urandom(32)).decode()}}]); grava(r, [])
    class B(lgpd.Registro):
        def __init__(s, k): s._k = base64.b64decode(lgpd.ler_docs(k)[0]['data']['k']); s.s = {}
    b = B(k1); marca = {'id': b.codigo('conferencia', 'trekko'), 'data': {'t': 'conferencia'}}
    docs = [marca, {'id': b.cert('00123456789'), 'data': {'t': 'cert', 'esc': 'total'}}, {'id': b.email('Maria.Teste@Example.com '), 'data': {'t': 'email', 'esc': 'total'}}, {'id': b.cert('55555555555'), 'data': {'t': 'cert', 'esc': 'comunicacao'}}]
    grava(r, docs); reg = lgpd.Registro(r, k1)
    t('zero à esquerda e pontuação não mudam o código', reg.escopo('123.456.789') == 'total' and reg.escopo('0123456789') == 'total')
    t('e-mail ignora maiúsculas e espaços', reg.escopo(email='maria.teste@example.com') == 'total')
    t('só comunicação não tira do site', reg.escopo('55555555555') == 'comunicacao' and len(reg.sem_excluidos([{'cadasturNumber': '55555555555'}])) == 1)
    t('quem não pediu nada continua', reg.escopo('98765432100', 'outro@example.com') is None)
    t('número corrigido (officialCadasturNumber) também é conferido', reg.sem_excluidos([{'cadasturNumber': '999', 'officialCadasturNumber': '00123456789'}]) == [])
    t('registro não expõe número nem e-mail', not any(x in open(r).read().lower() for x in ('123456789', 'maria', '55555555555')))
    site = os.path.join(d, 'site'); os.makedirs(site + '/data')
    G = [{'id': i, 'name': f'GUIA FICTICIO {i}', 'cadasturNumber': n, 'uf': 'SP', 'city': 'Cidade', 'email': 'ab***@example.com', 'categories': ['Guia Regional'], 'validUntil': '2099-01-01'} for i, n in enumerate(('00123456789', '55555555555', '98765432100'))]
    def novo(): json.dump(G, open(site + '/data/guides.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    novo(); gd = os.path.join(AQUI, 'guias_dados.py'); e1 = {'LGPD_REGISTRO': r, 'LGPD_CHAVE': k1}
    x = roda(gd, site, '--gravar'); t('sem registro a carga não roda', x.returncode != 0 and 'não roda' in x.stderr and not os.path.exists(site + '/data/guias'))
    x = roda(gd, site, '--gravar', LGPD_REGISTRO=r, LGPD_CHAVE=k2); t('com a chave errada a carga não roda', x.returncode != 0 and 'não corresponde' in x.stderr and not os.path.exists(site + '/data/guias'))
    grava(r, [marca] + [{'id': f'{i:032x}', 'data': {'t': 'cert', 'esc': 'total'}} for i in range(99)]); x = roda(gd, site, **e1); t('exportação cortada em 100 linhas é recusada', x.returncode != 0 and 'cortada' in x.stderr); grava(r, docs)
    x = roda(gd, site, **e1); t('sem --gravar nada muda', x.returncode == 0 and len(json.load(open(site + '/data/guides.json'))) == 3 and '1 registro(s) fora' in x.stdout)
    x = roda(gd, site, '--gravar', **e1); j = json.load(open(site + '/data/guides.json')); l = json.load(open(site + '/data/guias/sp.json'))
    t('excluído sai da base, da lista e do perfil', x.returncode == 0 and [g['cadasturNumber'] for g in j] == ['55555555555', '98765432100'] and len(l) == 2 and not lgpd.achados_no_site(reg, site))
    novo(); x = roda(os.path.join(AQUI, 'lgpd.py'), 'conferir', '--site', site, **e1); t('planilha nova traz a pessoa de volta: conferir acusa', x.returncode == 1 and 'guides.json' in x.stdout and '123456789' not in x.stdout)
    roda(gd, site, '--gravar', **e1); x = roda(os.path.join(AQUI, 'lgpd.py'), 'conferir', '--site', site, **e1); t('e a carga seguinte bloqueia a reinserção', x.returncode == 0)
print(f'\n{ok} ok, {falhou} falha(s)'); sys.exit(bool(falhou))
