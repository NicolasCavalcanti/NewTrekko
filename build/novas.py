# -*- coding: utf-8 -*-
"""Páginas refeitas: início, trilhas, blog, artigos, guias, 404 e telas do app."""
import re,json,html,glob,os,collections
import artigos
from comum import *
HOJE='2026-12-15'; VER='c1215a'; ADS='<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-2482023752745520" crossorigin="anonymous"></script>'
ICONES='''<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" href="/favicon-48x48.png" type="image/png" sizes="48x48">
<link rel="icon" href="/android-chrome-192x192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="/apple-touch-icon.png" sizes="180x180">
<link rel="manifest" href="/site.webmanifest">'''
FONTES='<link rel="preload" href="/assets/fontes/inter-latin-v1.woff2" as="font" type="font/woff2" crossorigin>'
def pagina(titulo,desc,canon,corpo,menu=None,ld=None,ads=True,og=None,robots=None,extra='',classe='tkb',antes=''):
    h=f'''<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
{antes}<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="google-adsense-account" content="ca-pub-2482023752745520">
<script>window.TREKKO_CONFIG={{GA4_ID:'G-S816P190VN',GTM_ID:null,ADS_ID:'AW-355784943'}};</script>
<script src="/assets/trekko-consent-v3.js"></script>
{ADS+chr(10) if ads else ''}<title>{E(titulo)}</title>
<meta name="description" content="{E(desc)}">
{f'<meta name="robots" content="{robots}">'+chr(10) if robots else ''}{f'<link rel="canonical" href="{SITE}{canon}">'+chr(10) if canon else ''}<meta property="og:site_name" content="Trekko">
<meta property="og:locale" content="pt_BR">
<meta property="og:type" content="{'article' if ld and 'Article' in json.dumps(ld) else 'website'}">
<meta property="og:title" content="{E(titulo)}">
<meta property="og:description" content="{E(desc)}">
{f'<meta property="og:url" content="{SITE}{canon}">'+chr(10) if canon else ''}<meta property="og:image" content="{SITE}{og or '/images/og-trekko-dez2026.jpg'}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
{ICONES}
{FONTES}
{CSS}
{extra}<script defer src="/assets/trekko-analytics.js"></script>
{CONTA}
{''.join('<script type="application/ld+json">'+json.dumps(x,ensure_ascii=False,separators=(',',':'))+'</script>'+chr(10) for x in (ld or []))}</head>
<body class="{classe}">
{cabecalho(menu)}
{corpo}
{creditos_bloco(corpo)}
{RODAPE}
</body>
</html>
'''
    return re.sub(r'\n{2,}','\n',h)
# ---------- dados revisados das fichas
FICHA={}
faixa=lambda x:re.sub(r'(?<=\d)-(?=\d)',' a ',x).replace(' / ',' ou ')
for t in TRILHAS:
    s=rd(f"trilha/{t['slug']}/index.html"); d={html.unescape(a).strip():html.unescape(re.sub(r'<[^>]+>','',b)).strip() for a,b in re.findall(r'<span class="th-stat-label">(.*?)</span>(.*?)</div>',s,re.S)}
    FICHA[t['slug']]={k:faixa(d.get(n,'')) for k,n in (('dist','Distância'),('dur','Duração'),('ganho','Ganho de elevação'))}
def lugar(t): return t["city"]+" (RJ)" if t["city"]==UF[t["uf"]] else f'{t["city"]}, {UF[t["uf"]]}'
def cartao_trilha(t,tag='h3',attr='',texto=True,sizes="(max-width: 640px) 100vw, (max-width: 1000px) 45vw, 380px",maxw=960):
    f=FICHA[t['slug']]; g=', com guia obrigatório' if t['guideRequired'] else ''
    return (f'<li class="tk-cartao" data-uf="{t["uf"]}" data-nivel="{t["difficulty"]}"{attr}>{foto_img(t["slug"],sizes,maxw=maxw)}'
      f'<{tag}><a href="/trilha/{t["slug"]}/">{E(t["name"])}</a></{tag}><p>{E(lugar(t))}</p>'
      f'<p class="tk-dados"><span class="tk-nivel tk-nivel--{t["difficulty"]}">{NIVEL[t["difficulty"]]}</span>, {E(f["dist"])}, {E(f["dur"])}{g}</p>'
      +(f'<p>{E(t["shortDescription"])}</p>' if texto else '')+'</li>')
HUB={'BA':'/trilhas/bahia/','MG':'/trilhas/mg/','RJ':'/trilhas/rio-de-janeiro/','RS':'/trilhas/rio-grande-do-sul/'}
PORUF=collections.OrderedDict(sorted(((u,[t for t in TRILHAS if t['uf']==u]) for u in {t['uf'] for t in TRILHAS}),key=lambda x:(-len(x[1]),UF[x[0]])))
# ---------- artigos
BL=json.load(open(BASE+'data/blog.json',encoding='utf-8')); JUNTOS=MAN['merged']; POSTS=[p for p in BL if p['slug'] not in JUNTOS]; PS={p['slug']:p for p in BL}
CATS=collections.OrderedDict([('trilhas-destinos','Trilhas e destinos'),('guias-praticos','Guias práticos'),('planejamento-seguranca','Planejamento e segurança'),('equipamentos','Equipamentos')])
MES=['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez']
def data(d): return f"{int(d[8:10])} {MES[int(d[5:7])-1]} {d[:4]}"
def h1_de(s):
    m=re.search(r'<h1\b[^>]*>(.*?)</h1>',s,re.S); return html.unescape(re.sub(r'<[^>]+>','',m.group(1))).strip()
TIT={p['slug']:artigos.META.get(p['slug'],{}).get('t') or h1_de(rd(f"blog/{p['slug']}/index.html")) for p in POSTS}
PAL={p['slug']:set(w for w in re.findall(r'[a-záàâãéêíóôõúç]{5,}',(p['title']+' '+p['content']).lower())) for p in POSTS}
def parecidos(s,n=3):
    c=[(len(PAL[s]&PAL[o['slug']])/len(PAL[s]|PAL[o['slug']])+(0.04 if o['category']==PS[s]['category'] else 0),o['slug']) for o in POSTS if o['slug']!=s]; return [x for _,x in sorted(c,reverse=True)[:n]]
def cartao_post(slug,tag='h3'):
    p=PS[slug]; d=artigos.META.get(slug,{}).get('e') or p.get('excerpt') or p.get('metaDescription') or ''
    return (f'<li class="tk-cartao">{foto_img(CAPA[slug],"(max-width: 640px) 100vw, (max-width: 1000px) 45vw, 380px",alt="")}<{tag}><a href="/blog/{slug}/">{E(TIT[slug])}</a></{tag}><p>{E(d)}</p></li>')
def liga(c):
    """Links internos: artigos juntados e endereços com barra certa."""
    for a,b in JUNTOS.items(): c=re.sub(rf'/blog/{re.escape(a)}(?=[/"#?)]|$)',f'/blog/{b}',c)
    c=re.sub(r'href="/guias(?=["?#])','href="/guias/',c); c=re.sub(r'href="(/(?:blog|trilha)/[a-z0-9-]+)(?=["#?])',r'href="\1/',c); return c
CORPOS={}
def artigo(p):
    s=rd(f"blog/{p['slug']}/index.html"); head=s[:s.find('<body')]; m=re.search(r'<article\b[^>]*>(.*?)</article>',s,re.S); corpo=m.group(1).strip(); slug=p['slug']; capa=CAPA[slug]; corpo,nsub=artigos.corrige(slug,corpo); revisto=slug in artigos.A; meta=artigos.META.get(slug,{})
    corpo=re.sub(r'<(?:figure|p)[^>]*>\s*<img[^>]*wikimedia[^>]*>.*?</(?:figure|p)>','',corpo,flags=re.S); corpo=troca_wiki(corpo); corpo=cores(liga(sem_comentarios(corpo)))
    corpo=re.sub(r'\[([^\]\[<>]+)\]\(((?:https?://|tel:|/)[^)\s<>"]+)\)',lambda m:f'<a href="{m.group(2)}"'+(' target="_blank" rel="noopener"' if m.group(2).startswith('http') else '')+f'>{m.group(1)}</a>',corpo)
    sub=re.search(r'class="(?:post|article)-subtitle"[^>]*>(.*?)</p>',s,re.S); sub=sub.group(1).strip() if sub else ''; nsub=nsub or meta.get('sub'); sub=E(nsub) if nsub else sub
    tempo=re.search(r'(\d+) min de leitura',s); atual=re.search(r'Atualizado em (\d+ \w+ \d{4})',s); atual='15 dez 2026' if revisto else atual.group(1) if atual else ''
    tit=html.unescape(re.search(r'<title>(.*?)</title>',head,re.S).group(1)).strip(); desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"',head).group(1)); tit=meta.get('tit') or tit; desc=meta.get('d') or desc
    if slug=='como-comecar-trekking-iniciante':
        o=rd('blog/como-comecar-no-trekking-guia-para-iniciantes/index.html'); e=re.search(r'(<h2[^>]*>Etiqueta em Trilha.*?)(?=<h2|</article>)',o,re.S).group(1)
        i=corpo.rfind('<h2'); corpo=corpo[:i]+e.strip()+'\n'+corpo[i:]
    if slug=='trilhas-chapada-diamantina':
        o=rd('blog/chapada-diamantina-como-planejar-viagem/index.html'); e=re.search(r'(<h2[^>]*>Quanto Tempo Reservar.*?)(?=<h2|</article>)',o,re.S).group(1)
        i=corpo.index('<h2',corpo.rfind('</h2>',0,corpo.index('Roteiro Recomendado'))); corpo=corpo[:i]+e.strip()+'\n'+corpo[i:]
    minutos=max(2,round(len(re.sub(r'<[^>]+>',' ',corpo).split())/200)); CORPOS[slug]=corpo
    ld=[]
    for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>',head,re.S):
        j=json.loads(x)
        def arruma(n):
            if isinstance(n,dict):
                if n.get('@type') in('Article','BlogPosting','NewsArticle'): n['image']=[f'{SITE}/images/fotos/{capa}-og.jpg']; n['headline']=TIT[slug]; n['description']=desc; n['dateModified']=artigos.DATA_ISO if revisto else n.get('dateModified',n.get('datePublished'))
                if n.get('@type')=='BreadcrumbList': n['itemListElement'][-1]['name']=TIT[slug]
                if isinstance(n.get('logo'),dict): n['logo']={'@type':'ImageObject','url':SITE+'/android-chrome-512x512.png','width':512,'height':512}
                for v in n.values(): arruma(v)
            elif isinstance(n,list):
                for v in n: arruma(v)
        arruma(j); ld.append(j)
    cat=p['category']; trs=[TID[i] for i in (p.get('relatedTrailIds') or []) if i in TID][:3]
    if not trs: trs=[TSL[x] for x in dict.fromkeys(re.findall(r'/trilha/([a-z0-9-]+)',corpo)) if x in TSL][:3]
    mais=f'<section class="tk-mais" aria-labelledby="leia"><h2 id="leia">Leia também</h2><ul class="tk-grade tk-grade--3">{"".join(cartao_post(x) for x in parecidos(slug))}</ul></section>'
    if trs: mais=f'<section class="tk-mais" aria-labelledby="fichas"><h2 id="fichas">Trilhas citadas</h2><ul class="tk-grade tk-grade--3">{"".join(cartao_trilha(t,texto=False) for t in trs)}</ul></section>'+mais
    corpo_pag=(f'<main id="conteudo"><div class="tkp"><nav class="tk-migalha" aria-label="Caminho da página"><ol><li><a href="/">Início</a></li><li><a href="/blog">Blog</a></li><li><a href="/blog/{cat}/">{CATS[cat]}</a></li></ol></nav>'
      f'<div class="tkp-topo"><h1>{E(TIT[slug])}</h1><p class="tkp-sub">{sub}</p><p class="tkp-meta"><span>Por <a href="/politica-editorial/">Equipe Trekko</a></span><span>Publicado em {data(p["publishedAt"])}</span>'
      +(f'<span>Atualizado em {atual}</span>' if atual else '')+f'<span>{minutos} min de leitura</span>'+'</p></div>'
      +figura(capa,'(max-width: 800px) 100vw, 760px',eager=True)+f'<article class="tkp-corpo">{corpo}</article>'
      '<aside class="tkp-autor"><p><strong>Sobre este artigo.</strong> Escrito e revisado pela equipe do Trekko. Regras de parque, preços e condições de trilha mudam: confirme com a administração do local antes de sair.</p><p><a href="/politica-editorial/">Como produzimos e corrigimos o conteúdo</a> e <a href="/contato/">avise se encontrar um erro</a>.</p></aside></div>'
      +mais+'</main>')
    return pagina(tit,desc,f'/blog/{slug}/',corpo_pag,'blog',ld,og=f'/images/fotos/{capa}-og.jpg')
def blog():
    L=sorted(POSTS,key=lambda p:p['publishedAt'],reverse=True); n=len(L)
    links=''.join(f'<li><a href="/blog/{k}/">{v}</a></li>' for k,v in CATS.items())
    c=(f'<main id="conteudo" class="tk-larg"><div class="tk-topo"><h1>Blog do Trekko</h1><p>{n} artigos para escolher a trilha, montar a mochila e voltar bem: destinos, segurança, equipamentos e primeiros passos.</p></div>'
       f'<nav aria-label="Assuntos do blog"><ul class="tk-assuntos">{links}</ul></nav><ul class="tk-grade tk-grade--fim">{"".join(cartao_post(p["slug"],"h2") for p in L)}</ul></main>')
    ld=[{'@context':'https://schema.org','@type':'CollectionPage','name':'Blog do Trekko','url':SITE+'/blog','inLanguage':'pt-BR','mainEntity':{'@type':'ItemList','numberOfItems':n,'itemListElement':[{'@type':'ListItem','position':i+1,'url':f"{SITE}/blog/{p['slug']}/",'name':TIT[p['slug']]} for i,p in enumerate(L)]}}]
    wr('blog.html',pagina('Blog de trekking e trilhas no Brasil | Trekko','Guias práticos, dicas de segurança e destinos para quem faz trilha no Brasil, do primeiro passeio à travessia.','/blog',c,'blog',ld))
    INTRO={'trilhas-destinos':'Roteiros por estado e guias de trilhas específicas, com distância, acesso, época e regras de cada parque.','guias-praticos':'Para quem está começando ou vai contratar um guia: preparo, primeira trilha, custos e o que é o CADASTUR.','planejamento-seguranca':'Previsão do tempo, navegação, primeiros socorros e o que fazer quando algo dá errado.','equipamentos':'Mochila, calçado, roupa, barraca e água: o que levar e como escolher cada item.'}
    for k,v in CATS.items():
        P=[p for p in L if p['category']==k]; s=rd(f'blog/{k}/index.html')
        tit=html.unescape(re.search(r'<title>(.*?)</title>',s,re.S).group(1)); desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"',s).group(1))
        o=''.join(f'<li><a href="/blog/{a}/"{" aria-current="+chr(34)+"page"+chr(34) if a==k else ""}>{b}</a></li>' for a,b in CATS.items())
        c=(f'<main id="conteudo" class="tk-larg"><nav class="tk-migalha" aria-label="Caminho da página"><ol><li><a href="/">Início</a></li><li><a href="/blog">Blog</a></li><li aria-current="page">{v}</li></ol></nav><div class="tk-topo"><h1>{v}</h1><p>{INTRO[k]}</p></div>'
           f'<nav aria-label="Assuntos do blog"><ul class="tk-assuntos">{o}</ul></nav><ul class="tk-grade tk-grade--fim">{"".join(cartao_post(p["slug"],"h2") for p in P)}</ul></main>')
        ld=[{'@context':'https://schema.org','@type':'CollectionPage','name':v,'url':f'{SITE}/blog/{k}/','inLanguage':'pt-BR','mainEntity':{'@type':'ItemList','numberOfItems':len(P),'itemListElement':[{'@type':'ListItem','position':i+1,'url':f"{SITE}/blog/{p['slug']}/",'name':TIT[p['slug']]} for i,p in enumerate(P)]}}]
        wr(f'blog/{k}/index.html',pagina(tit,desc,f'/blog/{k}/',c,'blog',ld))
    for p in POSTS: wr(f"blog/{p['slug']}/index.html",artigo(p))
    for a,b in JUNTOS.items():
        wr(f'blog/{a}/index.html',f'<!doctype html>\n<html lang="pt-BR">\n<head>\n<meta charset="utf-8">\n<title>{E(TIT[b])} | Trekko</title>\n<link rel="canonical" href="{SITE}/blog/{b}/">\n<meta http-equiv="refresh" content="0; url=/blog/{b}/">\n</head>\n<body><p>Este artigo foi reunido com <a href="/blog/{b}/">{E(TIT[b])}</a>.</p></body>\n</html>\n')
    print('blog:',n,'artigos,',len(CATS),'categorias,',len(JUNTOS),'reunidos')
if __name__=='__main__': blog()
