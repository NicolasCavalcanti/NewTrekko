# -*- coding: utf-8 -*-
"""Páginas que mantêm o conteúdo: troca cabeçalho, rodapé, cores e fotos. Fichas ganham fotos próprias."""
import re,glob,os,html
from comum import *
def limpa_topo(s,f):
    b=s.find('<body'); b=s.find('>',b)+1; head,body=s[:b],s[b:]
    # cabeçalho antigo
    m=re.search(r'<header\b',body,re.I)
    if m: body=corta(body,m.start(),'header')
    # menu móvel antigo dos hubs
    for pat in (r'<div class="mm\b[^>]*>',r'<div class="mm-overlay\b[^>]*>',r'<div[^>]+id="mobile-menu"[^>]*>'):
        m=re.search(pat,body)
        if m: body=corta(body,m.start(),'div')
    # rodapé antigo (o último)
    L=[m.start() for m in re.finditer(r'<footer\b',body,re.I)]
    if L: body=corta(body,L[-1],'footer')
    s=head+body
    s=re.sub(r"window\.addEventListener\('scroll',function\(\)\{\s*h\.(?:classList\.toggle|style\.boxShadow)[^}]*\}\s*,\{passive:true\}\);?",'void 0;',s)
    s=re.sub(r'\s*<script[^>]+trekko-menu-v\d\.js[^>]*></script>','',s)
    return s
def alvo(body):
    """Acha (ou cria) o id do conteúdo principal para o link de pular."""
    m=re.search(r'<main\b([^>]*)>',body)
    if m:
        i=re.search(r'id="([^"]+)"',m.group(1))
        if i: return body,i.group(1)
        return body[:m.start()]+'<main id="conteudo"'+m.group(1)+'>'+body[m.end():],'conteudo'
    for i in ('trekko-hero','main-content','conteudo'):
        if f'id="{i}"' in body: return body,i
    return body,'conteudo'
LOJA=[('✦ Trekko Store',''),('Trekko Store – Equipamentos para Trilha','Equipamentos para trilha | Trekko'),('Equipamentos para Trilha Selecionados | Trekko Store','Equipamentos para trilha: como escolher | Trekko'),('A Trekko Store reúne guias editoriais independentes sobre equipamentos para trilha. Mochilas, botas, lanternas, bastões e muito mais — com análises reais, sem patrocínio oculto.','Guias para escolher equipamentos de trilha: mochila, calçado, lanterna, bastão, barraca e hidratação, com critérios claros e links de afiliado identificados.'),
 ('Guias editoriais independentes sobre equipamentos para trilha. Análises reais, critérios claros, sem patrocínio oculto.','Como escolher equipamentos de trilha, com critérios claros e links de afiliado identificados.'),('Na Trekko Store você encontra guias editoriais independentes','Aqui você encontra guias editoriais independentes'),('Perguntas frequentes sobre a Trekko Store','Perguntas frequentes sobre esta seção'),('Curadoria Trekko Store','Por Equipe Trekko'),('→ Voltar para a Trekko Store','Voltar para Equipamentos'),('A <strong>Trekko Store não é uma loja</strong>','O <strong>Trekko não é uma loja</strong>'),
 ('class="btn btn--outline btn--sm">Trekko Store<','class="btn btn--outline btn--sm">Equipamentos<'),('| Trekko Store','| Trekko'),('— Trekko Store','| Trekko')]
def loja(s):
    for a,b in LOJA: s=s.replace(a,b)
    s=re.sub(r'<span class="hero-tag">\s*</span>','',s); assert 'Trekko Store' not in s,s[max(0,s.find('Trekko Store')-80):s.find('Trekko Store')+60]
    return s
def veste(s,f):
    s=loja(sem_comentarios(s)); s=limpa_topo(s,f); s=troca_wiki(s); s=sem_fontes_google(cores(s))
    s=re.sub(r'(class="hero-badge"[^>]*>)\s*(?:[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]+\s*)+',r'\1',s)
    s=re.sub(r'<section class="tk-cf".*?</section>','',s,flags=re.S)
    b=s.find('<body'); b=s.find('>',b)+1; head,body=s[:b],s[b:]
    body,a=alvo(body)
    if f'id="{a}"' not in body: body=re.sub(r'<(section|div)\b',r'<\1 id="conteudo"',body,1)
    fim=body.rfind('</body>'); corpo,resto=body[:fim],body[fim:]
    # scripts do fim ficam depois do rodapé
    i=len(corpo)
    while True:
        m=re.search(r'<script\b[^>]*>(?:(?!</script>).)*</script>\s*$',corpo[:i],re.S)
        if not m: break
        i=m.start()
    texto,scripts=corpo[:i].rstrip(),corpo[i:].strip()
    body='\n'+cabecalho(ativo(f),a)+'\n'+texto+'\n'+creditos_bloco(texto+head)+'\n'+RODAPE+('\n'+scripts if scripts else '')+'\n'+resto
    head=head.replace('</head>',f'{CSS}\n{CONTA}\n</head>',1)
    return head+body
def ficha(s,slug):
    """Capa com legenda depois do título e fotos entre as seções."""
    h=s.find('id="trekko-hero"'); i=s.rfind('<section',0,h); fim=corta(s,i,'section'); tam=len(s)-len(fim); f=i+tam
    s=s[:f]+'\n<div class="tk-capa">'+figura(slug,'(max-width: 1080px) 100vw, 1080px',eager=True,maxw=1600,prop='16/9')+'</div>\n'+s[f:]
    e=s.find('id="trekko-editorial"'); ini=s.rfind('<section',0,e); resto=corta(s,ini,'section'); tam=len(s)-len(resto); ed=s[ini:ini+tam]
    pos=[m.start() for m in re.finditer(r'<h2\b',ed)]; fotos=GAL.get(slug,[])
    vagas=[p for n,p in enumerate(pos) if n in (2,4,6)][:len(fotos)]
    for p,g in reversed(list(zip(vagas,fotos))): ed=ed[:p]+figura(g)+'\n'+ed[p:]
    s=s[:ini]+ed+s[ini+tam:]
    s=s.replace('href="/?entrar=1&amp;','href="/perfil/?entrar=1&amp;').replace('href="/?cadastrar=1&amp;','href="/perfil/?cadastrar=1&amp;')
    s=s.replace('/assets/trekko-favoritos-v1.js','/assets/trekko-favoritos-v2.js')
    return s
WIKI_A=re.compile(r'<li><strong>Wikimedia Foundation \(Wikimedia Commons\):</strong>.*?</li>',re.S)
EMOJI=r'(?:[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]+\s*)+'
def equip(s):
    """Tira os desenhos no lugar de foto de produto e os enfeites do menu lateral."""
    s=re.sub(r'\s*<div class="product-img-wrap">[^<]*</div>','',s); s=re.sub(r'(<ul class="side-nav">)(.*?)(</ul>)',lambda m:m.group(1)+re.sub(EMOJI,'',m.group(2))+m.group(3),s,flags=re.S)
    s=re.sub(r'(<span class="(?:hero-tag|hero-badge|article-cat)[^"]*">)\s*'+EMOJI,r'\1',s)
    return s.replace('href="/equipamentos/guias/"','href="/equipamentos/#guias"').replace('href="/equipamentos/comparativos/"','href="/equipamentos/#guias"').replace('href="/equipamentos/ofertas/"','href="/equipamentos/"')
def fichas_resumo():
    R={}
    for t in TRILHAS:
        s=rd(f"trilha/{t['slug']}/index.html"); d={html.unescape(a).strip():html.unescape(re.sub(r'<[^>]+>','',b)).strip() for a,b in re.findall(r'<span class="th-stat-label">(.*?)</span>(.*?)</div>',s,re.S)}
        R[t['slug']]={'Distância':d.get('Distância',''),'Duração':d.get('Duração',''),'Desnível':d.get('Ganho de elevação','')}
    R['travessia-lencois-maranhenses']['Desnível']='sobe e desce de dunas'
    return R
RES=fichas_resumo(); CARTAO=re.compile(r'<article class="trail-card".*?</article>',re.S)
def confere_cartoes(s):
    """Os cartões das listas repetem os números da ficha; a contagem do título vem dos cartões."""
    def c(m):
        x=m.group(0); g=re.search(r'/trilha/([a-z0-9-]+)/',x)
        if not g or g.group(1) not in RES: return x
        for k,v in RES[g.group(1)].items():
            if v: x=re.sub(rf'(<span class="meta-label">{k}</span>\s*<span class="meta-value">)(.*?)(</span>)',lambda y:y.group(1)+E(v)+y.group(3),x,flags=re.S)
        if g.group(1)=='pico-das-agulhas-negras': x=re.sub(r'data-distance="[^"]*"','data-distance="5"',x)
        return x
    s=CARTAO.sub(c,s); n=len(CARTAO.findall(s))
    return re.sub(r'(<h2[^>]*>[^<]*)\(\d+\)(\s*</h2>)',lambda m:f'{m.group(1)}({n}){m.group(2)}',s) if n else s
def com_guia(s):
    """Lista de guia obrigatório com as quatro trilhas que a exigem, como nas fichas."""
    def t(a,b,k=1):
        nonlocal s
        assert s.count(a)==k,(s.count(a),a[:80]); s=s.replace(a,b)
    L=[m for m in CARTAO.finditer(s)]; mod=L[-1].group(0); novo=''
    for slug,uf,dist,tipo in (('chapada-dos-guimaraes-circuito-cachoeiras','MT','6','loop'),('lagoa-azul-bonito','MS','0.6','out-and-back')):
        q=TSL[slug]; x=mod
        x=re.sub(r'<article class="trail-card"[^>]*>',f'<article class="trail-card" data-difficulty="{q["difficulty"]}" data-distance="{dist}" data-type="{tipo}" data-state="{uf}">',x)
        x=re.sub(r'<img\b[^>]*>',foto_img(slug,'(max-width: 600px) 100vw, 400px'),x); x=re.sub(r'(<span class="diff-badge )diff-\w+(">)[^<]*',rf'\1diff-{q["difficulty"]}\2{NIVEL[q["difficulty"]]}',x)
        x=re.sub(r'(<h3 class="trail-name">)[^<]*',lambda m:m.group(1)+E(q['name']),x); x=re.sub(r'(</svg>)\s*[^<]*(</div>)',lambda m:m.group(1)+' '+E(f'{q["city"]} · {UF[uf]}')+m.group(2),x,count=1)
        x=re.sub(r'(<p class="trail-desc">).*?(</p>)',lambda m:m.group(1)+E(q['shortDescription'])+m.group(2),x,flags=re.S); x=x.replace('/trilha/canion-itaimbezinho/',f'/trilha/{slug}/'); novo+='\n    '+x
    i=L[-1].end(); s=s[:i]+novo+s[i:]
    t('2 trilhas catalogadas','4 trilhas na lista'); t('Em rotas remotas como o Monte Roraima (RR) — uma das fronteiras mais isoladas do país — ou a Travessia Serra Fina (MG), um guia experiente','Em rota remota como a do Monte Roraima (RR), um guia experiente')
    t('<option value="MG">Minas Gerais (MG)</option>','<option value="MT">Mato Grosso (MT)</option><option value="MS">Mato Grosso do Sul (MS)</option>')
    for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>',s,re.S):
        j=json.loads(x); alvo=[n for n in (j.get('@graph',[j])) if n.get('@type')=='ItemList' or 'numberOfItems' in json.dumps(n)]
        def anda(n):
            if isinstance(n,dict):
                if n.get('@type')=='ItemList':
                    n['numberOfItems']=4; n['itemListElement']=[{'@type':'ListItem','position':k+1,'name':q['name'],'url':f'{SITE}/trilha/{q["slug"]}/'} for k,q in enumerate(q for q in TRILHAS if q['guideRequired'])]
                for v in n.values(): anda(v)
            elif isinstance(n,list):
                for v in n: anda(v)
        if alvo: anda(j); s=s.replace(x,json.dumps(j,ensure_ascii=False))
    return s
def secao(s,rot,novo=''):
    i=s.index(f'aria-labelledby="{rot}"'); i=s.rfind('<section',0,i); r=corta(s,i,'section'); return s[:i]+novo+r[i:]
def ativar(s):
    """Página de ativação mais curta: o que é, como funciona, formulário e dúvidas."""
    for r in ('problem-heading','solution-heading','trust-heading'): s=secao(s,r)
    def t(a,b,k=1):
        nonlocal s
        assert s.count(a)==k,(s.count(a),a[:80]); s=s.replace(a,b)
    i=s.index('<div class="hero-badge"'); s=s[:i]+corta(s,i,'div')[i:]; i=s.index('<div class="hero-stats"'); s=s[:i]+corta(s,i,'div')[i:]
    t('Pessoas estão buscando trilhas, travessias e experiências outdoor na sua região. Complete seu perfil para aumentar sua visibilidade e receber oportunidades de contato.','Confira os seus dados, diga onde você atua e como prefere ser chamado. É de graça, e o cliente fala direto com você.')
    i=s.index('<a href="#formulario" class="btn btn--outline-white btn--lg"'); s=s[:i]+corta(s,i,'a')[i:]
    t('Leva poucos minutos. Você poderá informar sua região de atuação, trilhas atendidas, contato, experiência e dados profissionais.','Leva poucos minutos.')
    t('<h3>Encontre ou cadastre seu perfil</h3>','<h3>Procure o seu nome</h3>'); t('Procure seu nome ou crie um novo cadastro como guia no Trekko.','Boa parte dos guias com CADASTUR já aparece na <a href="/guias/">busca de guias</a>, sem telefone nem e-mail.')
    t('<h3>Complete suas informações</h3>','<h3>Preencha o formulário</h3>'); t('Adicione região de atuação, trilhas atendidas, WhatsApp, experiência, Cadastur e descrição profissional.','Região, trilhas que você faz, contato, experiência e número do CADASTUR.')
    t('<h3>Apareça para trilheiros</h3>','<h3>A equipe confere</h3>'); t('Seu perfil poderá ser encontrado por pessoas buscando trilhas, guias e experiências outdoor na sua região.','Revisamos os dados e respondemos com os próximos passos para ativar o perfil.')
    t('Alguns guias podem ter perfis pré-cadastrados a partir de bases públicas ou informações disponíveis para facilitar a ativação. Para aparecer da melhor forma, é importante revisar, completar e confirmar os dados do seu perfil.','A busca de guias usa a base pública do CADASTUR. Se você tem registro, é provável que já esteja lá, só com nome, cidade, categorias e validade. Ao ativar, você decide o que mais aparece.')
    t('<a href="#formulario" class="btn btn--primary" data-event="click_verify_profile">Verificar meu perfil</a>','<a href="/guias/" class="btn btn--primary" data-event="click_verify_profile">Procurar meu nome</a>')
    t('O Trekko busca manter informações úteis, claras e atualizadas. Caso você encontre um perfil com seus dados e queira atualizar, ativar ou solicitar remoção, entre em contato pelo canal oficial. <a href="/contato/" style="color:var(--primary);text-decoration:underline">Acessar contato</a>.','Se preferir não aparecer, <a href="/remocao-ou-atualizacao-de-dados/" style="color:var(--primary);text-decoration:underline">peça a remoção dos seus dados</a>.')
    t('O Cadastur pode ajudar a reforçar sua credibilidade, mas o Trekko pode permitir o cadastro de diferentes perfis conforme o tipo de atuação, região e informações fornecidas. Quando aplicável, informe seu número para facilitar a validação.','Para trabalhar como guia de turismo, sim: o registro é exigido por lei. Se você é condutor credenciado por um parque, conte isso na descrição e diga qual é a unidade.',2)
    i=s.find('<section class="cta'); 
    if i<0: i=s.rfind('<section',0,s.index('Pronto para ativar seu perfil no Trekko?'))
    s=s[:i]+corta(s,i,'section')[i:]
    # avisos do formulário nasciam visíveis; agora só aparecem depois do envio
    t('.form-msg.success{display:block;','.form-msg.success{'); t('.form-msg.error{display:block;','.form-msg.error{')
    return s
def politica(s,f):
    if f.startswith('equipamentos/'): s=equip(s)
    for a,b in (('Difícils','Difíceis'),('difícils','difíceis'),('Trilhas Moderados','Trilhas Moderadas'),('Trilhas Especialistas','Trilhas de nível especialista')): s=s.replace(a,b)
    for a,b in MAN['merged'].items(): s=re.sub(rf'/blog/{re.escape(a)}(?=[/"#?])',f'/blog/{b}',s)
    if f=='trilhas/com-guia/index.html': s=com_guia(s)
    if f.startswith('trilhas/'): s=confere_cartoes(s.replace('href="#guias"','href="/guias/"'))
    s=re.sub(r'\s*<p class="hero-support-sub">.*?</p>','',s,flags=re.S)
    i=s.find('<div class="sticky-bar"')
    if i>0: s=s[:i]+corta(s,i,'div')[i:]
    if f=='equipamentos/guias/kit-primeiros-socorros-para-trilha/index.html':
        it=iter(['por-que','listas','peso','kit-pronto','armazenamento','treinamento']); s=re.sub(r'<h2>(?!Perguntas)',lambda m:f'<h2 id="{next(it)}">',s)
    if f=='guias/ativar-perfil/index.html': s=ativar(sem_comentarios(s))
    if f=='privacidade/index.html':
        s,n=WIKI_A.subn('<li><strong>Fotos e fontes:</strong> as fotos das trilhas e as letras do site ficam nos servidores do próprio Trekko. O seu navegador não precisa se conectar ao Wikimedia Commons nem ao Google Fonts para abrir as páginas. Autores e licenças das fotos: <a href="/creditos-das-imagens/" style="color:var(--primary)">Créditos das imagens</a>.</li>',s); assert n==1
    return s
def lista():
    out=[]
    for f in sorted(glob.glob(BASE+'**/*.html',recursive=True)):
        r=f[len(BASE):]; s=rd(r)
        if len(s)<3500 or r in('index.html','404.html','blog.html','trilhas.html','guias/index.html','creditos-das-imagens/index.html','sobre/index.html','equipamentos/index.html','equipamentos/como-escolhemos/index.html','equipamentos/guias/index.html','equipamentos/comparativos/index.html','admin/index.html','go/index.html','redefinir-senha/index.html') or r.startswith('blog/'): continue
        out.append(r)
    return out
def roda():
    n=0; avisos=[]
    for f in lista():
        s=rd(f); m=re.match(r'trilha/([a-z0-9-]+)/index.html',f)
        if m and m.group(1) in TSL: s=ficha(troca_wiki(s),m.group(1))
        s=veste(politica(s,f),f)
        if s.count('class="tkh"')!=1 or s.count('class="tkf"')!=1: avisos.append(f)
        if 'wikimedia.org/wikipedia' in s: avisos.append('wiki '+f)
        wr(f,s); n+=1
    # favoritos v2: endereço com barra e cor da marca
    j=rd('assets/trekko-favoritos-v1.js').replace("'/perfil?'","'/perfil/?'"); wr('assets/trekko-favoritos-v2.js',cores(j))
    print('paginas vestidas:',n,'avisos:',avisos)
if __name__=='__main__': roda()
