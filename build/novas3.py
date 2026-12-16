# -*- coding: utf-8 -*-
"""Guias, perfil do guia, telas do app, 404, app c1215a, dados e mapa do site."""
import json,re,html,glob,os,shutil,collections,subprocess,sys
from comum import *
from novas import *
from novas2 import *
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','tools')); import lgpd
# LGPD: a BASE é uma cópia antiga; sem esta consulta, quem pediu exclusão voltaria ao site a cada montagem.
G=lgpd.exigir().sem_excluidos(json.load(open(BASE+'data/guides.json',encoding='utf-8')))
BIT={'Guia Regional':1,'Excursão Nacional - Brasil / América do Sul':2,'Atrativo Natural':4,'Excursão Internacional':8,'Atrativo Cultural':16}
def bits(g): return sum(BIT.get(c,0) for c in set(g.get('categories') or []))
def dados_guias():
    """97 arquivos, pelo resto da divisão do número do CADASTUR por 97: o perfil e o cadastro baixam só o pedaço certo."""
    shutil.rmtree(OUT+'data/guia',ignore_errors=True); os.makedirs(OUT+'data/guia'); P=collections.defaultdict(dict); sem=collections.Counter()
    for g in G:
        bruto=str(g['cadasturNumber']).strip().strip('"'); n=re.sub(r'\D','',bruto); b=bits(g)
        if not b and g.get('categories'): sem[str(g['categories'])]+=1
        r=[g.get('name') or '',g.get('uf') or '',g.get('city') or '',str(g.get('validUntil') or '')[:10],b,1 if g.get('isDriverGuide') else 0]
        if g.get('isVerified') or bruto!=n: r+=[1 if g.get('isVerified') else 0]+([g.get('email') or '',g.get('phone') or '',g.get('website') or ''] if g.get('isVerified') else ['','',''])+([bruto] if bruto!=n else [])
        assert re.fullmatch(r'\d{5,14}',n),n; P[int(n)%97][n]=r
    for k,v in P.items(): json.dump(v,open(OUT+f'data/guia/{k}.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
    print('guias:',sum(len(v) for v in P.values()),'em',len(P),'arquivos; maior',max(os.path.getsize(OUT+f'data/guia/{k}.json') for k in P),'categorias fora do mapa:',dict(sem))
fmt=lambda n:f'{n:,}'.replace(',','.')
NOIDX='<script>(function(){if(location.search){var m=document.createElement("meta");m.name="robots";m.content="noindex,follow";document.head.appendChild(m)}})();</script>\n'
def guias():
    t=collections.Counter(); v=collections.Counter(); n=collections.Counter()
    for g in G:
        u=g.get('uf'); t[u]+=1; ok=str(g.get('validUntil') or '')[:10]>=HOJE; v[u]+=ok; n[u]+=bool(ok and bits(g)&4)
    T_,V_=sum(t.values()),sum(v.values()); lin=''.join(f'<tr><th scope="row"><a href="/guias/?uf={u}">{UF[u]}</a></th><td>{fmt(t[u])}</td><td>{fmt(v[u])}</td><td>{fmt(n[u])}</td></tr>' for u in sorted(UF,key=lambda u:-v[u]))
    obrig=', '.join(f'<a href="/trilha/{t_["slug"]}/">{E(t_["name"])}</a>' for t_ in TRILHAS if t_['guideRequired'])
    cat=opcoes([(4,'Atrativo natural'),(16,'Atrativo cultural'),(1,'Guia regional'),(2,'Excursão nacional'),(8,'Excursão internacional')],'Todas')
    c=f'''<main id="conteudo"><div class="tk-larg"><div class="tk-topo"><h1>Guias de turismo com registro no CADASTUR</h1><p>Busque entre {fmt(T_)} registros da base pública do Ministério do Turismo. Escolha o estado e, se quiser, a cidade. Quem tem a categoria “atrativo natural” aparece primeiro.</p></div>
<form class="tk-busca tkt-filtro" id="busca-guias" action="/guias/" method="get" aria-label="Buscar guias">{campo_uf('Escolha o estado',True,'uf')}
<div class="tk-campo"><label for="cidade">Cidade</label><input type="text" id="cidade" name="cidade" list="guias-cidades" autocomplete="off"><datalist id="guias-cidades"></datalist></div>
<div class="tk-campo"><label for="nome">Nome ou número do CADASTUR</label><input type="text" id="nome" name="nome" autocomplete="off"></div>
<div class="tk-campo"><label for="categoria">Categoria</label><select id="categoria" name="categoria">{cat}</select></div>
<label class="tk-marcar"><input type="checkbox" name="validos" checked> Só registros dentro da validade</label><button class="tk-botao" type="submit">Buscar guias</button></form>
<p class="tkg-aviso" id="guias-aviso" role="status"></p><ul class="tkg-lista" id="guias-lista"></ul><p class="tkg-mais"><button class="tk-botao tk-botao--vazado" type="button" id="guias-mais" hidden>Mostrar mais guias</button></p>
<noscript><p>A busca precisa de JavaScript. Sem ele, consulte o registro direto no <a href="https://cadastur.turismo.gov.br/" rel="noopener">portal do CADASTUR</a>.</p></noscript></div>
<div class="tk-larg"><div class="tk-texto" style="padding-bottom:3.5rem">
<h2>Antes de contratar</h2>
<ul><li><strong>Confira o registro no portal oficial.</strong> Pesquise o nome ou o número em <a href="https://cadastur.turismo.gov.br/" target="_blank" rel="noopener">cadastur.turismo.gov.br</a>. A base do Trekko é uma cópia e pode estar atrasada.</li>
<li><strong>Pergunte da trilha, não do currículo.</strong> Quantas vezes ele fez aquele percurso, em que época, com grupos de que tamanho.</li>
<li><strong>Peça o plano para quando der errado.</strong> Primeiros socorros, comunicação onde não há sinal, rota de saída e ponto de apoio.</li>
<li><strong>Combine por escrito.</strong> Valor, o que está incluído, equipamento, transporte, número máximo de pessoas e o que acontece se o tempo fechar.</li></ul>
<p>Os artigos <a href="/blog/guia-cadastur-como-encontrar/">como encontrar um guia confiável</a> e <a href="/blog/quanto-custa-contratar-guia-trekking-brasil/">quanto custa contratar um guia</a> detalham cada ponto.</p>
<h2>Quando o guia é obrigatório</h2>
<p>Quem decide é o órgão que administra a área. Entre as trilhas do Trekko, quatro só podem ser feitas com guia ou condutor: {obrig}. Nas outras, a contratação é opcional, mas faz diferença em travessia, montanha e lugar sem sinal de celular. Veja também <a href="/blog/quando-obrigatorio-guia-trilhas-brasil/">quando o guia é obrigatório no Brasil</a>.</p>
<h2>O que é o CADASTUR</h2>
<p>É o cadastro do Ministério do Turismo para quem trabalha com turismo. Para guias, o registro é condição para exercer a profissão, prevista na Lei nº 8.623, de 1993, e depende do curso técnico de guia de turismo. Cada registro tem categoria e data de validade.</p>
<p>As categorias dizem onde e com o que o guia atua: no próprio estado (regional), em viagens pelo Brasil e América do Sul (excursão nacional), para fora (excursão internacional) ou com conhecimento especializado em um tipo de atrativo, natural ou cultural. Para trilha, procure quem tem “atrativo natural” ou experiência comprovada no percurso.</p>
<h2>Guias por estado</h2>
<table class="tkg-tabela"><thead><tr><th scope="col">Estado</th><th scope="col">Registros</th><th scope="col">Dentro da validade</th><th scope="col">Válidos com “atrativo natural”</th></tr></thead><tbody>{lin}</tbody></table>
<p style="margin-top:1rem">No total, {fmt(V_)} dos {fmt(T_)} registros estavam dentro da validade em 15/12/2026. Contagem feita pelo Trekko sobre a cópia da base pública do CADASTUR usada nesta busca.</p>
<h2>De onde vêm os dados</h2>
<p>Os registros foram importados da base pública do CADASTUR e não passaram por verificação individual do Trekko. Telefone e e-mail só aparecem quando o próprio guia ativa o perfil. Quem está na lista pode <a href="/remocao-ou-atualizacao-de-dados/">corrigir ou remover os dados</a>. As regras completas estão na <a href="/politica-de-guias/">política de guias</a>.</p>
<h2>Você é guia?</h2>
<p>Ative o seu perfil de graça para mostrar onde você atua, suas especialidades e como prefere ser chamado. O cliente fala direto com você.</p>
<p><a class="tk-botao" href="/guias/ativar-perfil/">Ativar meu perfil</a></p></div></div></main>'''
    ld=[{'@context':'https://schema.org','@type':'WebPage','@id':SITE+'/guias/','url':SITE+'/guias/','name':'Guias de turismo com registro no CADASTUR','inLanguage':'pt-BR','publisher':{'@id':SITE+'/#organization','@type':'Organization','name':'Trekko'},'breadcrumb':{'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Início','item':SITE+'/'},{'@type':'ListItem','position':2,'name':'Guias','item':SITE+'/guias/'}]}}]
    wr('guias/index.html',pagina('Guias de turismo com registro no CADASTUR | Trekko',f'Busque guias de turismo por estado, cidade e validade do registro em uma base de {fmt(T_)} registros públicos do CADASTUR. Contato direto, sem intermediário.','/guias/',c,'guias',ld,ads=False,extra=NOIDX+'<script defer src="/assets/trekko-guias-v1.js"></script>\n'))
    # perfil do guia
    c='''<main id="conteudo" class="tk-larg"><nav class="tk-migalha" aria-label="Caminho da página"><ol><li><a href="/">Início</a></li><li><a href="/guias/">Guias</a></li><li aria-current="page">Perfil</li></ol></nav>
<div id="guia" class="tkg-perfil" aria-live="polite"><h1 id="guia-nome">Perfil do guia</h1><p id="guia-aviso">Carregando o registro…</p><div id="guia-dados" hidden></div></div>
<noscript><p>Esta página precisa de JavaScript para abrir o registro. Você também pode consultar o número no <a href="https://cadastur.turismo.gov.br/" rel="noopener">portal do CADASTUR</a>.</p></noscript></main>'''
    wr('guia/index.html',pagina('Perfil de guia de turismo | Trekko','Registro de guia de turismo na base pública do CADASTUR: número, validade, cidade e categorias.',None,c,'guias',ads=False,robots='noindex, follow',extra='<script defer src="/assets/trekko-guia-v1.js"></script>\n'))
    print('guias ok',T_,V_)
APP=lambda:f'''<link rel="stylesheet" href="/assets/index-CKkMVUOE.css">
{CSS}
<script src="/assets/trekko-spa-guard-v3.js"></script>
<script type="module" src="/assets/trekko-pay-{VER}.js"></script>
<script type="module" src="/assets/index-DSKK19TW-{VER}.js"></script>
<link rel="modulepreload" href="/assets/react-vendor-DViTTRkQ.js">
<link rel="modulepreload" href="/assets/radix-ui-D-C9zAgG.js">
'''
def telas():
    esp=lambda t:f'<div id="root" class="tk-app-espera"><p style="max-width:1160px;margin:0 auto;padding:3rem 1.25rem;font-family:Inter,system-ui,sans-serif;color:#4F5953">{t}</p></div><noscript><p style="padding:0 1.25rem 3rem">Esta página precisa de JavaScript.</p></noscript>'
    for f,tit,desc,antes in (('perfil/index.html','Meu perfil | Trekko','Entre na sua conta do Trekko para ver favoritos, reservas e dados do perfil.',''),('reservas/index.html','Minhas reservas | Trekko','Acompanhe as suas reservas de expedições no Trekko.',''),
      ('expedicao/index.html','Expedição | Trekko','Detalhes da expedição, vagas e inscrição.','<script>(function(){var p=new URLSearchParams(location.search),i=p.get("id");p.delete("id");p=p.toString();if(/^\\d+$/.test(i||""))history.replaceState(null,"","/expedicao/"+i+(p?"?"+p:"")+location.hash);else location.replace("/trilhas")})();</script>\n')):
        p=pagina(tit,desc,None,esp('Carregando…'),None,ads=False,robots='noindex, nofollow',antes=antes,classe='tk-app').replace(CSS+'\n',APP(),1)
        assert 'id="root"' in p; wr(f,p.replace('href="#conteudo">Pular','href="#root">Pular'))
    # 404: endereços do app viram páginas de verdade; o resto mostra ajuda
    ids=json.dumps({str(t['id']):t['slug'] for t in TRILHAS},separators=(',',':'))
    js=f'''<script>(function(){{var p=location.pathname,q=location.search,h=location.hash,m,T={ids};
if(/(^|[#&])type=recovery(&|$)/.test(h))return location.replace('/redefinir-senha/'+h);
if(m=p.match(/^\\/guia\\/(\\d+)\\/?$/))return location.replace('/guia/?n='+m[1]);
if(m=p.match(/^\\/expedicao\\/(\\d+)\\/?$/))return location.replace('/expedicao/?id='+m[1]+(q?'&'+q.slice(1):'')+h);
if((m=p.match(/^\\/trilha\\/(\\d+)\\/?$/))&&T[m[1]])return location.replace('/trilha/'+T[m[1]]+'/');
if(p==='/blog/'||p==='/trilhas/')return location.replace(p.slice(0,-1)+q+h);
if(m=p.match(/^\\/trilhas\\/([a-z-]+)/)){{var U={{"sao-paulo":"sp","santa-catarina":"sc","parana":"pr","goias":"go","maranhao":"ma","mato-grosso":"mt","mato-grosso-do-sul":"ms","espirito-santo":"es","pernambuco":"pe","roraima":"rr","ceara":"ce","rj":"rj","sp":"sp","sc":"sc","pr":"pr","go":"go"}};return location.replace('/trilhas'+(U[m[1]]?'#estado-'+U[m[1]]:''))}}
if(p.indexOf('/equipamentos/')===0&&p!=='/equipamentos/')return location.replace('/equipamentos/');
if(/\\.html$/.test(p))location.replace(p.slice(0,-5)+q+h)}})();</script>
'''
    c='''<main id="conteudo" class="tk-erro"><h1>Essa página não existe</h1><p>O endereço mudou ou foi digitado errado. Daqui dá para voltar ao caminho:</p>
<ul><li><a href="/trilhas">Ver as trilhas por estado, nível e mês</a></li><li><a href="/blog">Ler os artigos do blog</a></li><li><a href="/guias/">Buscar guias com registro no CADASTUR</a></li><li><a href="/">Ir para o início</a></li></ul><p>Chegou aqui por um link do próprio Trekko? <a href="/contato/">Avise a gente</a>.</p></main>'''
    wr('404.html',pagina('Página não encontrada | Trekko','O endereço não existe no Trekko. Veja as trilhas, o blog ou a busca de guias.',None,c,ads=False,robots='noindex, follow',antes=js))
    print('telas do app e 404 ok')
def app():
    """App com as mudanças de 15/12, em arquivos novos (sufixo próprio por causa do cache)."""
    A=OUT+'assets/'; n=0
    for f in glob.glob(BASE+'assets/*-c1209a.js'):
        s=open(f,encoding='utf-8').read().replace('-c1209a',f'-{VER}'); b=os.path.basename(f).replace('-c1209a',f'-{VER}')
        def t(a,x,k=1):
            nonlocal s
            assert s.count(a)==k,(b,s.count(a),a[:80]); s=s.replace(a,x)
        if b.startswith('Footer-'):
            i=s.index('function ea(){'); j=s.index('function sa(){'); k=s.index('export{',j)
            novo=('let __tkIni=null;function __tkAbrir(k){return __tkIni||(__tkIni={entrar:__tkParam("entrar"),cadastrar:__tkParam("cadastrar"),sair:__tkParam("sair")}),__tkIni[k]}'
              'function ea(){const[i,A1]=c.useState(()=>__tkAbrir("entrar")),[l,A2]=c.useState(()=>__tkAbrir("cadastrar")),{isAuthenticated:y,logout:S}=Xe(),'
              'n=v=>{__tkIni.entrar=v,A1(v)},u=v=>{__tkIni.cadastrar=v,A2(v)};'
              'c.useEffect(()=>{__tkAbrir("sair")&&(__tkIni.sair=!1,S())},[]);const f=()=>{u(!1),n(!0)},R=()=>{n(!1),u(!0)};'
              'return e.jsxs(e.Fragment,{children:[e.jsx(Os,{open:i&&!y,onOpenChange:n,onSwitchToRegister:R}),e.jsx(Gs,{open:l&&!y,onOpenChange:u,onSwitchToLogin:f})]})}function sa(){return null}')
            s=s[:i]+novo+s[k:]
            t('/^\\/trilha\\/[a-z0-9-]+\\/?$/','/^\\/(trilha\\/[a-z0-9-]+|expedicao\\/\\d+|reservas|perfil)\\/?$/',2)
            t('href:"/termos"','href:"/termos-de-uso/"',2); t('href:"/privacidade"','href:"/privacidade/"',2)
            a='const N=await fetch("/data/guides.json".replace("//","/"),{cache:"no-store"}),j=(N.ok?await N.json():[]).find(E=>String(E.cadasturNumber).replace(/\\D/g,"")===h);'
            t(a,'const N=await fetch("/data/guia/"+Number(h)%97+".json"),__j=N.ok?await N.json():{},__g=__j[h]||__j[h.replace(/^0+/,"")]||__j[("00000000000"+h).slice(-11)],j=__g&&{name:__g[0],uf:__g[1],city:__g[2],categories:["Guia Regional","Excursão Nacional","Atrativo Natural","Excursão Internacional","Atrativo Cultural"].filter((E,$)=>__g[4]&1<<$)};')
            t('Número CADASTUR não encontrado na base de guias certificados','Número não encontrado na cópia da base do CADASTUR que o Trekko usa. Confira os dígitos',s.count('Número CADASTUR não encontrado na base de guias certificados'))
        if b.startswith('index-DSKK'):
            t('const Md=()=>"/"','const Md=()=>"/perfil/?entrar=1&voltar="+encodeURIComponent(location.pathname)'); t('qc=["/trilha/","/blog/"]','qc=[]')
        if b.startswith('Profile-'):
            t('href:"/?entrar=1"','href:"/perfil/?entrar=1"'); t('window.location.href="/expedicao/"+__x.expedition_id','window.location.href="/expedicao/?id="+__x.expedition_id')
        if b.startswith('Profile-'): t('children:"Acesso restrito"','children:"Entre na sua conta"'); t('children:"Faça login para acessar seu perfil"','children:"Seus favoritos, reservas e dados ficam aqui."')
        if b.startswith('ExpeditionDetail-'): t('"Voltar para expedições"','"Ver as trilhas"',s.count('"Voltar para expedições"'))
        if b.startswith('Reservations-'): t('children:"Acesso Restrito"','children:"Entre na sua conta"'); t('Você precisa estar logado para ver suas reservas.','Assim você vê e acompanha as suas reservas de expedições.')
        if b.startswith('Reservations-'): t('href:"/",children:"Fazer Login"','href:"/perfil/?entrar=1&voltar=/reservas/",children:"Entrar"')
        if b.startswith('trekko-pay-'): t("window.location.href = '/expedicao/' + Number(i.expeditionId)","window.location.href = '/expedicao/?id=' + Number(i.expeditionId)")
        assert 'c1209a' not in s; open(A+b,'w',encoding='utf-8').write(s); n+=1
    g=rd('assets/trekko-spa-guard-v2.js'); a=g.index('  var APP_ROUTES = ['); z=g.index('];',a)+2
    g=g[:a]+"  var APP_ROUTES = [\n    /^\\/perfil\\/?$/,\n    /^\\/reservas\\/?$/,\n    /^\\/expedicao\\/[^/]+\\/?$/\n  ];"+g[z:]; g=g.replace('v1 — 08/12/2026','v3 — 15/12/2026'); wr('assets/trekko-spa-guard-v3.js',g)
    print('app:',n,'arquivos')
if __name__=='__main__': dados_guias(); guias(); telas(); app()
