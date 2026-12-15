# -*- coding: utf-8 -*-
import re,glob,os,html,json,collections,urllib.parse,sys
R='/home/claude/newtrekko/'; P={}; ERR=collections.defaultdict(list)
for f in glob.glob(R+'**/*.html',recursive=True): P[f[len(R):]]=open(f,encoding='utf-8').read()
def resolve(u):
    p=urllib.parse.unquote(u.split('#')[0].split('?')[0])
    if p=='/': return 'index.html',200
    q=p.strip('/'); full=R+q
    if p.endswith('/'): return (q+'/index.html',200) if os.path.isfile(full+'/index.html') else (None,404)
    if os.path.isfile(full): return q,200
    if os.path.isfile(full+'.html'): return q+'.html',200
    if os.path.isfile(full+'/index.html'): return q+'/index.html',301
    return None,404
ids={f:set(re.findall(r'\bid="([^"]+)"',s)) for f,s in P.items()}
sm=re.findall(r'<loc>https://www\.trekko\.com\.br([^<]*)</loc>',open(R+'sitemap.xml').read()); tit=collections.defaultdict(list); dsc=collections.defaultdict(list)
for f,s in P.items():
    stub=len(s)<1500; noi=bool(re.search(r'<meta[^>]+name="robots"[^>]+noindex',s)); b=s[s.find('<body'):]
    if not stub:
        n=len(re.findall(r'<h1\b',b)); app='id="root"' in b
        if n!=1 and not app and 'redefinir' not in f: ERR['h1!=1'].append((f,n))
        if 'redefinir' not in f and (b.count('class="tkh"')!=1 or b.count('class="tkf"')!=1): ERR['cabeçalho/rodapé'].append(f)
        t=re.findall(r'<title>(.*?)</title>',s,re.S)
        if len(t)!=1: ERR['title'].append((f,len(t)))
        d=re.findall(r'<meta name="description" content="([^"]*)"',s)
        if len(d)!=1: ERR['description'].append((f,len(d)))
        if not noi and f!='404.html':
            tit[t[0].strip()].append(f); dsc[d[0] if d else ''].append(f); c=re.findall(r'<link rel="canonical" href="([^"]+)"',s); u='https://www.trekko.com.br/'+('' if f=='index.html' else f[:-10] if f.endswith('/index.html') else f[:-5])
            if c!=[u]: ERR['canonical'].append((f,c))
        if not re.search(r'<html[^>]+lang="pt-BR"',s): ERR['lang'].append(f)
        if 'name="viewport"' not in s: ERR['viewport'].append(f)
        for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>',s,re.S):
            try: json.loads(x)
            except Exception as e: ERR['json-ld'].append((f,str(e)[:60]))
        ad='pagead2.googlesyndication.com/pagead/js/adsbygoogle.js' in s
        if ad and noi: ERR['anúncio em noindex'].append(f)
        ERR['_com anúncio' if ad else '_sem anúncio'].append(f)
        for p in ('15803d','166534','thumb.wikimedia','Trekko Store','fonts.googleapis','trekko-menu-v','c1209a','<!--'):
            if p in re.sub(r'<!--/?email_off-->','',s): ERR['sobra '+p].append(f)
    for h in re.findall(r'<a\b[^>]*?\shref="([^"]*)"',b):
        h=html.unescape(h)
        if h.startswith(('http','mailto:','tel:','javascript')) or not h: continue
        if h.startswith('#'):
            if len(h)>1 and h[1:] not in ids[f] and h!='#preferencias-cookies': ERR['âncora'].append((f,h))
            continue
        if not h.startswith('/'): ERR['link relativo'].append((f,h)); continue
        g,c=resolve(h)
        if c==404: ERR['link quebrado'].append((f,h))
        elif c==301: ERR['link com redirecionamento'].append((f,h))
        elif '#' in h and h.split('#')[1] and h.split('#')[1] not in ids.get(g,set()): ERR['âncora de outra página'].append((f,h))
        elif g and len(P.get(g,'x'*2000))<1500: ERR['link para página que só redireciona'].append((f,h))
    for im in re.findall(r'<img\b[^>]*>',b):
        src=re.search(r'\ssrc="([^"]*)"',im)
        if src and src.group(1).startswith('/') and resolve(src.group(1))[1]!=200: ERR['imagem quebrada'].append((f,src.group(1)))
        for x in re.findall(r'(/images/[^\s,"]+) \d+w',im):
            if resolve(x)[1]!=200: ERR['srcset quebrado'].append((f,x))
        if ' alt=' not in im: ERR['img sem alt'].append((f,im[:90]))
    for x in re.findall(r"url\(['\"]?(/[^)'\"]+)",s):
        if resolve(x)[1]!=200: ERR['fundo quebrado'].append((f,x))
    for x in re.findall(r'<(?:script|link)\b[^>]*(?:src|href)="(/[^"]+)"',s):
        if resolve(x)[1]==404: ERR['arquivo quebrado'].append((f,x))
    for x in re.findall(r'(?:og:image"|twitter:image") content="https://www\.trekko\.com\.br(/[^"]+)"',s):
        if resolve(x)[1]!=200: ERR['og:image quebrada'].append((f,x))
for k,v in tit.items():
    if len(v)>1: ERR['title repetido'].append((k,v))
for k,v in dsc.items():
    if len(v)>1: ERR['description repetida'].append((k[:60],v))
for u in sm:
    g,c=resolve(u)
    if c!=200: ERR['sitemap'].append(u)
    elif re.search(r'<meta[^>]+name="robots"[^>]+noindex',P[g]) or len(P[g])<1500: ERR['sitemap noindex'].append(u)
smf={resolve(u)[0] for u in sm}; ERR['indexável fora do mapa']=[f for f,s in P.items() if len(s)>1500 and f not in smf and not re.search(r'<meta[^>]+name="robots"[^>]+noindex',s)]
inl=collections.Counter()
for f,s in P.items():
    for h in set(re.findall(r'<a\b[^>]*?\shref="(/[^"]*)"',s[s.find('<body'):])): 
        g,c=resolve(html.unescape(h)); 
        if g and g!=f: inl[g]+=1
ERR['órfãs no mapa']=[f for f in smf if inl[f]==0]
print('páginas',len(P),'| no mapa',len(sm))
for k in sorted(ERR):
    v=ERR[k]
    if k.startswith('_'): print(k,len(v)); continue
    if v: print(f'## {k}: {len(v)}'); [print('   ',x) for x in (v if len(v)<14 else v[:12]+['...'])]
