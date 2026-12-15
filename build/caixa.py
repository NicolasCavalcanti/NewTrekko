# -*- coding: utf-8 -*-
"""Títulos em caixa normal (como se escreve em português): só a primeira letra e os nomes próprios em maiúscula."""
import re,glob,html,collections,json
BASE='/home/claude/work/base/'
LIG=r'(?:de|da|do|das|dos|e|del|la|el|x|–|/|à|ao)'
MAI=r"[A-ZÀ-Ý][\wÀ-ÿ'’-]*"
def texto(s):
    b=s[s.find('<body'):]; b=re.sub(r'(?is)<(script|style|header|footer|nav|h[1-6]|button|title)\b.*?</\1>|<!--.*?-->',' ',b)
    P=re.findall(r'<(?:p|li|td|dd)\b[^>]*>(.*?)</(?:p|li|td|dd)>',b,re.S); return [re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',p))).strip() for p in P]
CORPO=[]
for f in glob.glob(BASE+'**/*.html',recursive=True):
    s=open(f,encoding='utf-8').read()
    if len(s)>3500: CORPO+=texto(s)
CORPO=list(dict.fromkeys(CORPO)); MAIUSC=collections.Counter(); MINUSC=collections.Counter(); FRASES=collections.Counter()
for p in CORPO:
    for m in re.finditer(r"(?<=[a-zà-ÿ0-9,;)”\"] )([A-Za-zÀ-ÿ][\wÀ-ÿ'’-]*)",p):
        w=m.group(1); (MAIUSC if w[0].isupper() else MINUSC)[w.lower()]+=1
    for m in re.finditer(rf"(?<=[a-zà-ÿ0-9,;(“\"] ){MAI}(?: (?:{LIG} )?{MAI})+",p): FRASES[m.group(0)]+=1
NOMES=set('''Trekko Brasil Amazônia Cerrado Caatinga Pampa Pantanal Mata Atlântica Nordeste Sudeste Sul Norte Centro-Oeste Wikiloc AllTrails CADASTUR Cadastur ICMBio Google Amazon GPS Uber Airbnb Inmet INMET Trekking'''.split())
NOMES|=set('Android Brotas Intervales Linhares Garopaba Uiramutã PLBs Cb Ceará Pernambuco Bahia Piauí Maranhão Cristo Juqueri Araripe Cretáceo Juquery Biribiri Paranapiacaba Bauzinho Petrópolis Teresópolis'.split()); NOMES.discard('Trekking'); NOMES.discard('Sul'); NOMES.discard('Norte')
FIXAS=['Mata Atlântica','Leave No Trace','Deixe Nenhum Rastro','Serra Gaúcha','Costa Verde','Pedra da Mina','Alto Paraíso de Goiás','Alto Paraíso','Floresta Amazônica','Floresta da Tijuca','Floresta Nacional','Rio Grande do Sul','Rio de Janeiro','São Paulo','Minas Gerais','Espírito Santo','Santa Catarina','Mato Grosso do Sul','Mato Grosso','Parque Nacional','Parque Estadual','Chapada Diamantina','Chapada dos Veadeiros','Chapada dos Guimarães','Chapada do Araripe','Serra da Mantiqueira','Serra da Canastra','Serra dos Órgãos','Serra Fina','Serra Geral','Pico da Bandeira','Pico Paraná','Pico dos Marins','Pico das Agulhas Negras','Agulhas Negras','Monte Roraima','Pedra do Baú','Pedra Azul','Pedra da Gávea','Pedra do Sino','Forno Grande','Ilha do Mel','Ilha Grande','Praia do Rosa','Cânion Itaimbezinho','Cânion Fortaleza','Vale do Pati','Vale do Capão','Vale da Lua','Morro Dois Irmãos','Morro do Pai Inácio','Baía do Sancho','Fernando de Noronha','Lençóis Maranhenses','Cachoeira da Fumaça','Cachoeira do Buracão','Gruta do Lapão','Gruta do Lago Azul','Cambará do Sul','São Bento do Sapucaí','Alto Caparaó','Nascer do Sol','Minas','Circuito 5 Lagos','Ministério do Turismo','Corpo de Bombeiros','SAMU','Região Sul','Região Nordeste','Região Norte','Região Sudeste','Região Centro-Oeste']
FIXAS.remove('Nascer do Sol')
FIXAS+=['Petzl Actik Core','Black Diamond Spot 400-R','Petzl Tikka Core','Petzl Tikka','Deuter Futura Pro 40','CamelBak Eddy+','Nalgene Wide Mouth 1 L','Platypus Platy 2 L','Salomon X Ultra 4 GTX','Merrell Moab 3 Mid Waterproof','KEEN Targhee III Mid Waterproof','HOKA Speedgoat 6','Personal Locator Beacon','Osprey Stratos 36','Nautika Intruder 60L','Black Diamond Trail Back','LEKI Legacy FX TA','LEKI Khumbu Lite','Cascade Mountain Tech','Mountain Forecast','Cachoeira Santa Bárbara','Mirante da Janela','Zona Norte','Parque Estadual Intervales','Circuito das Hortências','Circuito das Hortênsias','Campos do Jordão','Trilha da Represa do Juqueri','Franco da Rocha','Poço Encantado','Poço Azul','Grande Sertão Veredas','Circuito da Penitência','Presidente Figueiredo','Trilha Nova Brasília','Nova Brasília','Farol das Conchas','Reserva Natural Vale','Parque Estadual de Vila Velha','Vila Velha','Buraco do Padre','Sawyer Squeeze','Sawyer Mini','Pedra Branca','Região dos Lagos','Praia do Aventureiro','Caminho do Ouro','Praia do Sono','Pedra Selada','Serra do Itajaí','Rota da Neve','Trilha das Praias','Shopee Afiliados','ML Afiliados','AliExpress Portals','Parque Serra Geral','APA das Dunas','Angra dos Reis','Vista Chinesa','Pedra Bonita','Campos Gerais','Guia de Turismo','Parque Nacional das Sempre-Vivas','Cachoeira Véu de Noiva','Mercado Livre','Shopee Brasil','Caminho dos Escravos','Cascatinha Taunay','Horto Florestal','Parque Lage','Travessia Petrópolis–Teresópolis','Petrópolis–Teresópolis','Alto do Capim Amarelo','Pico dos Três Estados','Três Estados']
TRI=json.load(open(BASE+'data/trails.json',encoding='utf-8')); TRI=TRI if isinstance(TRI,list) else next(v for v in TRI.values() if isinstance(v,list))
for t in TRI:
    for k in('name','city','park','region'):
        for x in re.split(r'\s*[—/+]\s*',str(t.get(k) or '')):
            if len(x)>3: FIXAS.append(x)
FR=set(FIXAS)|{k for k,v in FRASES.items() if v>=2}
PEQ=set('de da do das dos e a o as os em na no nas nos um uma para por com sem que ou se ao à aos às sua seu suas seus'.split())
COMUNS=set('paraíso serra mata pico parques nacionais parque estaduais gerais geral sul norte leste oeste via ferrata vale trilha trilhas cânion cânions praia praias cachoeira cachoeiras gruta monte morro pedra rio ilha chapada travessia circuito guia guias expert hiking trekking regional nacional internacional natural cultural'.split())
def proprio(w):
    l=w.lower()
    if l in COMUNS: return False
    if w in NOMES: return True
    if re.search(r'\d',w) or (len(w)>1 and w.isupper()) or re.search(r'[a-zà-ÿ][A-Z]',w): return True
    a,b=MAIUSC[l],MINUSC[l]; return a>=2 and a>2*b
TROCA=[('dentro do rio','dentro do Rio'),('pulmão do rio','pulmão do Rio'),('trilhas no rio','trilhas no Rio'),('a partir do rio','a partir do Rio'),('da chapada','da Chapada'),('e a chapada','e a Chapada'),('praia de Lopes Mendes','Praia de Lopes Mendes'),('serra da Bocaina','Serra da Bocaina'),('Norte a sul','Norte a Sul'),('ceará/Pernambuco','Ceará/Pernambuco'),('Parques Nacionais','parques nacionais'),('— chapada, cachoeiras','— chapadas, cachoeiras'),('a jóia do Sul','a joia do Sul'),('difícils','difíceis'),('Trilhas moderados','Trilhas moderadas'),('acampamento Sul','acampamento sul'),('litoral à Serra','litoral à serra'),('mar e Mata','mar e mata'),('Serra capixaba','serra capixaba'),('Via Ferrata','via ferrata'),('zona norte','Zona Norte'),('rosa Norte','Rosa Norte'),('do sul','do Sul'),('no sul','no Sul'),('mais selvagem do sul','mais selvagem do Sul'),('o topo do leste','o topo do Leste'),('litoral sul','litoral sul')]
def frase(t):
    """Converte 'Como Começar no Trekking' em 'Como começar no trekking'."""
    tk=re.split(r'(\s+)',t); pal=tk[0::2]; esp=tk[1::2]; out=[]; i=0; ini=True
    limpa=lambda w:re.sub(r"^[^\wÀ-ÿ]+|[^\wÀ-ÿ]+$",'',w)
    while i<len(pal):
        w=pal[i]; c=limpa(w)
        if not c: out.append(w); ini=ini or bool(re.search(r'[.!?|]$',w)); i+=1; continue
        n=0
        if c[0].isupper():
            for k in range(min(8,len(pal)-i),1,-1):
                f=' '.join(pal[i:i+k]); g=re.sub(r"^[^\wÀ-ÿ]+|[^\wÀ-ÿ]+$",'',f)
                if g in FR and not re.search(r'[:?!.,;]\s',f): n=k; break
        if n: out+=pal[i:i+n]; i+=n; ini=bool(re.search(r'[.!?]["”)]?$',pal[i-1])); continue
        if c[0].isupper() and not ini and not proprio(c):
            p=w.index(c[0]); w=w[:p]+c[0].lower()+w[p+1:]
            if '-' in c: w=re.sub(r'-([A-ZÀ-Ý])(?=[a-zà-ÿ])',lambda m:'-'+m.group(1).lower(),w)
        out.append(w); ini=bool(re.search(r'[.!?]["”)]?$',w)) and c.lower() not in('vs','ex','km','aprox'); i+=1
    r=''.join(a+b for a,b in zip(out,esp+['']))
    for a,b in TROCA: r=r.replace(a,b)
    r=r.replace('jóia','joia'); return r[:1].upper()+r[1:] if t[:1].isupper() else r

TAG=re.compile(r'(?is)(<h([1-4])\b[^>]*>)(.*?)(</h\2>)')
limpo=lambda x:re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',x))).strip()
def _nos(x):
    """Aplica frase() ao texto de um título, mesmo com etiquetas no meio."""
    p=re.split(r'(<[^>]+>)',x); nos=[i for i in range(0,len(p),2) if p[i].strip()]
    if not nos: return x
    tam=[len(html.unescape(p[i])) for i in nos]; j=''.join(html.unescape(p[i]) for i in nos); k=frase(j)
    if len(nos)==1: p[nos[0]]=html.escape(k,quote=False) if k!=j else p[nos[0]]; return ''.join(p)
    if len(k)!=len(j): return x
    c=0
    for i,n in zip(nos,tam): p[i]=html.escape(k[c:c+n],quote=False); c+=n
    return ''.join(p)
def pagina_em_frase(s):
    mud={}
    def h(m):
        n=_nos(m.group(3)); a,b=limpo(m.group(3)),limpo(n)
        if a!=b: mud[a]=b
        return m.group(1)+n+m.group(4)
    i=s.find('<body'); head,body=TAG.sub(lambda m:m.group(0),s[:i]),TAG.sub(h,s[i:])
    for a,b in mud.items(): body=body.replace('>'+html.escape(a,quote=False)+'<','>'+html.escape(b,quote=False)+'<')
    head=re.sub(r'(?s)(<title>)(.*?)(</title>)',lambda m:m.group(1)+html.escape(frase(html.unescape(m.group(2).strip())),quote=False)+m.group(3),head)
    head=re.sub(r'((?:property="og:title"|name="twitter:title")\s+content=")([^"]*)(")',lambda m:m.group(1)+html.escape(frase(html.unescape(m.group(2))),quote=True)+m.group(3),head)
    def ld(m):
        try: j=json.loads(m.group(2))
        except Exception: return m.group(0)
        def anda(n):
            if isinstance(n,dict):
                for k,v in n.items():
                    if k in('headline','name') and isinstance(v,str) and n.get('@type') not in('Organization','Person','Brand','Product','Place','TouristAttraction','Country'): n[k]=frase(v)
                    else: anda(v)
            elif isinstance(n,list):
                for v in n: anda(v)
        anda(j); return m.group(1)+json.dumps(j,ensure_ascii=False,separators=(',',':'))+m.group(3)
    L=r'(?s)(<script type="application/ld\+json">)(.*?)(</script>)'
    return re.sub(L,ld,head)+re.sub(L,ld,body)
def emails(s):
    """Marca os e-mails para a Cloudflare não trocar por /cdn-cgi/l/email-protection, que dá 404 para robô."""
    s=re.sub(r'<!--/?email_off-->','',s); L,R='<!--email_off-->','<!--/email_off-->'; partes=re.split(r'(?is)(<(?:script|style|textarea|title)\b.*?</(?:script|style|textarea|title)>|<a\b[^>]*href="mailto:[^"]*"[^>]*>.*?</a>|<[^>]+>)',s)
    for i,x in enumerate(partes):
        if not x: continue
        if re.match(r'(?is)<a\b[^>]*href="mailto:',x): partes[i]=L+x+R
        elif x[0]!='<': partes[i]=re.sub(r'[\w.+-]+@[\w-]+(?:\.[a-z]{2,})+',lambda m:L+m.group(0)+R,x)
    return ''.join(partes)
def roda(out):
    n=0
    for f in glob.glob(out+'**/*.html',recursive=True):
        s=open(f,encoding='utf-8').read()
        if len(s)<1500: continue
        r=pagina_em_frase(s)
        if r!=s: open(f,'w',encoding='utf-8').write(r); n+=1
    print('titulos em caixa normal:',n,'paginas')
if __name__=='__main__':
    O='/home/claude/newtrekko/'; roda(O); n=0
    for f in glob.glob(O+'**/*.html',recursive=True):
        t=open(f,encoding='utf-8').read(); r=emails(t)
        if r!=t: open(f,'w',encoding='utf-8').write(r); n+=1
    print('e-mails marcados:',n,'paginas')
