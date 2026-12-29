#!/usr/bin/env python3
"""Testes da importação do Cadastur, só com pessoas inventadas. Uso: python3 testes/cadastur/testar.py (precisa de openpyxl)"""
import base64, contextlib, csv, datetime as dt, io, json, os, random, shutil, sys, tempfile
from unittest import mock
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(RAIZ, 'ferramentas', 'cadastur'))
import importar, lgpd, openpyxl
falhas = total = 0
def t(nome, cond, extra=''):
    global falhas, total; total += 1; falhas += not cond; print(('ok    ' if cond else 'FALHA ') + nome + ('' if cond else f': {extra}'))

CAB = ['Tipo', 'Número do Certificado', 'Situação Cadastral', 'UF', 'Município', 'Nome Completo', 'CPF', 'Data de Nascimento', 'E-mail Comercial', 'Telefone Comercial', 'Validade do Certificado', 'Idiomas', 'Municípios de Atuação', 'Categoria', 'Segmento', 'Guia Motorista']
def pessoa(i, **k):
    p = dict(n=f'{i:011d}', sit='Regular', uf=('SP', 'RJ', 'MG')[i % 3], cid='Cidade Exemplo', nome=f'PESSOA FICTICIA {i}', val=dt.datetime(2028, 1, 1 + i % 28), cat='Guia Regional, Especializado em Atrativo Natural', mot='Não')
    p.update(k); return ['PF', p['n'], p['sit'], p['uf'], p['cid'], p['nome'], '123.456.789-09', '01/01/1980', 'segredo@exemplo.com', '(11) 98888-7777', p['val'], 'Português', 'Várias', p['cat'], 'Ecoturismo', p['mot']]
def xlsx(caminho, linhas, cab=CAB):
    w = openpyxl.Workbook(write_only=True); a = w.create_sheet('Guia de Turismo - PF'); a.append(['Cadastur: guias de turismo']); a.append([]); a.append(cab)
    for l in linhas: a.append(l)
    b = w.create_sheet('Leia-me'); b.append(['Observações']); w.save(caminho)

tmp = tempfile.mkdtemp()
try:
    # ── Registro de supressão de teste ──
    k = base64.b64encode(os.urandom(32)).decode(); CH, RG = os.path.join(tmp, 'chave.jsonl'), os.path.join(tmp, 'registro.jsonl')
    open(CH, 'w').write(json.dumps({'id': 'hmac', 'data': {'k': k}}))
    class Cru(lgpd.Registro):
        def __init__(s): s._k = base64.b64decode(k)
    cru = Cru()
    def registro(*nums): open(RG, 'w').write('\n'.join(json.dumps(x) for x in [{'id': cru.codigo('conferencia', 'trekko'), 'data': {'t': 'conferencia'}}, *({'id': cru.cert(n), 'data': {'t': 'cert', 'esc': 'total'}} for n in nums)]))
    N = 400
    def nova_raiz(nome):
        r = os.path.join(tmp, nome); os.makedirs(r + '/guias'); lim = json.load(open(RAIZ + '/dados/cadastur/limites.json')); lim['regras']['linhas_minimas']['limite'] = 300
        for x in ('numero_repetido', 'nome_divergente', 'numero_invalido', 'uf_invalida', 'validade_invalida'): lim['regras'][x]['limite'] = 0.02
        json.dump(lim, open(r + '/limites.json', 'w')); ufs = {}
        # Base antiga: um registro sem o zero à esquerda (caso real) e um que não estará na planilha
        for i in range(1, N): ufs.setdefault(('SP', 'RJ', 'MG')[i % 3], []).append([f'PESSOA FICTICIA {i}', str(1777114045) if i == 7 else f'{i:011d}', 'Cidade Exemplo', '2027-01-01', 1, 0, 0])
        for u, l in ufs.items(): json.dump(l, open(f'{r}/guias/{u.lower()}.json', 'w'))
        json.dump({'versao': 1, 'competencia': None, 'registros': N - 1, 'publicadoEm': '2026-12-16'}, open(r + '/manifesto.json', 'w')); return r
    def rodar(raiz, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), mock.patch.object(sys, 'argv', ['importar.py', '--raiz', raiz, '--registro', RG, '--chave', CH, *args]):
            try: importar.main(); c = 0
            except SystemExit as e: c = e.code if isinstance(e.code, int) else 1; out.write('' if isinstance(e.code, int) else str(e.code))
        return c, out.getvalue()
    foto = lambda r: {f: open(f'{r}/guias/{f}').read() for f in sorted(os.listdir(r + '/guias'))}
    base = lambda r: {l[1]: l for f in foto(r).values() for l in json.loads(f)}

    # Planilha: 3 a menos (ausentes), 5 novos, 1 repetido divergente, 1 nome divergente, 1 suspenso
    linhas = [pessoa(i) for i in range(1, N) if i not in (10, 11, 12, 7)] + [pessoa(7, n='01777114045')] + [pessoa(i) for i in range(1000, 1005)] + [pessoa(20, cid='Outra')]
    linhas[29] = pessoa(int(linhas[29][1]), nome='OUTRO SUJEITO'); div = linhas[29][1]
    linhas[39] = pessoa(int(linhas[39][1]), sit='Suspensa'); susp = linhas[39][1]
    P = os.path.join(tmp, 'guia-de-turismo-3-trimestre-2026.xlsx'); xlsx(P, linhas); registro('00000000050', '1003')

    r = nova_raiz('a'); antes = foto(r)
    c, s = rodar(r, '--planilha', P); t('conferência não grava', c == 0 and foto(r) == antes, s)
    t('trimestre sai do nome do arquivo', '3T2026' in s)
    c, s = rodar(r, '--planilha', P, '--gravar'); b = base(r); m = json.load(open(r + '/manifesto.json'))
    t('carga completa grava', c == 0 and m['competencia'] == '3T2026' and m['registros'] == len(b), s)
    t('zero à esquerda recuperado, sem duplicar a pessoa', '01777114045' in b and '1777114045' not in b)
    t('ausentes continuam, marcados com o trimestre', all(b[f'{i:011d}'][7] == '3T2026' for i in (10, 11, 12)))
    t('novos entram, menos quem pediu exclusão', '00000001000' in b and '00000001003' not in b and '00000000050' not in b)
    t('nome divergente não sobrescreve', b[div][0].startswith('PESSOA') and b[div][3] == '2027-01-01')
    t('repetido divergente vai para revisão', b['00000000020'][2] == 'Cidade Exemplo' and b['00000000020'][3] == '2027-01-01')
    t('suspensão declarada aparece', b[susp][7] == 'suspensa', b[susp])
    t('ninguém vira verificado pela planilha', all(x[6] == 0 for x in b.values()))
    tudo = ''.join(foto(r).values()) + json.dumps(m) + s
    t('CPF, nascimento, e-mail e telefone não passam', not any(x in tudo for x in ('123.456', '1980', 'segredo', '98888')))
    t('relatório não cita ninguém', 'FICTICIA' not in s and '01777114045' not in s)
    f1 = foto(r); c, s = rodar(r, '--planilha', P, '--gravar'); t('rodar de novo não muda nada', c == 3 and foto(r) == f1, s)

    # ── Supressão persistente ──
    registro('00000000050', '1003', '60'); c, s = rodar(r, '--so-supressao', '--gravar'); t('pedido novo sai sem planilha nova', c == 0 and '00000000060' not in base(r), s)
    c, s = rodar(r, '--desfazer'); t('voltar a versão anterior não traz o excluído de volta', c == 0 and '00000000060' not in base(r) and json.load(open(r + '/manifesto.json'))['registros'] == len(base(r)), s)
    os.makedirs(r + '/dist/data/guias'); json.dump([['X', '60', 'Y', '2028-01-01', 1, 0, 0]], open(r + '/dist/data/guias/sp.json', 'w'))
    t('conferência acusa excluído em qualquer cópia', lgpd.achados_no_site(lgpd.Registro(RG, CH), r + '/dist') == {'data/guias/sp.json': 1})
    rm = nova_raiz('max'); f0, b0 = foto(rm), base(rm); registro(*map(str, range(100, 110)))
    c, s = rodar(rm, '--so-supressao', '--gravar'); t('muita gente de uma vez para e pede conferência', c == 1 and '10 registros de uma vez' in s and foto(rm) == f0, s)
    c, s = rodar(rm, '--so-supressao', '--gravar', '--max', '10'); b1 = base(rm)
    t('com o limite ampliado, sai só quem está no registro', c == 0 and '399 -> 389' in s and set(b0) - set(b1) == {f'{i:011d}' for i in range(100, 110)} and all(b0[x] == b1[x] for x in b1), s)
    t('mostra quantos códigos há, sem dizer de quem', 'Registro de exclusão com 10 código(s).' in s and not any(f'{i:011d}' in s for i in range(100, 110)), s)
    c, s = rodar(rm, '--so-supressao', '--gravar'); t('ninguém a retirar: não regrava', c == 3 and base(rm) == b1, s)
    registro('00000000050', '1003', '60')

    # ── Barreiras ──
    def barra(nome, trecho, linhas=None, cab=CAB, args=(), arq='x3.xlsx', raiz=None):
        rr = raiz or nova_raiz('b' + str(random.random())); a0 = foto(rr); p = os.path.join(tmp, arq)
        if linhas is not None: xlsx(p, linhas, cab)
        c, s = rodar(rr, '--planilha', p, '--competencia', '3T2026', '--gravar', *args); t(nome, c == 1 and trecho in s and foto(rr) == a0, (c, s[-300:]))
    barra('coluna sumiu', 'mudou de formato', linhas, ['Outro' if c == 'Município' else c for c in CAB])
    barra('nenhuma aba reconhecida', 'nenhuma aba', linhas, ['a'] * len(CAB))
    barra('planilha vazia', 'linhas_minimas', [])
    barra('planilha cortada', 'linhas_minimas', linhas[:100])
    barra('números ilegíveis demais', 'numero_invalido', [pessoa(i, n='ABC' if i % 10 == 0 else f'{i:011d}') for i in range(1, N)])
    barra('novos demais', 'novos', [pessoa(i) for i in range(1, N + 100)])
    c, s = rodar(nova_raiz('exc'), '--planilha', os.path.join(tmp, 'x3.xlsx'), '--competencia', '3T2026', '--gravar', '--excecao', 'novos=conferido com o portal em 28/12'); t('exceção com motivo passa e fica no manifesto', c == 0 and 'conferido com o portal' in open(os.path.join(tmp, 'exc/manifesto.json')).read(), s)
    c, s = rodar(nova_raiz('exc2'), '--planilha', P, '--excecao', 'linhas_minimas=motivo bem comprido'); t('regra sem exceção não cede', c == 2, (c, s[-200:]))
    c, s = rodar(r, '--planilha', P, '--competencia', '2T2026', '--gravar'); t('trimestre antigo não entra por cima', c == 1 and 'mais antiga' in s, s)
    g0 = foto(r); os.rename(RG, RG + '.x'); c, s = rodar(r, '--planilha', P, '--gravar'); t('sem o registro de exclusão nada roda', c == 1 and 'LGPD' in s and foto(r) == g0, s); os.rename(RG + '.x', RG)

    # ── Troca atômica ──
    rr = nova_raiz('queda'); a0, m0 = foto(rr), open(rr + '/manifesto.json').read()
    with mock.patch.object(importar.os, 'replace', side_effect=OSError('disco cheio')):
        try: rodar(rr, '--planilha', P, '--gravar'); caiu = False
        except OSError: caiu = True
    t('queda no meio da troca devolve a versão antiga', caiu and foto(rr) == a0 and open(rr + '/manifesto.json').read() == m0)

    # ── CSV, XLS e números gravados como número ──
    cs = os.path.join(tmp, 'guia-3-trimestre-2026.csv')
    with open(cs, 'w', encoding='cp1252', newline='') as f: w = csv.writer(f, delimiter=';'); w.writerow(CAB); w.writerows([[x.strftime('%d/%m/%Y') if isinstance(x, dt.datetime) else x for x in l] for l in linhas])
    r2 = nova_raiz('csv'); c, s = rodar(r2, '--planilha', cs, '--gravar'); r3 = nova_raiz('ref'); registro('00000000050', '1003', '60'); rodar(r3, '--planilha', P, '--gravar'); rodar(r2, '--planilha', cs, '--gravar')
    t('CSV em Windows-1252 dá o mesmo resultado que o XLSX', c == 0 and foto(r2) == foto(r3), s)
    t('número lido como número recupera o zero', importar.numero(1777114045.0) == '01777114045' and importar.numero(2345678000199) == '02345678000199' and importar.numero('12.5a') is None)
    t('datas impossíveis são recusadas', importar.data('31/02/2027') is None and importar.data('1899-01-01') is None and importar.data('05/03/2027') == '2027-03-05')

    # ── Origem ──
    # Nomes e cabeçalhos copiados do portal em 28/12/2026, na planilha do 3º trimestre
    res = lambda *n: json.dumps({'result': {'resources': [{'name': x, 'created': f'2026-12-{i + 1:02d}', 'url': f'https://dados.turismo.gov.br/a{i}/guia-de-turismo.xlsx'} for i, x in enumerate(n)]}}).encode()
    com = lambda b: mock.patch.object(importar, 'pedir', return_value=b)
    with com(res('2015', 'Terceiro Trimestre 2026', 'Quarto Trimestre de 2025', 'Primeiro trimestre de 2024', 'Segundo Trimestre 2026')): t('escolhe o trimestre mais novo', importar.descobrir()[0] == '3T2026')
    with com(res('Quarto Trimestre 2024', 'Quarto Trimestre de 2024')): t('trimestre reenviado: vale o último', '/a1/' in importar.descobrir()[1])
    with com(res('Terceiro Trimestre 2026').replace(b'dados.turismo.gov.br/a', b'outro.site/a')):
        try: importar.descobrir(); x = False
        except SystemExit as e: x = 'fora do portal' in str(e)
    t('endereço fora do portal é recusado', x)
    pf = ['Atividade Turística', 'Situação Cadastral', 'UF', 'Município', 'Nome Completo', 'Telefone Comercial', 'E-mail Comercial', 'Website', 'Número do Certificado', 'Validade do Certificado', 'Idiomas', 'Município de Atuação', 'Categoria(s)', 'Segmento(s)', 'Guia Motorista']
    pj = ['Atividade Turística', 'Situação Cadastral', 'Situação da Atividade', 'Situação Trâmite', 'UF', 'Município', 'Nome do Responsável', 'E-mail Institucional', *pf[5:]]
    faltam = [k for cab in (pf, pj) for k, (o, _) in importar.COLUNAS.items() if k not in importar.achar_colunas(cab)]
    t('cabeçalhos reais das abas PF e PJ são reconhecidos', not faltam and importar.achar_colunas(pf)['cidade'] == 3 and importar.achar_colunas(pj)['nome'] == 6, faltam)
    with com(res('Terceiro Trimestre 2026')): c, s = rodar(r3, '--baixar'); t('sem trimestre novo, avisa e sai', c == 3 and 'Sem novidade' in s, s)
    t('nenhuma planilha fica para trás', not [x for x in os.listdir(tempfile.gettempdir()) if x.startswith('cadastur-')])
finally: shutil.rmtree(tmp, ignore_errors=True)
print(f'\n{total - falhas} de {total} passaram'); sys.exit(bool(falhas))
