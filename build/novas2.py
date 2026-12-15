# -*- coding: utf-8 -*-
"""Início, trilhas, guias, sobre, 404, telas do app e créditos."""
import json,re,html,glob,collections
from comum import *
from novas import *
MESES=['Janeiro','Fevereiro','Março','Abril','Maio','Junho','Julho','Agosto','Setembro','Outubro','Novembro','Dezembro']
R=lambda a,b:list(range(a,b+1)) if a<=b else list(range(a,13))+list(range(1,b+1))
# Época indicada na ficha de cada trilha (campo "melhor época"), em meses
EPOCA={1:R(12,3),2:R(4,10),3:R(5,9),4:R(4,10),5:R(4,10),6:R(3,11),7:R(1,12),8:R(4,9),9:R(3,7),10:R(5,9),11:R(5,9),12:R(1,3),13:R(6,8),14:R(5,10),15:R(8,10),16:R(9,3),17:R(5,10),18:R(5,9),19:R(5,9),20:R(5,9),21:R(4,9),40:R(4,9),41:R(4,10),42:R(4,9),43:R(1,12),45:R(4,10),46:R(3,11),47:R(4,10),48:R(11,1),49:R(5,9),50:R(4,10)}
CURTO={2:'Petrópolis–Teresópolis',3:'Vale da Lua e Saltos',6:'Itaimbezinho, Rio do Boi',7:'Trilha das Praias, Rosa',8:'Serra Fina',10:'Circuito 5 Lagos',13:'Lençóis Maranhenses',15:'Baía do Sancho',17:'Pedra do Sino',18:'Cachoeiras da Chapada dos Guimarães',19:'Agulhas Negras',20:'Vale do Pati',21:'Itaimbezinho, borda',41:'Vale do Capão',46:'Superagui',47:'Pico do Caraça',48:'Gruta do Lago Azul'}
assert set(EPOCA)==set(TID)
N=len(TRILHAS); NUF=len(PORUF)
def confere_epoca():
    """Mostra o texto da ficha ao lado dos meses, para conferência."""
    for i,m in sorted(EPOCA.items()): print(i,TID[i]['name'],'|',TID[i]['bestSeason'],'|',m)
def opcoes(L,vazio): return f'<option value="">{vazio}</option>'+''.join(f'<option value="{v}">{n}</option>' for v,n in L)
def campo_uf(vazio='Qualquer estado',todos=False,id_='uf'):
    L=sorted(((u,UF[u]) for u in (UF if todos else PORUF)),key=lambda x:x[1].translate(str.maketrans('áâãéêíóôõúç','aaaeeiooouc'))); return f'<div class="tk-campo"><label for="{id_}">Estado</label><select id="{id_}" name="uf">{opcoes(L,vazio)}</select></div>'
def campos_trilha():
    return (campo_uf()+f'<div class="tk-campo"><label for="nivel">Nível</label><select id="nivel" name="nivel">{opcoes(NIVEL.items(),"Qualquer nível")}</select></div>'
      f'<div class="tk-campo"><label for="mes">Mês da viagem</label><select id="mes" name="mes">{opcoes([(i+1,m) for i,m in enumerate(MESES)],"Qualquer mês")}</select></div>')
def calendario(ids,titulo):
    cab=''.join(f'<th scope="col" data-m="{i+1}"><abbr title="{m}" style="text-decoration:none">{m[0]}</abbr></th>' for i,m in enumerate(MESES)); l=''
    for i in ids:
        t=TID[i]; me=EPOCA[i]
        l+=f'<tr><th scope="row"><a href="/trilha/{t["slug"]}/">{E(CURTO.get(i,t["name"]))}</a><span class="tk-so">, melhor época: {E(t["bestSeason"][:1].lower()+t["bestSeason"][1:])}</span></th>'+''.join(f'<td data-m="{m}"{" class="+chr(34)+"s"+chr(34) if m in me else ""}></td>' for m in range(1,13))+'</tr>'
    return f'<table class="tkc"><caption>{titulo}</caption><thead><tr><th scope="col"><span class="tk-so">Trilha</span></th>{cab}</tr></thead><tbody>{l}</tbody></table>'
def link_uf(u):
    L=PORUF[u]; return HUB.get(u) or (f'/trilha/{L[0]["slug"]}/' if len(L)==1 else f'/trilhas?uf={u}')
TEMAS=[('/trilhas/para-iniciantes/','Para iniciantes'),('/trilhas/com-cachoeira/','Com cachoeira'),('/trilhas/cerrado/','No Cerrado'),('/trilhas/moderado/','Nível moderado'),('/trilhas/dificil/','Nível difícil'),('/trilhas/com-guia/','Com guia obrigatório'),('/trilhas/parques/parque-nacional-da-chapada-diamantina/','Chapada Diamantina')]
def temas(): return '<ul class="tk-assuntos">'+''.join(f'<li><a href="{u}">{n}</a></li>' for u,n in TEMAS)+'</ul>'
ENTRA='''<script>(function(){try{var h=location.hash,q=location.search;if(/(^|[#&])type=recovery(&|$)/.test(h)){location.replace('/redefinir-senha/'+h);return}if(/(^|[#&])(access_token|error_description)=/.test(h)||/[?&](code|entrar|cadastrar)=/.test(q))location.replace('/perfil/'+q+h)}catch(e){}})();</script>
'''
ORG={'@type':'Organization','@id':SITE+'/#organization','name':'Trekko','url':SITE+'/','logo':{'@type':'ImageObject','url':SITE+'/android-chrome-512x512.png','width':512,'height':512},'description':'Fichas de trilhas brasileiras, guias práticos de trekking e busca de guias de turismo com registro no CADASTUR.','taxID':'62.286.383/0001-63','contactPoint':{'@type':'ContactPoint','contactType':'customer support','email':'contato@trekko.com.br','url':SITE+'/contato/','availableLanguage':'pt-BR'},'sameAs':['https://www.instagram.com/trekko.com.br/','https://www.tiktok.com/@trekko.com.br','https://www.youtube.com/@trekkooficial']}
def inicio():
    capa='travessia-petropolis-teresopolis-2'; dest=['travessia-vale-do-pati','trilha-cotovelo-vertice-itaimbezinho-cambara-do-sul-rs','morro-dois-irmaos','travessia-lencois-maranhenses','vale-da-lua-e-cachoeiras']
    norte=[i for i,t in sorted(TID.items(),key=lambda x:(['RR','MA','CE','PE','BA','GO','MT','MS'].index(x[1]['uf']) if x[1]['uf'] in('RR','MA','CE','PE','BA','GO','MT','MS') else 99,x[0])) if t['uf'] in('RR','MA','CE','PE','BA','GO','MT','MS')]
    sul=[i for i,t in sorted(TID.items(),key=lambda x:(['RJ','MG','ES','SP','PR','SC','RS'].index(x[1]['uf']) if x[1]['uf'] in('RJ','MG','ES','SP','PR','SC','RS') else 99,x[0])) if t['uf'] in('RJ','MG','ES','SP','PR','SC','RS')]
    assert len(norte)+len(sul)==N
    est=''.join(f'<li><a href="{link_uf(u)}">{UF[u]} <span>{len(L)} {"trilha" if len(L)==1 else "trilhas"}</span></a></li>' for u,L in PORUF.items())
    antes=[('Olhe a previsão na véspera e na manhã da trilha','Trovoada e chuva forte são motivo para adiar, principalmente em crista, cânion e travessia de rio.','previsao-tempo-trilha-como-usar','Como ler a previsão'),
           ('Avise alguém','Deixe com uma pessoa de confiança o roteiro, o horário de volta e o que fazer se você não der notícia.','seguranca-trilha-regras','As regras de segurança'),
           ('Saiba onde tem água','A ficha de cada trilha lista os pontos de água conhecidos. Mesmo assim, trate a água e saia com reserva.','hidratacao-trilha-quantos-litros','Quanta água levar'),
           ('Baixe o mapa antes','O sinal de celular some em boa parte das trilhas. Mapa offline e bateria extra resolvem.','orientacao-sem-gps-trilha','Orientação sem GPS'),
           ('Confirme as regras do parque','Ingresso, horário, limite de visitantes e exigência de guia mudam. Vale a informação da administração.','quando-obrigatorio-guia-trilhas-brasil','Quando o guia é obrigatório')]
    posts=['como-comecar-trekking-iniciante','o-que-levar-trilha-um-dia','preparo-fisico-trekking','bota-ou-tenis-trilha','trekking-criancas-guia-completo','trilhas-chapada-diamantina']
    c=f'''<main id="conteudo">
<section class="tki-abre">{foto_img(capa,'100vw',eager=True,alt='Caminhantes com mochila cargueira na Travessia Petrópolis–Teresópolis',maxw=1600)}
<p class="tki-cred">{credito(capa)}</p>
<div class="tki-dizer"><div class="tk-larg"><h1>O jeito mais simples de viver o trekking no Brasil</h1><p>São {N} trilhas em {NUF} estados, com distância, desnível, pontos de água, acampamento e a época certa para ir.</p></div></div></section>
<div class="tki-achar"><form class="tk-busca" action="/trilhas" method="get" aria-label="Achar uma trilha">{campos_trilha()}<button class="tk-botao" type="submit">Ver trilhas</button></form></div>
<section class="tk-larg tk-sec" aria-labelledby="comece"><div class="tk-sec-topo"><h2 id="comece">Comece por estas cinco</h2><p><a href="/trilhas">Ver as {N} trilhas</a></p></div>
<ul class="tki-mosaico">{''.join(cartao_trilha(TSL[s],sizes='(max-width: 1000px) 100vw, 1100px',maxw=1600) if n==0 else cartao_trilha(TSL[s]) for n,s in enumerate(dest))}</ul></section>
<section class="tk-faixa tk-sec" aria-labelledby="quando"><div class="tk-larg tki-quando"><div><div class="tki-intro"><h2 id="quando">Quando ir a cada trilha</h2><p>Chuva, frio e nível dos rios mudam tudo. As barras mostram os meses indicados na ficha de cada trilha.<span id="mes-atual"></span></p></div>
{calendario(norte,'Norte, Nordeste e Centro-Oeste')}</div>
{calendario(sul,'Sudeste e Sul')}</div></section>
<section class="tk-larg tk-sec" aria-labelledby="estados"><h2 id="estados">Trilhas por estado</h2><ul class="tki-estados" style="margin-top:1.25rem">{est}</ul>{temas()}</section>
<section class="tk-larg tk-sec" style="padding-top:0" aria-labelledby="antes"><div class="tki-antes">{figura('pico-da-bandeira-2','(max-width: 1000px) 100vw, 520px',prop='1/1').replace('<img ','<img style="object-position:74% 50%" ')}
<div><h2 id="antes">Antes de sair de casa</h2><ul class="tki-lista">{''.join(f'<li><strong>{a}</strong>{b} <a href="/blog/{s}/">{l}</a>.</li>' for a,b,s,l in antes)}</ul></div></div></section>
<section class="tk-faixa tk-sec" aria-labelledby="ler"><div class="tk-larg"><div class="tk-sec-topo"><h2 id="ler">Para quem está se preparando</h2><p><a href="/blog">Ver os {len(POSTS)} artigos do blog</a></p></div>
<ul class="tk-grade tk-grade--3">{''.join(cartao_post(s) for s in posts)}</ul></div></section>
<section class="tki-guia tk-sec" aria-labelledby="guia"><div class="tk-larg"><div><h2 id="guia">Vai com guia?</h2><p>Busque guias de turismo na base pública do CADASTUR, o cadastro do Ministério do Turismo, por estado, cidade e validade do registro. Você combina direto com o profissional.</p><p><a href="/blog/guia-cadastur-como-encontrar/">Como escolher um bom guia</a></p></div>
<form class="tk-busca" action="/guias/" method="get" aria-label="Buscar guias">{campo_uf('Escolha o estado',True,'uf-guia')}<div class="tk-campo"><label for="cidade-guia">Cidade</label><input type="text" id="cidade-guia" name="cidade" autocomplete="off"></div><button class="tk-botao" type="submit">Buscar guias</button></form></div></section>
<section class="tk-larg tk-sec"><div class="tki-fim"><div><h2>De onde vêm os dados das fichas</h2><p>As fichas são escritas pela equipe do Trekko com base em fontes oficiais, como ICMBio, IBGE e administrações de parques, e em mapas e relatos publicados. Cada uma mostra o mês da revisão e as fontes consultadas.</p><p><a href="/politica-editorial/">Leia a política editorial</a></p></div>
<div><h2>Achou algo errado?</h2><p>Trilha muda: ponte cai, portaria fecha, regra é revista. Se você passou por lá e viu diferença, conte para a gente. A correção entra na ficha com a data.</p><p><a href="/contato/">Avisar sobre uma trilha</a></p></div></div></section>
</main>'''
    ld=[{'@context':'https://schema.org','@graph':[ORG,{'@type':'WebSite','@id':SITE+'/#website','url':SITE+'/','name':'Trekko','inLanguage':'pt-BR','publisher':{'@id':SITE+'/#organization'},'potentialAction':{'@type':'SearchAction','target':{'@type':'EntryPoint','urlTemplate':SITE+'/trilhas?q={search_term_string}'},'query-input':'required name=search_term_string'}}]}]
    wr('index.html',pagina('Trekko: trilhas e guias de trekking no Brasil',f'Ache sua próxima trilha: {N} fichas em {NUF} estados com distância, desnível, melhor época, água e acampamento. E guias com registro no CADASTUR.','/',c,'inicio',ld,antes=ENTRA,extra='<script defer src="/assets/trekko-trilhas-v1.js"></script>\n'))
def trilhas():
    q=collections.Counter(t['difficulty'] for t in TRILHAS); li=lambda L:'<ul>'+''.join(f'<li><a href="/trilha/{t["slug"]}/">{E(t["name"])}</a>: {E(FICHA[t["slug"]]["dist"])}, {E(FICHA[t["slug"]]["dur"])}</li>' for t in L)+'</ul>'
    cards=''.join(cartao_trilha(t,'h2',f' data-meses="{",".join(map(str,EPOCA[t["id"]]))}"') for t in TRILHAS)
    UFT={'BA':'As cinco trilhas baianas ficam na Chapada Diamantina. Dá para montar uma viagem só com elas: o Morro do Pai Inácio em uma manhã, a Cachoeira da Fumaça em um dia, a Gruta do Lapão saindo de Lençóis e o Vale do Pati com três dias ou mais.',
     'RJ':'A Serra dos Órgãos tem a Travessia Petrópolis–Teresópolis e a Pedra do Sino. O Itatiaia tem o Circuito 5 Lagos e as Agulhas Negras. Na capital, o Morro Dois Irmãos é curto, e a Pedra da Gávea pede preparo e atenção no trecho de rocha.',
     'MG':'O Pico da Bandeira, com 2.891 m, fica na divisa com o Espírito Santo. A Serra Fina segue pelas cristas da Mantiqueira, com pouca água pelo caminho. A Serra da Canastra reúne a nascente do São Francisco e a Cachoeira Casca d’Anta, e o Pico do Sol é o ponto mais alto do Caraça.',
     'RS':'Os cânions de Cambará do Sul podem ser vistos por cima e por dentro. As trilhas do Cotovelo e do Vértice seguem a borda do Itaimbezinho; a do Rio do Boi entra pelo fundo, com guia; e o Cânion Fortaleza tem mirantes e a Cachoeira do Tigre Preto.',
     'SP':'A Pedra do Baú, em São Bento do Sapucaí, termina em via ferrata, com equipamento e agendamento. O Pico dos Marins, em Piquete, tem subida longa e marcação pouco definida na parte alta: leve o traçado salvo no GPS.',
     'PR':'O Pico Paraná, com 1.877 m, é o ponto mais alto do Sul. No litoral, o Superagui é o oposto: caminhada plana até a Praia Deserta, com acesso só de barco.',
     'SC':'A Trilha das Praias sai da Praia do Rosa, em Imbituba, pelos costões da APA da Baleia Franca. De julho a novembro é temporada de baleias.',
     'RR':'O Monte Roraima fica na tríplice fronteira com Venezuela e Guiana. A subida turística sai de Paraitepuy, na Venezuela, com guia local.',
     'GO':'O Vale da Lua e os saltos do Rio Preto ficam perto de São Jorge, na Chapada dos Veadeiros.','MA':'A travessia dos Lençóis Maranhenses liga Atins a Santo Amaro pelas dunas, com pernoite nos oásis.','CE':'Em Paracuru, a trilha passa por dunas e lagoas perto do mar.','PE':'Em Fernando de Noronha, o caminho até a Baía do Sancho desce por escadas em frestas da falésia.','ES':'A Pedra Azul, na serra capixaba, tem trilha curta e íngreme até piscinas naturais na rocha.','MT':'O Circuito das Cachoeiras, na Chapada dos Guimarães, passa por seis quedas, com condutor credenciado.','MS':'A Gruta do Lago Azul, em Bonito, é visita guiada, com cerca de 60 metros de escadaria.'}
    assert set(UFT)==set(PORUF)
    est=''.join(f'<h3 id="estado-{u.lower()}">{UF[u]}</h3><p>{UFT[u]}</p>{li(L)}'+(f'<p><a href="{HUB[u]}">Ver o guia de trilhas {dict(BA="da Bahia",RJ="do Rio de Janeiro",MG="de Minas Gerais",RS="do Rio Grande do Sul")[u]}</a></p>' if u in HUB else '') for u,L in PORUF.items())
    ND={'easy':('dificuldade-iniciante','Pouco desnível ou percurso curto. São as melhores para quem está começando.'),'moderate':('dificuldade-moderado','Subidas curtas e íngremes ou um dia inteiro de caminhada. Pedem calçado com boa sola e algum preparo.'),'hard':('dificuldade-dificil','Muito desnível, trechos de rocha ou pernoite. Não são para a primeira vez.'),'expert':('dificuldade-especialista','Vários dias, mochila pesada e poucas saídas no meio do caminho. Pedem experiência em travessias; no Monte Roraima, o guia é obrigatório.')}
    niv=''.join(f'<h3 id="{ND[k][0]}">{NIVEL[k]} ({q[k]})</h3><p>{ND[k][1]}</p><p>{", ".join(f"""<a href="/trilha/{t["slug"]}/">{E(t["name"])}</a>""" for t in TRILHAS if t["difficulty"]==k)}.</p>' for k in NIVEL)
    c=f'''<main id="conteudo" class="tk-larg"><div class="tk-topo"><h1>Trilhas no Brasil</h1><p>{N} trilhas em {NUF} estados, do passeio de uma hora à expedição de uma semana. Filtre por estado, nível e mês e abra a ficha para ver água, acampamento, acesso e regras.</p></div>
<form class="tk-busca tkt-filtro" id="filtro-trilhas" action="/trilhas" method="get" aria-label="Filtrar trilhas">{campos_trilha()}<button class="tk-botao" type="submit">Filtrar</button></form>
<div class="tkt-conta"><span id="conta-trilhas" role="status">{N} trilhas</span><button type="button" id="limpar-trilhas" hidden>Limpar filtros</button></div>
<ul class="tk-grade" id="lista-trilhas">{cards}</ul>
<div class="tk-texto" style="padding:1rem 0 3.5rem">
<h2>Como escolher a sua trilha</h2>
<h3>Comece pelo seu fôlego</h3>
<p>O nível de cada ficha soma distância, desnível e tipo de terreno. Distância sozinha engana: o Morro Dois Irmãos tem só cerca de 3 km, mas é íngreme, enquanto as trilhas do Cotovelo e do Vértice somam 7,7 km quase planos na borda do Cânion Itaimbezinho.</p>
<p>Se você nunca fez trilha, escolha uma fácil e use o passeio para testar calçado, mochila e ritmo. O artigo <a href="/blog/como-comecar-trekking-iniciante/">como começar no trekking</a> explica o passo a passo.</p>
<h3>Veja a época</h3>
<p>Nas serras do Sudeste, o período indicado vai, em geral, de abril ou maio a setembro ou outubro, quando chove menos. Nos Lençóis Maranhenses, as lagoas dependem da chuva do primeiro semestre, e a travessia costuma ser feita de junho a agosto. No Monte Roraima, a janela vai de dezembro a março. O <a href="/#quando">calendário da página inicial</a> mostra os meses de todas.</p>
<h3>Confira acesso e regras</h3>
<p>Quatro trilhas da lista só podem ser feitas com guia ou condutor: Monte Roraima, Cânion Itaimbezinho pela Trilha do Rio do Boi, Circuito das Cachoeiras da Chapada dos Guimarães e Gruta do Lago Azul. Outras pedem agendamento ou reserva: a Pedra do Baú, a Pedra Azul e o pernoite na Travessia Petrópolis–Teresópolis, por exemplo. Ao Superagui só se chega de barco.</p>
<h3>Conte o tempo com folga</h3>
<p>As durações das fichas são estimativas e mudam com o ritmo do grupo, as paradas e o tempo. Some a estrada, saia cedo e tenha um horário-limite para dar meia-volta. O artigo <a href="/blog/como-escolher-trilha-segura-brasil/">como escolher uma trilha segura</a> traz um roteiro de checagem.</p>
<h2 id="por-estado">Trilhas por estado</h2>{est}
<h2 id="por-dificuldade">Trilhas por nível</h2>{niv}
<h2>Listas por tema</h2>{temas()}
</div></main>'''
    ld=[{'@context':'https://schema.org','@type':'ItemList','name':'Trilhas no Brasil','url':SITE+'/trilhas','numberOfItems':N,'itemListElement':[{'@type':'ListItem','position':i+1,'name':t['name'],'url':f'{SITE}/trilha/{t["slug"]}/'} for i,t in enumerate(TRILHAS)]}]
    wr('trilhas.html',pagina('Trilhas no Brasil por estado, nível e época | Trekko',f'{N} trilhas para trekking em {NUF} estados: Monte Roraima, Vale do Pati, Petrópolis–Teresópolis, cânions do Sul e mais. Veja distância, nível e melhor época.','/trilhas',c,'trilhas',ld,og='/images/fotos/monte-roraima-og.jpg' if FOTO['monte-roraima'].get('og') else None,extra='<script defer src="/assets/trekko-trilhas-v1.js"></script>\n'))
if __name__=='__main__': confere_epoca(); inicio(); trilhas(); print('inicio e trilhas ok')
