#!/usr/bin/env python3
"""Extrai o conteúdo do site publicado (branch gh-pages) para as fontes editáveis em conteudo/ e dados/.

Rodou uma vez, em 28/12/2026, sobre o commit be3c1fad da gh-pages. Fica no repositório como registro de
rastreabilidade: mostra de onde veio cada campo. NÃO rode de novo sobre conteúdo já editado, porque ele sobrescreve.

    python3 ferramentas/migracao/extrair.py <clone da gh-pages> <destino>
"""
import glob, json, os, re, shutil, sys
from urllib.parse import unquote
import yaml
from bs4 import BeautifulSoup, NavigableString
from markdownify import MarkdownConverter

RAIZ, DEST = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
VERSAO = 'be3c1fad2197cd410a625ff7cd691dcddaccf24b'


class Conversor(MarkdownConverter):
    """HTML do site -> Markdown. Fotos viram [[foto:id]], âncoras usadas por links são preservadas."""
    def convert_figure(self, el, text, *a, **k):
        f = el.get('data-foto')
        return f'\n\n[[foto:{f}]]\n\n' if f else text

    def convert_hN(self, n, el, text, *a, **k):
        t = ' '.join(text.split())
        if not t: return ''
        i = el.get('id')
        anc = f' {{#{i}}}' if i and not re.search(r'(-h2|-heading)$', i) else ''
        return f"\n\n{'#' * n} {t}{anc}\n\n"


def md(html):
    s = html if not isinstance(html, str) else BeautifulSoup(html, 'lxml')
    t = Conversor(heading_style='ATX', bullets='-', strong_em_symbol='*', escape_underscores=False, escape_asterisks=False,
                  table_infer_header=True).convert_soup(s)
    t = re.sub(r'[ \t]+\n', '\n', t)
    t = re.sub(r'\n{3,}', '\n\n', t).strip()
    return t + '\n' if t else ''


def ler(p):
    h = open(os.path.join(RAIZ, p), encoding='utf-8').read()
    h = re.sub(r'<!--/?email_off-->', '', h)
    return BeautifulSoup(h, 'lxml')


def txt(e): return ' '.join(e.get_text(' ', strip=True).split()).replace(' .', '.').replace(' ,', ',') if e else ''
def seo(s):
    d = s.find('meta', attrs={'name': 'description'})
    return {'titulo': re.sub(r'\s*\|\s*Trekko\s*$', '', txt(s.title)), 'descricao': d['content'].strip() if d else ''}


def gravar(p, meta, corpo):
    p = os.path.join(DEST, p); os.makedirs(os.path.dirname(p), exist_ok=True)
    y = yaml.safe_dump({k: v for k, v in meta.items() if v not in (None, '', [], {})}, allow_unicode=True, sort_keys=False, width=1000)
    open(p, 'w', encoding='utf-8').write(f'---\n{y}---\n\n{corpo}')


def gravar_json(p, d):
    p = os.path.join(DEST, p); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=1) + '\n')


def slug_de(a): return a['href'].strip('/').split('/')[-1]


MES = dict(jan='01', fev='02', mar='03', abr='04', mai='05', jun='06', jul='07', ago='08', set='09', out='10', nov='11', dez='12')
def data_br(t):
    m = re.search(r'(\d{1,2}) (\w{3})\w* (\d{4})', t)
    return f'{m[3]}-{MES[m[2].lower()]}-{int(m[1]):02d}' if m else None


# ---------------------------------------------------------------- fotos
def fotos():
    base = json.load(open(os.path.join(RAIZ, '..', 'gerador', 'dados', 'manifest.json'), encoding='utf-8'))
    from PIL import Image
    info = {}
    for g in ('photos', 'gallery'):
        for x in base.get(g) or []:
            if isinstance(x, dict) and 'id' in x: info[x['id']] = x
    out = {}
    for f in glob.glob(os.path.join(RAIZ, 'images/fotos/*.webp')):
        m = re.fullmatch(r'(.+)-(\d+)\.webp', os.path.basename(f))
        if m: out.setdefault(m[1], {'larguras': []})['larguras'].append(int(m[2]))
    # legenda e crédito: vale o que está publicado; o manifesto completa
    pub = {}
    for f in glob.glob(os.path.join(RAIZ, '**/*.html'), recursive=True) + glob.glob(os.path.join(RAIZ, '*.html')):
        s = ler(os.path.relpath(f, RAIZ))
        for img in s.select('img[src*="/images/fotos/"]'):
            i = re.sub(r'-\d+\.webp$', '', os.path.basename(img['src']))
            if img.get('alt') and len(img['alt']) > len(pub.get(i, '')): pub[i] = img['alt'] if i not in info else pub.get(i, '')
    cred = ler('creditos-das-imagens/index.html')
    faltam = []
    for i, d in sorted(out.items()):
        d['larguras'].sort(); w = 960 if 960 in d['larguras'] else d['larguras'][-1]
        im = Image.open(os.path.join(RAIZ, f'images/fotos/{i}-{w}.webp')); d['largura'], d['altura'] = im.size
        x = info.get(i)
        if not x: faltam.append(i); d['legenda'] = pub.get(i, ''); continue
        d.update(legenda=x['caption'], autor=x['author'], licenca=x['license'], licencaUrl=x.get('licenseUrl') or None, fonte=x['source'])
    print('fotos:', len(out), 'sem manifesto:', faltam)
    return out


# ---------------------------------------------------------------- trilhas
def trilhas(ids):
    J = json.load(open(os.path.join(RAIZ, 'data/trails.json'), encoding='utf-8'))
    lista = ler('trilhas.html'); meses = {}
    for li in lista.select('#lista-trilhas > li'):
        meses[slug_de(li.find('a'))] = [int(m) for m in li.get('data-meses', '').split(',') if m]
    n = 0
    for t in J:
        sl = t['slug']; pub = t['status'] == 'published'
        meta = {'id': int(t['id']), 'nome': t['name'], 'situacao': 'publicado' if pub else 'rascunho', 'uf': t['uf'], 'cidade': t['city'],
                'regiao': t.get('region'), 'parque': t.get('park'), 'nivel': t['difficulty'], 'meses': meses.get(sl)}
        dados = {'distanciaKm': t.get('distanceKm'), 'desnivelM': t.get('elevationGain'), 'altitudeMaxM': t.get('maxAltitude'), 'duracao': t.get('estimatedTime'),
                 'tipo': t.get('trailType'), 'melhorEpoca': t.get('bestSeason'), 'entrada': t.get('entranceFee'), 'guiaObrigatorio': bool(t.get('guideRequired')),
                 'agua': t.get('waterPoints') or None, 'acampamento': t.get('campingPoints') or None, 'destaques': t.get('highlights') or None,
                 'lat': t.get('lat'), 'lng': t.get('lng'), 'wikiloc': t.get('wiklocUrl'), 'gpx': t.get('wiklocGpxUrl')}
        dados = {k: v for k, v in dados.items() if v is not None}
        for k in ('distanciaKm',):
            if k in dados: dados[k] = str(dados[k])
        if not pub:
            meta['motivoRascunho'] = 'Retirada em 08/12/2026: nenhuma fonte confirma o lugar.'
            meta['resumo'] = t.get('shortDescription'); meta['dados'] = dados
            gravar(f'conteudo/trilhas/{sl}.md', meta, t.get('description') or ''); continue
        s = ler(f'trilha/{sl}/index.html'); topo = s.select_one('.tkt-topo'); art = s.select_one('article.tkp-corpo')
        meta['nome'] = txt(topo.h1); meta['lugar'] = txt(topo.select_one('.tkt-lugar')); meta['resumo'] = txt(topo.select_one('.tkp-sub'))
        rev = txt(topo.select_one('.tkp-meta')); m = re.search(r'revisada em (\w+) de (\d{4})', rev)
        meta['revisado'] = f"{m[2]}-{MES[m[1][:3]]}" if m else None; meta['responsavel'] = 'Equipe Trekko'
        meta['seo'] = seo(s)
        meta['foto'] = s.select_one('main figure[data-foto]')['data-foto']
        meta['placa'] = [{'rotulo': txt(d.dt), 'valor': txt(d.dd)} for d in s.select('.tkt-placa dl > div')]
        meta['dados'] = dados
        ft = art.select_one('.tkt-fontes'); meta['fontes'] = [{'titulo': txt(a), 'url': a['href']} for a in ft.select('a')] if ft else []
        av = art.select_one('aside.tkp-autor')
        antes = next(h for h in art.find_all('h2') if txt(h) == 'Antes de sair'); ul = antes.find_next_sibling('ul')
        meta['confirmar'] = [md(str(li)).strip().lstrip('- ').strip() for li in ul.find_all('li', recursive=False)
                             if 'wikiloc' not in str(li).lower() and '/guias/' not in str(li)]
        for e in (ft, av, ul, antes):
            if e: e.decompose()
        for sec, k in (('perto', 'relacionadas'), ('leia', 'artigos')):
            b = s.select_one(f'section[aria-labelledby="{sec}"]'); meta[k] = [slug_de(a) for a in b.select('h3 a')] if b else []
        gravar(f'conteudo/trilhas/{sl}.md', meta, md(str(art))); n += 1
    print('trilhas:', n, 'publicadas de', len(J))


# ---------------------------------------------------------------- artigos
def artigos():
    J = json.load(open(os.path.join(RAIZ, 'data/blog.json'), encoding='utf-8')); n = 0
    for b in J:
        s = ler(f"blog/{b['slug']}/index.html"); art = s.select_one('article.tkp-corpo'); topo = s.select_one('.tkp-topo')
        sp = [txt(x) for x in topo.select('.tkp-meta span')]
        meta = {'id': int(b['id']), 'titulo': txt(topo.h1), 'subtitulo': txt(topo.select_one('.tkp-sub')), 'situacao': 'publicado' if b['status'] == 'published' else 'rascunho',
                'categoria': b['category'], 'autor': b.get('authorSlug') or 'equipe-trekko',
                'publicado': next((data_br(x) for x in sp if x.startswith('Publicado')), None), 'atualizado': next((data_br(x) for x in sp if x.startswith('Atualizado')), None),
                'resumo': b.get('excerpt'), 'seo': seo(s), 'tags': b.get('tags')}
        f = s.select_one('.tkp > figure[data-foto]'); meta['foto'] = f['data-foto'] if f else re.sub(r'-\d+\.webp$', '', os.path.basename(b['imageUrl'] or ''))
        for sec, k in (('fichas', 'trilhas'), ('leia', 'relacionados')):
            e = s.select_one(f'section[aria-labelledby="{sec}"]'); meta[k] = [slug_de(a) for a in e.select('h3 a')] if e else []
        gravar(f"conteudo/artigos/{b['slug']}.md", meta, md(str(art))); n += 1
    for c in ('trilhas-destinos', 'planejamento-seguranca', 'guias-praticos', 'equipamentos'):
        s = ler(f'blog/{c}/index.html'); m = s.main
        for e in m.select('nav, ul.tk-grade, script'): e.decompose()
        h = txt(m.h1); m.h1.decompose()
        gravar(f'conteudo/categorias/{c}.md', {'nome': h, 'seo': seo(s)}, md(str(m)))
    print('artigos:', n)


# ---------------------------------------------------------------- hubs, equipamentos, institucionais
LIXO = 'a.tkh-pular,select,button,[class*=filter],[class*=icon],script,style,svg,nav,header,footer,.breadcrumb,.tk-cf,form,.toc,.cta-final,.cta-section,.trekko-safety-notice,.sidebar,aside'

def faq_de(raiz):
    out = []
    for it in raiz.select('.faq-item, .faq-list details'):
        q = it.select_one('.faq-q, .faq-question, button, summary'); a = it.select_one('.faq-a, .faq-answer, .faq-body')
        if q:
            for e in q.select('.faq-icon'): e.decompose()
        if q and a: out.append({'pergunta': txt(q), 'resposta': md(str(a)).strip()})
    return out

def limpa(m):
    for e in m.select(LIXO):
        if not e.decomposed: e.decompose()
    for f in m.select('.faq-list, .faq-item'):
        if f.decomposed: continue
        f.decompose()
    for h in m.find_all(['h2', 'h3']):
        if re.match(r'(Perguntas frequentes|Dúvidas frequentes|FAQ)', txt(h), re.I): h.decompose()
    return m

def hubs():
    n = 0
    for p in sorted(glob.glob(os.path.join(RAIZ, 'trilhas/**/index.html'), recursive=True)):
        rel = os.path.relpath(p, RAIZ); s = ler(rel)
        if s.find('meta', attrs={'http-equiv': 'refresh'}) or not s.h1: continue
        hero = s.select_one('.hero'); b = s.body
        lead = next((txt(x) for x in hero.find_all('p') if len(txt(x)) > 30), '')
        av = s.select_one('.trekko-safety-notice p'); aviso = ''
        if av:
            aviso = md(str(av)).strip(); aviso = re.sub(r'^\*\*Aviso de segurança:\*\*\s*', '', aviso); aviso = re.sub(r'\s*O Trekko fornece informações de referência.*$', '', aviso, flags=re.S)
        tr = [{'slug': slug_de(c.select_one('a[href^="/trilha/"]')), 'texto': txt(c.select_one('.trail-desc'))} for c in s.select('article.trail-card')]
        faq = faq_de(b); hf = s.select_one('.hero [style*="fotos"], .hero img'); foto = None
        m = re.search(r'/images/fotos/([\w-]+?)-\d+\.webp', str(hero)) or re.search(r'\.hero[^}]*?/images/fotos/([\w-]+?)-\d+\.webp', open(p, encoding='utf-8').read(), re.S)
        if m: foto = m[1]
        tit = txt(s.find('h1')); hero.decompose()
        for c in b.select('.trails-grid, .filters-wrap, #no-results, article.trail-card, .no-results'): c.decompose()
        for h in b.find_all('h2'):
            if re.search(r'\(\d+\)\s*$', txt(h)): h.decompose()
        for h in b.find_all('h2'):
            if re.match(r'Explore? outras|Explorar por|Explore por', txt(h)): (h.find_parent('section') or h).decompose()
        for a in b.select('a.btn'): a.decompose()
        limpa(b)
        sl = os.path.dirname(os.path.relpath(p, os.path.join(RAIZ, 'trilhas')))
        gravar(f'conteudo/destinos/{sl.replace("/", "--")}.md', {'caminho': f'/trilhas/{sl}/', 'titulo': tit, 'seo': seo(s), 'chamada': lead, 'foto': foto, 'trilhas': tr, 'aviso': aviso, 'perguntas': faq}, md(str(b)))
        n += 1
    print('destinos:', n)

def equipamentos():
    E = json.load(open(os.path.join(RAIZ, 'data/equipamentos.json'), encoding='utf-8')); prods = {}
    for p in sorted(glob.glob(os.path.join(RAIZ, 'equipamentos/**/index.html'), recursive=True)):
        rel = os.path.relpath(p, RAIZ); s = ler(rel)
        if s.find('meta', attrs={'http-equiv': 'refresh'}) or rel == 'equipamentos/index.html': continue
        h1 = s.h1; t = txt(h1); cab = h1.find_parent(['section', 'div']); lead = next((txt(x) for x in cab.find_all('p') if len(txt(x)) > 30), '')
        sl = rel[len('equipamentos/'):-len('/index.html')]; ps = []
        for c in s.select('.product-card'):
            a = c.select_one('a[href*="amazon"]')
            ps.append({'nome': txt(c.select_one('.product-name')), 'selo': txt(c.select_one('.product-badge')), 'texto': txt(c.select_one('.product-desc')), 'url': a['href'] if a else None})
        if ps: prods[sl] = ps
        rl = [{'titulo': txt(a), 'url': a['href']} for h in s.select('aside h3, .sidebar h3') if 'relacionad' in txt(h).lower() for a in (h.find_next('ul') or h).select('a')]
        m = s.main or s.body; faq = faq_de(m)
        if h1 in m.descendants: h1.decompose()
        for g in m.select('.product-grid'):
            if g.decomposed: continue
            sec = g.find_parent('section'); (sec or g).decompose()
        for e in m.select('.shelf-note, .affil-tag'):
            if not e.decomposed: e.decompose()
        limpa(m)
        tipo = 'guia' if sl.startswith('guias/') else 'comparativo' if sl.startswith('comparativos/') else 'metodo' if sl == 'como-escolhemos' else 'categoria'
        rev = re.search(r'revisad[ao] em (\d{1,2}) de (\w+) de (\d{4})', str(s)); 
        gravar(f'conteudo/equipamentos/{sl.replace("/", "--")}.md', {'caminho': f'/equipamentos/{sl}/', 'tipo': tipo, 'titulo': t, 'seo': seo(s), 'chamada': lead, 'atualizado': '2026-12-15', 'relacionados': rl, 'perguntas': faq}, md(str(m)))
    gravar_json('dados/produtos.json', {'revisado': E['last_updated'], 'aviso': 'Cadastro editorial feito pelo administrador. Nenhum processo automático inclui produtos aqui.', 'porCategoria': prods})
    print('equipamentos:', {k: len(v) for k, v in prods.items()}, 'no json:', len(E['products']))

def institucionais():
    for p in ('aviso-de-responsabilidade', 'divulgacao-de-afiliados', 'politica-de-cookies', 'politica-de-guias', 'politica-editorial', 'privacidade', 'seguranca-em-trilhas', 'sobre', 'termos-de-uso', 'contato', 'guias/ativar-perfil', 'remocao-ou-atualizacao-de-dados', 'guias', 'equipamentos'):
        s = ler(p + '/index.html'); h1 = s.h1; t = txt(h1)
        cab = h1.find_parent(['section', 'div']) or h1.parent; lead = next((txt(x) for x in (cab.find_all('p') if cab else []) if len(txt(x)) > 25), '')
        m = s.main or s.body; faq = faq_de(m)
        for e in s.select('.page-header, .hero'): e.decompose()
        if not h1.decomposed: h1.decompose()
        limpa(m)
        gravar(f'conteudo/paginas/{p.replace("/", "--")}.md', {'caminho': f'/{p}/', 'titulo': t, 'seo': seo(s), 'chamada': lead, 'perguntas': faq}, md(str(m)))


if __name__ == '__main__':
    F = fotos(); gravar_json('dados/fotos.json', F)
    trilhas(F); artigos(); hubs(); equipamentos(); institucionais()
    gravar_json('dados/autores.json', [{'slug': 'equipe-trekko', 'nome': 'Equipe Trekko', 'papel': 'Redação Trekko', 'url': '/politica-editorial/'}])
