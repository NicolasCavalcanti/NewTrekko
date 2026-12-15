# -*- coding: utf-8 -*-
"""Sobre, créditos, páginas de apoio, dados, limpeza e mapa do site."""
import json,re,html,glob,os,shutil,urllib.parse
from comum import *
from novas import *
from novas2 import *
def sobre():
    s=rd('sobre/index.html'); desc=f'O Trekko reúne {N} fichas de trilhas em {NUF} estados, {len(POSTS)} artigos práticos e uma busca de guias com registro no CADASTUR. Veja como trabalhamos e quem responde pelo site.'
    c=f'''<main id="conteudo"><div class="tkp"><nav class="tk-migalha" aria-label="Caminho da página"><ol><li><a href="/">Início</a></li><li aria-current="page">Sobre</li></ol></nav>
<div class="tkp-topo"><h1>Sobre o Trekko</h1><p class="tkp-sub">O Trekko ajuda quem quer caminhar no Brasil a escolher a trilha, se preparar e, quando precisa, achar um guia.</p></div>
{figura('circuito-5-lagos-pedra-do-altar-3','(max-width: 800px) 100vw, 760px',eager=True)}
<div class="tkp-corpo">
<h2>Por que o Trekko existe</h2>
<p>Informação de trilha no Brasil vive espalhada: um pedaço no site do parque, outro em relato de viagem, outro em grupo de mensagem. O Trekko junta isso em um lugar só, em português, com a fonte à vista e a data da última revisão.</p>
<h2>O que você encontra aqui</h2>
<ul><li><strong><a href="/trilhas">Fichas de trilhas.</a></strong> São {N}, em {NUF} estados. Cada uma traz distância, desnível, nível, pontos de água, acampamento, época, acesso e regras do parque.</li>
<li><strong><a href="/blog">Blog.</a></strong> São {len(POSTS)} artigos sobre destinos, preparo, segurança e equipamento, para quem está começando e para quem já faz travessia.</li>
<li><strong><a href="/guias/">Busca de guias.</a></strong> Uma cópia da base pública do CADASTUR, o cadastro do Ministério do Turismo, com a validade de cada registro. O contato é direto com o guia.</li>
<li><strong><a href="/equipamentos/">Equipamentos.</a></strong> O que observar em mochila, calçado, lanterna, barraca e outros itens antes de comprar.</li></ul>
<h2>Como o conteúdo é feito</h2>
<p>As fichas e os artigos são escritos pela equipe do Trekko a partir de fontes oficiais, como ICMBio, IBGE e administrações de parques, e de mapas, guias e relatos publicados. O Trekko não faz visitas de campo sistemáticas. Por isso a ficha mostra o mês da revisão, lista as fontes e pede que você confirme as condições com o parque antes de sair.</p>
<p>Quando erramos, corrigimos e mudamos a data. O passo a passo está na <a href="/politica-editorial/">política editorial</a>.</p>
<h2>Como o site se mantém</h2>
<p>O acesso é gratuito. Os botões de compra da seção de equipamentos são links de afiliado da Amazon: se você comprar por eles, o Trekko pode receber uma comissão, sem custo a mais para você. O site também pode exibir anúncios. Nada disso muda o que escrevemos sobre uma trilha, um guia ou um produto. Veja a <a href="/divulgacao-de-afiliados/">divulgação de afiliados</a>.</p>
<h2>Quem responde pelo site</h2>
<p>Trekko, CNPJ 62.286.383/0001-63, com sede em São Paulo (SP). E-mail: <a href="mailto:contato@trekko.com.br">contato@trekko.com.br</a>.</p>
<p>Também estamos no <a href="https://www.instagram.com/trekko.com.br/" target="_blank" rel="noopener">Instagram</a>, no <a href="https://www.tiktok.com/@trekko.com.br" target="_blank" rel="noopener">TikTok</a> e no <a href="https://www.youtube.com/@trekkooficial" target="_blank" rel="noopener">YouTube</a>.</p>
<h2>Fale com a gente</h2>
<p>Viu uma ponte caída, uma regra nova ou um dado errado? Escreva pelo <a href="/contato/">formulário de contato</a>. É o jeito mais rápido de a correção entrar no ar.</p>
</div></div></main>'''
    ld=[{'@context':'https://schema.org','@type':'AboutPage','url':SITE+'/sobre/','name':'Sobre o Trekko','inLanguage':'pt-BR','mainEntity':ORG}]
    wr('sobre/index.html',pagina('Sobre o Trekko: quem somos e como trabalhamos',desc,'/sobre/',c,'sobre',ld))
def creditos():
    onde={}
    for t in TRILHAS:
        for i in [t['slug']]+GAL.get(t['slug'],[]): onde.setdefault(i,(t['name'],f'/trilha/{t["slug"]}/'))
    for s,i in CAPA.items():
        if s in TIT: onde.setdefault(i,(TIT[s],f'/blog/{s}/'))
    chave=lambda i:(0 if i in onde and onde[i][1].startswith('/trilha') else 1,(onde.get(i) or ('zz',''))[0].lower(),i); lin=''
    for i in sorted(FOTO,key=chave):
        p=FOTO[i]; lic=f'<a href="{E(p["licenseUrl"])}" target="_blank" rel="license noopener">{p["license"]}</a>' if p['licenseUrl'] else 'Domínio público'; o=onde.get(i)
        lin+=f'<tr><td><a href="{E(p["source"])}" target="_blank" rel="noopener">{E(p["caption"].rstrip("."))}</a></td><td>{E(p["author"])}</td><td>{lic}</td><td>{f"""<a href="{o[1]}">{E(o[0])}</a>""" if o else "Páginas de apoio"}</td></tr>'
    c=f'''<main id="conteudo"><div class="tkp" style="max-width:1000px"><nav class="tk-migalha" aria-label="Caminho da página"><ol><li><a href="/">Início</a></li><li aria-current="page">Créditos das imagens</li></ol></nav>
<div class="tkp-topo"><h1>Créditos das imagens</h1><p class="tkp-sub">Quem fez cada foto publicada no Trekko, sob qual licença e em que página ela aparece.</p></div>
<div class="tkp-corpo"><p>As {len(FOTO)} fotos vêm do <a href="https://commons.wikimedia.org/" target="_blank" rel="noopener">Wikimedia Commons</a>, o acervo de mídia livre da Wikipédia. Cada uma está em domínio público ou tem licença que permite o uso com crédito ao autor. O nome da foto leva ao arquivo original.</p>
<p>O Trekko guarda cópias reduzidas, convertidas para um formato mais leve, e em alguns casos recortadas para caber na página. As cópias seguem a mesma licença do original. As licenças CC BY e CC BY-SA permitem compartilhar a foto, inclusive em site com anúncios, desde que o autor e a licença sejam informados.</p>
<h2>Fotos</h2><table class="tkx-creditos"><thead><tr><th scope="col">Foto</th><th scope="col">Autor</th><th scope="col">Licença</th><th scope="col">Onde aparece</th></tr></thead><tbody>{lin}</tbody></table>
<h2>Marca e letras</h2><p>O logotipo e os ícones do Trekko pertencem ao Trekko. As fontes do site são Inter e Sora, com licença SIL Open Font License.</p>
<h2>Correções e pedidos</h2><p>Se você é autor de alguma dessas fotos e quer corrigir o crédito ou pedir a retirada, escreva pelo <a href="/contato/">formulário de contato</a>.</p></div></div></main>'''
    wr('creditos-das-imagens/index.html',pagina('Créditos das imagens | Trekko','Autores, licenças e arquivos originais das fotos usadas no Trekko, todas do Wikimedia Commons, com licença livre.','/creditos-das-imagens/',c,ads=False))
def apoio():
    s=rd('go/index.html'); js=re.search(r'<script>\s*\(function \(\) \{\s*var p = .*?</script>',s,re.S).group(0)
    c=f'''<main id="conteudo" class="tk-erro"><h1>Este link não é mais usado</h1><p>As recomendações de equipamentos do Trekko agora ficam nas próprias páginas de cada categoria. Este endereço antigo não leva mais a nenhuma loja.</p><p><a id="dest" class="tk-botao" href="/equipamentos/">Ver os guias de equipamentos</a></p><p><a href="/">Voltar para o início</a></p></main>'''
    p=pagina('Link desativado | Trekko','Endereço antigo de recomendação de equipamento.',None,c,ads=False,robots='noindex, nofollow'); wr('go/index.html',p.replace('</body>',js+'\n</body>'))
    s=rd('redefinir-senha/index.html'); s=sem_fontes_google(sem_comentarios(s))
    s=re.sub(r':root \{.*?\}',':root { --bg:#F8F4EB; --fg:#2B302D; --card:#fff; --border:#E3DCCD; --muted:#4F5953; --primary:#2D6A4F; --primary-hover:#24563F; --destructive:#A3321A; --radius:6px; }',s,1,flags=re.S)
    s=re.sub(r'<img src="/images/trekko_logo[^>]+>','<img src="/assets/trekko-logo.webp" alt="Trekko" width="108" height="40" style="mix-blend-mode:multiply">',s).replace('aria-label="Trekko — página inicial"','aria-label="Trekko, página inicial"')
    s=s.replace('<h1>Senha alterada!</h1>','<h1>Senha alterada</h1>').replace('href="/" style="display:flex','href="/perfil/?entrar=1" style="display:flex').replace('>Ir para o Trekko</a>','>Entrar no Trekko</a>')
    s=s.replace('</head>',CSS+'\n</head>',1); wr('redefinir-senha/index.html',s)
def local(u):
    i=id_wiki(u) if u else None; return url(i,960) if i else u
def dados():
    J=json.load(open(BASE+'data/trails.json',encoding='utf-8')); L=J if isinstance(J,list) else next(v for v in J.values() if isinstance(v,list)); n=0
    for t in L:
        if t.get('slug') in FOTO: t['imageUrl']=url(t['slug'],960); t['images']=[url(i,960) for i in [t['slug']]+GAL.get(t['slug'],[])]; n+=1
        else: t['imageUrl']=local(t.get('imageUrl')); t['images']=[local(x) for x in t.get('images') or []]
    for t in L:
        for k in('heroImage','gallery'):
            if t.get(k): t[k]=json.loads(re.sub(r'https://(?:thumb|upload)\.wikimedia\.org/[^\s"]+',lambda m:local(m.group(0)),json.dumps(t[k],ensure_ascii=False)))
    json.dump(J,open(OUT+'data/trails.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
    B=[p for p in json.load(open(BASE+'data/blog.json',encoding='utf-8')) if p['slug'] not in JUNTOS]
    for p in B:
        for k in list(p):
            if isinstance(p[k],str) and 'wikimedia.org' in p[k]:
                p[k]=url(CAPA[p['slug']],960) if p[k].startswith('http') else troca_wiki(p[k])
        if 'coverImage' in p or 'imageUrl' in p: p['coverImage' if 'coverImage' in p else 'imageUrl']=url(CAPA[p['slug']],960)
        if isinstance(p.get('images'),list): p['images']=[url(CAPA[p['slug']],960)]
        for k in('content',):
            if isinstance(p.get(k),str): p[k]=liga(p[k])
        r=re.search(r'<article class="tkp-corpo">(.*?)</article>',open(OUT+f"blog/{p['slug']}/index.html",encoding='utf-8').read(),re.S); m=artigos.META.get(p['slug'],{})
        if p['slug'] in artigos.A: p['content']=artigos.para_md(r.group(1)); p['updatedAt']='2026-12-15T13:00:00.000Z'
        for a,b in(('t','title'),('tit','metaTitle'),('d','metaDescription'),('e','excerpt'),('sub','subtitle')):
            if m.get(a): p[b]=m[a]
        if artigos.A.get(p['slug'],{}).get('sub'): p['subtitle']=artigos.A[p['slug']]['sub']
    json.dump(B,open(OUT+'data/blog.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
    r=sum(open(OUT+f'data/{f}.json',encoding='utf-8').read().count('wikimedia.org/wikipedia') for f in('trails','blog')); print('dados: trilhas',n,'artigos',len(B),'URLs de fora restantes',r)
FICAM={'trilhas/minas-gerais'}
def limpeza():
    """Tira páginas órfãs sem índice, cópias de redirecionamento e a página em preparação."""
    rem=[]
    for f in glob.glob(BASE+'**/index.html',recursive=True):
        r=os.path.dirname(f[len(BASE):]); s=open(f,encoding='utf-8').read()
        if not re.search(r'<meta[^>]+name="robots"[^>]+noindex',s,re.I): continue
        if r.split('/')[0] in('autores','admin') or r in('blog/conservacao-ambiental','equipamentos/ofertas') or r.startswith(('guia/','trilha/','trilhas/')) and r not in FICAM: rem.append(r)
    for r in rem:
        shutil.rmtree(OUT+r,ignore_errors=True)
    for d in ('autores','trilhas/cidades','trilhas/rj'):
        if os.path.isdir(OUT+d) and not glob.glob(OUT+d+'/**/*.html',recursive=True): shutil.rmtree(OUT+d)
    print('paginas retiradas:',len(rem)); return rem
def mapa():
    U=[u for u in re.findall(r'<loc>https://www\.trekko\.com\.br([^<]*)</loc>',rd('sitemap.xml')) if u.strip('/').replace('blog/','') not in JUNTOS and u not in('/equipamentos/guias/','/equipamentos/comparativos/')]
    def arq(u): 
        p=OUT+u.strip('/'); return p+'.html' if os.path.isfile(p+'.html') and not u.endswith('/') else os.path.join(p,'index.html') if u!='/' else OUT+'index.html'
    falta=[u for u in U if not os.path.isfile(arq(u))]; assert not falta,falta
    pr=lambda u:'1.0' if u=='/' else '0.9' if u in('/trilhas','/blog','/guias/') else '0.8' if u.startswith('/trilha') else '0.6' if u.startswith('/blog/') else '0.5'
    x='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'  <url><loc>{SITE}{u}</loc><lastmod>{HOJE}</lastmod><priority>{pr(u)}</priority></url>\n' for u in U)+'</urlset>\n'
    wr('sitemap.xml',x); print('sitemap:',len(U))
if __name__=='__main__': sobre(); creditos(); apoio(); dados(); limpeza(); mapa(); print('ok')
