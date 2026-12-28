#!/usr/bin/env python3
"""Importa a base aberta de guias de turismo (Cadastur, Ministério do Turismo) para dados/cadastur/.

    importar.py --baixar [--gravar]                      descobre a planilha mais nova no portal e importa
    importar.py --planilha X.xlsx --competencia 3T2026   importa um arquivo já baixado (.csv, .xls ou .xlsx)
    importar.py --so-supressao --gravar                  só retira quem entrou no registro de exclusão (até 5 por vez, ou --max)
    importar.py --desfazer                               volta para a versão anterior, já sem os excluídos

Sem --gravar, faz tudo menos trocar os arquivos e mostra as contas. Códigos de saída: 0 certo, 3 sem novidade, 1 barrado.
Passos: origem, preparação, validação, reconciliação, supressão, troca atômica, registro. Cada um só começa se o anterior passou.

LGPD: a planilha oficial traz CPF, nascimento e documento. Só as colunas de COLUNAS são lidas; a planilha fica numa pasta
temporária fechada e é apagada no fim. Nada roda sem o registro de supressão (ver lgpd.py).
"""
import argparse, csv, datetime as dt, hashlib, json, os, re, shutil, sys, tempfile, unicodedata, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lgpd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'dados', 'cadastur'))
PORTAL = 'https://dados.turismo.gov.br'
CONJUNTO = '04c5fd1e-8816-42fb-b618-73287850829b'  # Prestadores de serviços turísticos - Guia de Turismo
ORDINAIS = {'primeiro': '1', 'segundo': '2', 'terceiro': '3', 'quarto': '4'}
UFS = set('AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO'.split())
# Colunas permitidas. Qualquer outra é ignorada sem ser guardada.
COLUNAS = {
    'numero': (True, ['numero do certificado', 'numero do cadastur', 'certificado']),
    'situacao': (True, ['situacao cadastral', 'situacao']),
    'uf': (True, ['uf', 'sigla uf']),
    'cidade': (True, ['municipio', 'cidade']),
    'nome': (True, ['nome completo', 'nome do responsavel', 'nome fantasia', 'nome', 'razao social']),
    'validade': (True, ['validade do certificado', 'data de validade', 'validade']),
    'categorias': (True, ['categoria', 'categorias']),
    'segmentos': (False, ['segmento', 'segmentos', 'segmento turistico']),
    'motorista': (False, ['guia motorista', 'motorista']),
}
BITS = [('regional', 1), ('nacional', 2), ('atrativo natural', 4), ('atrativos naturais', 4), ('internacional', 8), ('atrativo cultural', 16), ('atrativos culturais', 16)]
MAX_BYTES = 200 * 1024 * 1024


class Barrado(SystemExit):
    def __init__(self, texto): super().__init__('BARRADO: ' + texto)


def norm(x): return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]', ' ', unicodedata.normalize('NFKD', str(x or '')).encode('ascii', 'ignore').decode().lower())).strip()
def limpo(x): return re.sub(r'\s+', ' ', str(x if x is not None else '')).strip()
def sha(b): return hashlib.sha256(b).hexdigest()
def compacto(d): return json.dumps(d, ensure_ascii=False, separators=(',', ':'))


# ── Origem ───────────────────────────────────────────────────────────────────
def pedir(url):
    # Quem roda não se identifica: basta saber que é um programa
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'importador-dados-abertos/1.0'}), timeout=120) as r:
        b = r.read(MAX_BYTES + 1)
        if len(b) > MAX_BYTES: raise Barrado('arquivo maior que o esperado.')
        return b


def trimestre(texto):
    for palavra, n in ORDINAIS.items(): texto = re.sub(palavra, n, texto, flags=re.I)
    m = re.search(r'(?<!\d)([1-4])\s*[ºo°]?\s*(?:t|trim|trimestre)\s*(?:de\s*)?(20\d\d)(?!\d)', re.sub(r'[-_./]+', ' ', texto.lower()))
    return f'{m[1]}T{m[2]}' if m else None


def ordem(c): return (int(c[2:]), int(c[0])) if c else (0, 0)


def descobrir():
    recursos = json.loads(pedir(f'{PORTAL}/api/3/action/package_show?id={CONJUNTO}'))['result'].get('resources', [])
    # Os nomes seguem "Terceiro Trimestre 2026", e o arquivo é sempre "guia-de-turismo.xlsx": quem diz o trimestre é o nome.
    # Já houve dois envios do mesmo trimestre; vale o publicado por último.
    achados = [(ordem(c), r.get('created') or '', c, r['url']) for r in recursos
               if (c := trimestre(f"{r.get('name') or ''}")) and re.search(r'\.(csv|xlsx?)(\?|$)', r.get('url') or '', re.I)]
    if not achados: raise Barrado('o portal não trouxe nenhuma planilha trimestral de guias. O nome dos arquivos pode ter mudado.')
    _, em, c, url = max(achados)
    if urllib.parse.urlparse(url).hostname != urllib.parse.urlparse(PORTAL).hostname: raise Barrado('a planilha aponta para fora do portal oficial.')
    return c, url, em


# ── Preparação ───────────────────────────────────────────────────────────────
def folhas(caminho):
    """Devolve (nome da aba, linhas). Números chegam como texto sempre que o arquivo permite."""
    ext = os.path.splitext(caminho)[1].lower()
    if ext == '.csv':
        b = open(caminho, 'rb').read()
        try: t = b.decode('utf-8-sig')
        except UnicodeDecodeError: t = b.decode('cp1252')
        sep = max(';,\t|', key=t.split('\n', 1)[0].count)
        yield 'csv', csv.reader(t.splitlines(), delimiter=sep)
    elif ext == '.xlsx':
        import openpyxl
        w = openpyxl.load_workbook(caminho, read_only=True, data_only=True)
        for a in w.worksheets: yield a.title, a.iter_rows(values_only=True)
        w.close()
    elif ext == '.xls':
        import xlrd
        w = xlrd.open_workbook(caminho)
        for a in w.sheets(): yield a.name, ([xlrd.xldate_as_datetime(c.value, w.datemode) if c.ctype == 3 else c.value for c in a.row(i)] for i in range(a.nrows))
    else: raise Barrado(f'formato {ext or "desconhecido"} não é aceito. Use CSV, XLS ou XLSX.')


def achar_colunas(linha):
    cab, pos = [norm(str(c or '').replace('(s)', '')) for c in linha], {}
    for campo, (_, nomes) in COLUNAS.items():
        for n in nomes:
            if cab.count(n) == 1: pos[campo] = cab.index(n); break
    return pos


def data(v):
    if isinstance(v, dt.datetime): d = v.date()
    elif isinstance(v, dt.date): d = v
    else:
        t = limpo(v); d = None
        for f, r in ((r'(\d{4})-(\d\d)-(\d\d)', (1, 2, 3)), (r'(\d\d?)/(\d\d?)/(\d{4})', (3, 2, 1))):
            m = re.match(f, t)
            if m:
                try: d = dt.date(*(int(m[i]) for i in r))
                except ValueError: return None
        if not d: return None
    return d.isoformat() if 2000 <= d.year <= dt.date.today().year + 10 else None


def numero(v):
    if isinstance(v, float):
        if not v.is_integer(): return None
        v = int(v)
    n = re.sub(r'\D', '', limpo(v))
    if not 5 <= len(n) <= 14: return None
    # O portal às vezes grava como número e perde o zero: CPF-base tem 11 dígitos, CNPJ-base tem 14
    return n.zfill(11) if len(n) <= 11 else n.zfill(14)


def ler(caminho):
    linhas, c = [], dict(lidas=0, numero_invalido=0, uf_invalida=0, validade_invalida=0)
    abas = 0
    for nome, it in folhas(caminho):
        pos, brancas = None, 0
        for l in it:
            if pos is None:
                p = achar_colunas(l)
                if 'numero' in p:
                    falta = [k for k, (o, _) in COLUNAS.items() if o and k not in p]
                    if falta: raise Barrado(f'a aba "{nome}" mudou de formato. Colunas não encontradas: {", ".join(falta)}.')
                    pos = p; abas += 1
                elif brancas > 20: break
                brancas += 1
                continue
            v = {k: l[i] if i < len(l) else None for k, i in pos.items()}
            if not any(limpo(x) for x in v.values()): continue
            c['lidas'] += 1
            n, uf, val = numero(v['numero']), limpo(v['uf']).upper(), data(v['validade'])
            if not n: c['numero_invalido'] += 1; continue
            if uf not in UFS: c['uf_invalida'] += 1; continue
            if not val: c['validade_invalida'] += 1; continue
            cat, nat = norm(v['categorias']), 0
            for t, b in BITS:
                if t in cat: nat |= b
            linhas.append(dict(n=n, nome=limpo(v['nome']), uf=uf, cidade=limpo(v['cidade']), val=val, bits=nat, mot=int(norm(v.get('motorista')) in ('sim', 's', '1', 'true')), sit=norm(v['situacao'])))
    if not abas: raise Barrado('nenhuma aba tem a coluna do número do certificado. O formato da planilha mudou.')
    return linhas, c


# ── Base atual ───────────────────────────────────────────────────────────────
def carregar(raiz):
    base = {}
    pasta = os.path.join(raiz, 'guias')
    for f in sorted(os.listdir(pasta)) if os.path.isdir(pasta) else []:
        with open(os.path.join(pasta, f), encoding='utf-8') as a:
            for r in json.load(a):
                k = lgpd.so_cert(r[1])
                # A base antiga tem gente repetida, com e sem o zero inicial: fica o registro de validade mais longa
                if k in base and base[k]['val'] >= r[3]: continue
                base[k] = dict(n=r[1], nome=r[0], uf=f[:2].upper(), cidade=r[2], val=r[3], bits=r[4], mot=r[5], ver=r[6], aus=r[7] if len(r) > 7 else '')
    return base


def linha(g): return [g['nome'], g['n'], g['cidade'], g['val'], g['bits'], g['mot'], g['ver']] + ([g['aus']] if g['aus'] else [])


def reconciliar(base, novas, competencia, primeira):
    """Atualiza quem foi encontrado, acrescenta quem é novo e marca quem não apareceu. Não apaga ninguém."""
    c = dict(repetidos=0, encontrados=0, atualizados=0, novos=0, ausentes_novos=0, nome_divergente=0, irregulares=0, revisar=[])
    vistos, por = {}, {}
    for l in novas: por.setdefault(lgpd.so_cert(l['n']), []).append(l)
    saida = {k: dict(v) for k, v in base.items()}
    for k, ls in por.items():
        if len({compacto(x) for x in ls}) > 1: c['repetidos'] += 1; c['revisar'].append('repetido'); vistos[k] = 1; continue
        l = ls[0]; vistos[k] = 1
        a = saida.get(k)
        if l['sit'] not in ('regular', 'ativo', 'ativa'):
            # Situação declarada pelo órgão: aparece no registro da pessoa. Quem não estava na base não entra
            c['irregulares'] += 1
            if a: a['aus'] = l['sit'] or 'sem situação informada'
            continue
        if not a: c['novos'] += 1; saida[k] = dict(n=l['n'], nome=l['nome'], uf=l['uf'], cidade=l['cidade'], val=l['val'], bits=l['bits'], mot=l['mot'], ver=0, aus=''); continue
        c['encontrados'] += 1
        if not set(norm(a['nome']).split()) & set(norm(l['nome']).split()): c['nome_divergente'] += 1; c['revisar'].append('nome'); continue
        # O número oficial recupera o zero à esquerda; a validade nunca anda para trás; "verificado" não vem da planilha
        novo = {**a, 'n': l['n'], 'nome': l['nome'], 'uf': l['uf'], 'cidade': l['cidade'], 'val': max(a['val'], l['val']), 'bits': l['bits'], 'mot': l['mot'], 'aus': ''}
        if novo != a: c['atualizados'] += 1; saida[k] = novo
    for k, a in saida.items():
        if k in base and k not in vistos and not a['aus']:
            a['aus'] = competencia; c['ausentes_novos'] += 1
    # Na primeira carga a marca de ausência ainda não existia: conta só quem estava com a validade em dia
    if primeira: c['ausentes_novos'] = sum(1 for k, a in saida.items() if k in base and k not in vistos and a['val'] >= dt.date.today().isoformat())
    return saida, c


def suprimir(reg, saida):
    fora = [k for k, g in saida.items() if reg.escopo(g['n']) == 'total']
    for k in fora: del saida[k]
    return len(fora)


# ── Validação ────────────────────────────────────────────────────────────────
def validar(medidas, regras, excecoes):
    linhas, ruins = [], []
    for k, v in medidas.items():
        r = regras[k]; ok = v >= r['limite'] if r['sentido'] == 'min' else v <= r['limite']
        exc = excecoes.get(k) if not ok and r['excecao'] else None
        linhas.append(dict(regra=k, valor=round(v, 5), limite=r['limite'], resultado='passou' if ok else 'exceção' if exc else 'barrou', **({'motivo': exc} if exc else {})))
        if not ok and not exc: ruins.append(f'{k} = {round(v, 4)} (limite {r["limite"]}{"" if r["excecao"] else ", sem exceção"})')
    return linhas, ruins


def expostos(textos): return sum(len(re.findall(r'[\w.+-]+@[\w-]+\.\w|\(\d{2}\)\s?9?\d{4}-?\d{4}', t)) for t in textos)


# ── Publicação ───────────────────────────────────────────────────────────────
def arquivos(saida):
    ufs = {}
    for g in saida.values(): ufs.setdefault(g['uf'].lower(), []).append(linha(g))
    return {f'{u}.json': compacto(sorted(l, key=lambda r: (r[0], r[1]))) for u, l in sorted(ufs.items())}


def trocar(raiz, arqs, manifesto):
    """Grava ao lado e troca as pastas de uma vez. Se algo falhar no meio, a versão antiga volta."""
    novo, atual, ant = (os.path.join(raiz, n) for n in ('.guias-novo', 'guias', '.guias-anterior'))
    shutil.rmtree(novo, ignore_errors=True); os.makedirs(novo)
    for n, t in arqs.items():
        with open(os.path.join(novo, n), 'w', encoding='utf-8') as f: f.write(t); f.flush(); os.fsync(f.fileno())
    mp, mant = os.path.join(raiz, 'manifesto.json'), os.path.join(raiz, '.manifesto-anterior.json')
    with open(mp + '.novo', 'w', encoding='utf-8') as f: json.dump(manifesto, f, ensure_ascii=False, indent=1); f.write('\n')
    shutil.rmtree(ant, ignore_errors=True)
    if os.path.exists(mp): shutil.copy2(mp, mant)
    if os.path.isdir(atual): os.rename(atual, ant)
    try:
        os.rename(novo, atual); os.replace(mp + '.novo', mp)
    except BaseException:
        if os.path.isdir(ant):
            shutil.rmtree(atual, ignore_errors=True); os.rename(ant, atual)
        if os.path.exists(mant): shutil.copy2(mant, mp)
        raise


def por_estado(arqs): return {n[:2].upper(): len(json.loads(t)) for n, t in arqs.items()}


def desfazer(raiz, reg):
    ant = os.path.join(raiz, '.guias-anterior')
    if not os.path.isdir(ant): raise Barrado('não há versão anterior nesta máquina. Use o Git: git log -- dados/cadastur, restaure a pasta e rode --so-supressao --gravar.')
    tmp = tempfile.mkdtemp()
    try:
        os.rename(ant, os.path.join(tmp, 'guias')); base = carregar(tmp); n = suprimir(reg, base)
        with open(os.path.join(raiz, '.manifesto-anterior.json'), encoding='utf-8') as f: m = json.load(f)
        arqs = arquivos(base); m.update(registros=len(base), porEstado=por_estado(arqs), sha256=sha(''.join(arqs.values()).encode()))
        trocar(raiz, arqs, m)
    finally: shutil.rmtree(tmp, ignore_errors=True)
    print(f'Versão anterior de volta: {len(base)} registros. {n} excluído(s) por pedido continuam fora.')


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--baixar', action='store_true'); a.add_argument('--planilha'); a.add_argument('--competencia')
    a.add_argument('--so-supressao', action='store_true'); a.add_argument('--max', type=int, default=5, help='com --so-supressao, para se for sair mais gente que isto de uma vez'); a.add_argument('--desfazer', action='store_true'); a.add_argument('--gravar', action='store_true')
    a.add_argument('--excecao', action='append', default=[], metavar='REGRA=MOTIVO', help='aceita uma regra estourada, com o motivo registrado')
    a.add_argument('--registro'); a.add_argument('--chave'); a.add_argument('--completo', action='store_true'); a.add_argument('--raiz', default=RAIZ); a.add_argument('--resumo', help='grava o resumo em Markdown neste arquivo')
    o = a.parse_args()
    if sum(map(bool, (o.baixar, o.planilha, o.so_supressao, o.desfazer))) != 1: a.error('escolha uma opção: --baixar, --planilha, --so-supressao ou --desfazer')
    reg = lgpd.Registro(o.registro, o.chave, o.completo)  # para aqui se o registro não estiver disponível
    print(reg.resumo())
    if o.desfazer: return desfazer(o.raiz, reg)
    hoje = dt.date.today().isoformat()
    with open(os.path.join(o.raiz, 'manifesto.json'), encoding='utf-8') as f: man = json.load(f)
    with open(os.path.join(o.raiz, 'limites.json'), encoding='utf-8') as f: regras = json.load(f)['regras']
    exc = dict(x.split('=', 1) for x in o.excecao)
    for k, v in exc.items():
        if k not in regras or not regras[k]['excecao'] or len(v.strip()) < 10: a.error(f'exceção inválida para {k}: só regras que aceitam exceção, com motivo de pelo menos 10 letras')
    base = carregar(o.raiz)

    if o.so_supressao:
        antes = len(base); n = suprimir(reg, base); arqs = arquivos(base)
        print(f'{n} registro(s) a retirar por pedido de exclusão.')
        if not n: sys.exit(3)
        if n > o.max: raise Barrado(f'sairiam {n} registros de uma vez (limite {o.max}). Confira o registro de exclusão. Se estiver certo, rode com --max {n}.')
        if o.gravar:
            trocar(o.raiz, arqs, {**man, 'registros': len(base), 'porEstado': por_estado(arqs), 'sha256': sha(''.join(arqs.values()).encode()), 'publicadoEm': hoje})
            # Relê o que foi gravado: só os excluídos podem ter saído
            if carregar(o.raiz) != base or lgpd.achados_no_site(reg, o.raiz): raise Barrado('a base gravada não é a esperada. Rode com --desfazer.')
            print(f'Gravado: {antes} -> {len(base)} registros.')
        return

    tmp = tempfile.mkdtemp(prefix='cadastur-')
    try:
        comp, url = o.competencia, None
        if o.baixar:
            comp, url, _ = descobrir()
            if man.get('competencia') and ordem(comp) <= ordem(man['competencia']) and not suprimir(reg, dict(base)):
                print(f'Sem novidade: o portal está em {comp} e a base do Trekko já é {man["competencia"]}.'); sys.exit(3)
            o.planilha = os.path.join(tmp, 'planilha' + os.path.splitext(urllib.parse.urlparse(url).path)[1])
            with open(o.planilha, 'wb') as f: f.write(pedir(url))
        comp = comp or trimestre(os.path.basename(o.planilha))
        if not comp or not re.fullmatch(r'[1-4]T20\d\d', comp): a.error('informe --competencia, por exemplo 3T2026')
        if ordem(comp) < ordem(man.get('competencia')): raise Barrado(f'a planilha é de {comp}, mais antiga que a base atual ({man["competencia"]}).')
        with open(o.planilha, 'rb') as f: origem = sha(f.read())
        novas, cont = ler(o.planilha)
    finally: shutil.rmtree(tmp, ignore_errors=True)

    anterior = man.get('origem') or {}
    saida, rec = reconciliar(base, novas, comp, primeira=not anterior)
    antes_sup = len(saida); fora = suprimir(reg, saida); arqs = arquivos(saida); lidas = max(cont['lidas'], 1)
    achado = sum(1 for g in saida.values() if reg.escopo(g['n']) == 'total')
    if achado: raise Barrado('sobrou alguém do registro de exclusão. Nada foi gravado.')
    medidas = {
        'linhas_minimas': cont['lidas'],
        **({'variacao_linhas': abs(cont['lidas'] - anterior['linhas']) / anterior['linhas']} if anterior.get('linhas') else {}),
        'numero_invalido': cont['numero_invalido'] / lidas, 'numero_repetido': rec['repetidos'] / lidas, 'uf_invalida': cont['uf_invalida'] / lidas, 'validade_invalida': cont['validade_invalida'] / lidas,
        'nome_divergente': rec['nome_divergente'] / max(rec['encontrados'], 1), 'novos': rec['novos'] / max(len(base), 1), 'ausentes_novos': rec['ausentes_novos'] / max(len(base), 1),
        'perdidos': len(base) - (antes_sup - rec['novos']), 'contatos_expostos': expostos(arqs.values()),
    }
    tabela, ruins = validar(medidas, regras, exc)
    contas = dict(linhas=cont['lidas'], encontrados=rec['encontrados'], atualizados=rec['atualizados'], novos=rec['novos'], naoLocalizados=sum(1 for g in saida.values() if g['aus']), irregulares=rec['irregulares'],
                  revisaoManual=len(rec['revisar']), suprimidos=fora, antes=len(base), depois=len(saida))
    md = [f'## Carga do Cadastur {comp}', '', *(f'- {k}: {v:,}'.replace(',', '.') for k, v in contas.items()), '', '| Regra | Valor | Limite | Resultado |', '|---|---:|---:|---|', *(f"| {t['regra']} | {t['valor']} | {t['limite']} | {t['resultado']} |" for t in tabela)]
    print('\n'.join(md))
    if o.resumo:
        with open(o.resumo, 'a', encoding='utf-8') as f: f.write('\n'.join(md) + '\n')
    if ruins: raise Barrado('; '.join(ruins) + '. Nada foi gravado.')
    h = sha(''.join(arqs.values()).encode())
    if h == man.get('sha256') and man.get('competencia') == comp: print('Sem mudança: a base já está assim.'); sys.exit(3)
    if not o.gravar: print('\nConferência terminada. Nada gravado (use --gravar).'); return
    trocar(o.raiz, arqs, {**{k: v for k, v in man.items() if k != 'competenciaNota'}, 'versao': man.get('versao', 1) + 1, 'competencia': comp, 'ultimaImportacao': hoje, 'publicadoEm': hoje, 'registros': len(saida), 'porEstado': por_estado(arqs), 'sha256': h,
                         'origem': {'url': url, 'sha256': origem, 'linhas': cont['lidas']}, 'contas': contas, 'validacao': tabela})
    print('\nGravado em dados/cadastur/.')


if __name__ == '__main__': main()
