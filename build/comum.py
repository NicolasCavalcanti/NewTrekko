# -*- coding: utf-8 -*-
"""Partes comuns: cabeçalho, rodapé, fotos, créditos e utilidades de HTML."""
import re,json,html,os,urllib.parse
BASE='/home/claude/work/base/'; OUT='/home/claude/newtrekko/'; SITE='https://www.trekko.com.br'
MAN=json.load(open('/home/claude/work/fotos/manifest.json',encoding='utf-8')); INFO=json.load(open('/home/claude/work/fotos-branch/out/info.json'))['info']
FOTO={p['id']:p for p in MAN['photos']}; GAL={k:[i for i in v if i in FOTO] for k,v in MAN['gallery'].items()}; CAPA=MAN['blog']
rd=lambda f:open(BASE+f,encoding='utf-8').read()
GEN=[(r'\b([Aa]) (?=Trekko\b)',{'a':'o','A':'O'}),(r'\b([DdNn]a) (?=Trekko\b)',{'da':'do','Da':'Do','na':'no','Na':'No'}),(r'\b([Pp]ela) (?=Trekko\b)',{'pela':'pelo','Pela':'Pelo'}),(r'([Àà]) (?=Trekko\b)',{'à':'ao','À':'Ao'})]
def genero(s):
    for p,d in GEN: s=re.sub(p,lambda m:d[m.group(1)]+' ',s)
    return s
def wr(f,s):
    if f.endswith('.html'): s=re.sub(r'R\$ (?=\d)','R$\u00a0',genero(s))
    os.makedirs(os.path.dirname(OUT+f) or OUT,exist_ok=True); open(OUT+f,'w',encoding='utf-8').write(s)
E=lambda s:html.escape(str(s),quote=True)
T=json.load(open(BASE+'data/trails.json',encoding='utf-8')); TR=[t for t in (T if isinstance(T,list) else next(v for v in T.values() if isinstance(v,list)))]
TRILHAS=sorted([t for t in TR if t['status']=='published'],key=lambda t:t['id']); TID={t['id']:t for t in TRILHAS}; TSL={t['slug']:t for t in TRILHAS}
NIVEL={'easy':'Fácil','moderate':'Moderada','hard':'Difícil','expert':'Especialista'}
UF={'AC':'Acre','AL':'Alagoas','AP':'Amapá','AM':'Amazonas','BA':'Bahia','CE':'Ceará','DF':'Distrito Federal','ES':'Espírito Santo','GO':'Goiás','MA':'Maranhão','MT':'Mato Grosso','MS':'Mato Grosso do Sul','MG':'Minas Gerais','PA':'Pará','PB':'Paraíba','PR':'Paraná','PE':'Pernambuco','PI':'Piauí','RJ':'Rio de Janeiro','RN':'Rio Grande do Norte','RS':'Rio Grande do Sul','RO':'Rondônia','RR':'Roraima','SC':'Santa Catarina','SP':'São Paulo','SE':'Sergipe','TO':'Tocantins'}
# ---- cabeçalho e rodapé
MENU=[('/','Início','inicio'),('/trilhas','Trilhas','trilhas'),('/guias/','Guias','guias'),('/blog','Blog','blog'),('/equipamentos/','Equipamentos','equipamentos'),('/sobre/','Sobre','sobre')]
def cabecalho(ativo,alvo='conteudo'):
    l=''.join(f'<a class="tkh-l" href="{h}"{" aria-current=page" if k==ativo else ""}>{n}</a>' for h,n,k in MENU).replace('aria-current=page','aria-current="page"')
    c='<a class="tkh-b" href="/perfil/?entrar=1">Entrar</a><a class="tkh-b tkh-b--cheio" href="/perfil/?cadastrar=1">Cadastrar</a>'
    return (f'<a class="tkh-pular" href="#{alvo}">Pular para o conteúdo</a>\n<header class="tkh"><div class="tkh-in">'
      '<a class="tkh-logo" href="/" aria-label="Trekko, página inicial"><img src="/assets/trekko-logo.webp" width="108" height="40" alt="Trekko"></a>'
      f'<nav class="tkh-nav" aria-label="Menu principal">{l}</nav><div class="tkh-conta" data-tk-conta>{c}</div>'
      f'<details class="tkh-menu"><summary><span class="tkh-risco" aria-hidden="true"></span>Menu</summary><div class="tkh-painel"><nav aria-label="Menu principal no celular">{l}</nav><div class="tkh-conta" data-tk-conta>{c}</div></div></details>'
      '</div></header>')
RODAPE=('<footer class="tkf"><div class="tkf-in"><div class="tkf-cols">'
 '<div class="tkf-marca"><img src="/assets/trekko-selo.webp" width="72" height="72" alt="Selo Trekko" loading="lazy"><p>Fichas de trilhas brasileiras, guias práticos e uma busca de guias de turismo com registro no CADASTUR.</p>'
 '<div class="tkf-redes"><a href="https://www.instagram.com/trekko.com.br/" target="_blank" rel="noopener">Instagram</a><a href="https://www.tiktok.com/@trekko.com.br" target="_blank" rel="noopener">TikTok</a><a href="https://www.youtube.com/@trekkooficial" target="_blank" rel="noopener">YouTube</a></div></div>'
 '<div><h2>Explorar</h2><ul><li><a href="/trilhas">Todas as trilhas</a></li><li><a href="/trilhas#por-estado">Trilhas por estado</a></li><li><a href="/trilhas/para-iniciantes/">Para iniciantes</a></li><li><a href="/trilhas/com-cachoeira/">Com cachoeira</a></li><li><a href="/blog">Blog</a></li><li><a href="/equipamentos/">Equipamentos</a></li><li><a href="/seguranca-em-trilhas/">Segurança em trilhas</a></li></ul></div>'
 '<div><h2>Guias</h2><ul><li><a href="/guias/">Buscar guias</a></li><li><a href="/guias/ativar-perfil/">Sou guia: ativar perfil</a></li><li><a href="/politica-de-guias/">Política de guias</a></li></ul></div>'
 '<div><h2>Trekko</h2><ul><li><a href="/sobre/">Sobre</a></li><li><a href="/contato/">Contato</a></li><li><a href="/politica-editorial/">Política editorial</a></li><li><a href="/equipamentos/como-escolhemos/">Como escolhemos equipamentos</a></li><li><a href="/divulgacao-de-afiliados/">Divulgação de afiliados</a></li><li><a href="/creditos-das-imagens/">Créditos das imagens</a></li></ul></div>'
 '<div><h2>Privacidade e termos</h2><ul><li><a href="/privacidade/">Política de privacidade</a></li><li><a href="/politica-de-cookies/">Política de cookies</a></li><li><a href="#preferencias-cookies" data-trekko-cookie-prefs>Preferências de cookies</a></li><li><a href="/termos-de-uso/">Termos de uso</a></li><li><a href="/aviso-de-responsabilidade/">Aviso de responsabilidade</a></li><li><a href="/remocao-ou-atualizacao-de-dados/">Remoção ou atualização de dados</a></li></ul></div>'
 '</div><div class="tkf-fim"><p>© 2026 Trekko, CNPJ 62.286.383/0001-63. Todos os direitos reservados.</p><p><a href="mailto:contato@trekko.com.br">contato@trekko.com.br</a></p></div></div></footer>')
CSS='<link rel="stylesheet" href="/assets/trekko-layout-v2.css">'; CONTA='<script defer src="/assets/trekko-conta-v1.js"></script>'
def ativo(f):
    p='/'+f
    for k in ('blog','trilha','guia','equipamentos','sobre'):
        if p.startswith('/'+k): return {'trilha':'trilhas','guia':'guias'}.get(k,k)
    return 'blog' if f=='blog.html' else 'trilhas' if f=='trilhas.html' else None
# ---- fotos
def url(i,w): return f'/images/fotos/{i}-{w}.webp'
def foto_img(i,sizes='(max-width: 700px) 100vw, 400px',cls='',eager=False,alt=None,maxw=960):
    p=FOTO[i]; n=INFO[i]; ss=n['sizes']; s=[f'{url(i,480)} {ss[0][0]}w',f'{url(i,960)} {ss[1][0]}w']
    if p.get('large') and maxw>960 and len(ss)>2: s.append(f'{url(i,1600)} {ss[2][0]}w')
    w,h=ss[1]
    return (f'<img{" class="+chr(34)+cls+chr(34) if cls else ""} src="{url(i,960)}" srcset="{", ".join(s)}" sizes="{sizes}" width="{w}" height="{h}" alt="{E(p["caption"] if alt is None else alt)}"'
            +(' fetchpriority="high">' if eager else ' loading="lazy" decoding="async">'))
def credito(i):
    p=FOTO[i]; l=f'<a href="{E(p["licenseUrl"])}" target="_blank" rel="license noopener">{p["license"]}</a>' if p['licenseUrl'] else 'domínio público'
    return f'Foto: <a href="{E(p["source"])}" target="_blank" rel="noopener">{E(p["author"])}</a>, {l}.'
def figura(i,sizes='(max-width: 800px) 100vw, 760px',eager=False,maxw=960,prop=None):
    c=FOTO[i]['caption'].rstrip('.'); return f'<figure class="tk-foto" data-foto="{i}"'+(f' style="--prop:{prop}"' if prop else '')+f'>{foto_img(i,sizes,eager=eager,maxw=maxw)}<figcaption>{E(c)}. {credito(i)}</figcaption></figure>'
def creditos_bloco(s):
    """Créditos das fotos da página que não têm legenda própria (miniaturas e fundos)."""
    usadas=list(dict.fromkeys(re.findall(r'/images/fotos/([a-z0-9-]+?)-(?:480|960|1600)\.webp',s))); comleg=set(re.findall(r'data-foto="([a-z0-9-]+)"',s)); L=[i for i in usadas if i not in comleg]
    if not L: return ''
    li=''.join(f'<li>{E(FOTO[i]["caption"].rstrip("."))}. {credito(i)}</li>' for i in L)
    return f'<section class="tk-cf" aria-label="Créditos das fotos"><details><summary>Créditos das fotos ({len(L)})</summary><ul>{li}</ul></details></section>'
ARQ={urllib.parse.unquote(p['source'].split('File:')[1]).replace(' ','_'):p['id'] for p in MAN['photos']}
def id_wiki(u):
    m=re.search(r'commons/(?:thumb/)?\w/\w\w/([^/"\s?]+)',u); return ARQ.get(urllib.parse.unquote(m.group(1)).replace(' ','_')) if m else None
def troca_wiki(s):
    """Troca todas as URLs do Wikimedia pelas cópias do site."""
    def tag(m):
        t=m.group(0); i=id_wiki(t)
        if not i: return t
        alt=re.search(r'alt="([^"]*)"',t); cls=re.search(r'class="([^"]*)"',t); sz=re.search(r'sizes="([^"]*)"',t); eager='fetchpriority="high"' in t or 'loading="eager"' in t
        return foto_img(i,sz.group(1) if sz else '(max-width: 700px) 100vw, 400px',cls.group(1) if cls else '',eager,html.unescape(alt.group(1)) if alt else None)
    s=re.sub(r'<img\b[^>]*wikimedia[^>]*>',tag,s)
    def solta(m):
        u=m.group(0); i=id_wiki(u)
        if not i: return u
        w=re.search(r'/(\d+)px-',u); w=int(w.group(1)) if w else 1280
        return url(i,480 if w<=500 else 960 if w<=960 or not FOTO[i].get('large') else 1600)
    s=re.sub(r"url\((['\"]?)(https://[^)'\"]*wikimedia[^)'\"]*)\1\)",lambda m:f"url('{solta(re.match(r'.*',m.group(2)))}')",s)
    def abs_(m):
        i=id_wiki(m.group(0)); 
        if not i: return m.group(0)
        return SITE+(f'/images/fotos/{i}-og.jpg' if FOTO[i].get('og') else url(i,960))
    return re.sub(r'https://(?:thumb|upload)\.wikimedia\.org/[^\s"\'<>)]+',abs_,s)
# ---- cores: um verde só, o da marca
CORES={'#15803d':'#2D6A4F','#166534':'#1B4332','#16a34a':'#24563F','#dcfce7':'#DCEBE3','#f0fdf4':'#F2F7F4','#17653c':'#2D6A4F','#0a4627':'#1B4332','#d1fae5':'#DCEBE3','#14532d':'#1B4332','#22c55e':'#2D6A4F','#bbf7d0':'#C5DDCF','#86efac':'#9CC5AF'}
RGB={'21,128,61':'45,106,79','20,83,45':'27,67,50','13,84,43':'27,67,50','23,101,60':'45,106,79','22,101,52':'27,67,50','22,163,74':'45,106,79'}
CORES.update({'#0a2e18':'#1B4332','#0d542b':'#1B4332','#e8f5e9':'#E3DCCD'})
def cores(s):
    s=re.sub('|'.join(CORES),lambda m:CORES[m.group(0).lower()],s,flags=re.I)
    s=re.sub(r'linear-gradient\(135deg,\s*rgba\(21,\s*128,\s*61,\s*[.\d]+\)\s*0%,\s*rgba\(20,\s*83,\s*45,\s*[.\d]+\)\s*100%\)(?=\s*,)','linear-gradient(100deg,rgba(22,50,38,.92) 0%,rgba(22,50,38,.74) 45%,rgba(22,50,38,.3) 100%)',s)
    return re.sub(r'(rgba?\(\s*)(\d+)\s*,\s*(\d+)\s*,\s*(\d+)',lambda m:m.group(1)+RGB.get(','.join(m.groups()[1:]),','.join(m.groups()[1:])),s)
def sem_fontes_google(s):
    """As letras agora vêm do próprio site (/assets/fontes/)."""
    s=re.sub(r'\s*<noscript>\s*<link[^>]+fonts\.googleapis\.com[^>]*>\s*</noscript>','',s)
    return re.sub(r'\s*<link[^>]+(?:fonts\.googleapis\.com|fonts\.gstatic\.com)[^>]*>','',s)
def sem_comentarios(s): return re.sub(r'(<script\b.*?</script>|<style\b.*?</style>)|<!--(?!\[if).*?-->',lambda m:m.group(1) or '',s,flags=re.S|re.I)
def corta(s,ini,tag):
    """Remove o elemento que começa em ini, com o fechamento correspondente."""
    n=0
    for m in re.finditer(rf'<(/?){tag}\b[^>]*>',s[ini:],re.I):
        n+=-1 if m.group(1) else 1
        if n==0: return s[:ini]+s[ini+m.end():]
    return s
