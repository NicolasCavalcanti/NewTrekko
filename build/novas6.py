# -*- coding: utf-8 -*-
"""Fichas de trilha no layout comum: placa com os dados, texto, dúvidas, trilhas próximas e artigos."""
import json,re,html,math
from novas import *
LEIA={
'monte-roraima':'monte-roraima-guia-completo preparo-fisico-trekking quando-obrigatorio-guia-trilhas-brasil',
'travessia-petropolis-teresopolis':'travessia-petropolis-teresopolis-guia-completo planejamento-primeira-trilha-longa barraca-trekking-como-escolher',
'vale-da-lua-e-cachoeiras':'chapada-dos-veadeiros-cerrado-sagrado trilhas-goias-alto-paraiso hidratacao-trilha-quantos-litros',
'pedra-do-bau':'pedra-do-bau-guia-completo trilhas-faceis-sao-paulo melhores-trilhas-serra-da-mantiqueira',
'pico-da-bandeira':'pico-da-bandeira-guia-completo sistema-camadas-roupa-trekking melhores-trilhas-minas-gerais',
'canion-itaimbezinho':'canion-itaimbezinho-guia-completo melhores-trilhas-rs-canyons quando-obrigatorio-guia-trilhas-brasil',
'trilha-das-praias-rosa-norte-sul':'trilhas-santa-catarina trekking-criancas-guia-completo o-que-levar-trilha-um-dia',
'travessia-serra-fina':'travessia-serra-fina-mantiqueira planejamento-trilha-longo-curso-passo-a-passo orientacao-sem-gps-trilha',
'lencois-de-paracuru':'trilhas-nordeste-brasil hidratacao-trilha-quantos-litros orientacao-sem-gps-trilha',
'circuito-5-lagos-pedra-do-altar':'melhores-trilhas-serra-da-mantiqueira trilhas-inverno-como-se-preparar sistema-camadas-roupa-trekking',
'morro-do-pai-inacio':'trilhas-chapada-diamantina trilhas-nordeste-brasil o-que-levar-trilha-um-dia',
'cachoeira-da-fumaca':'trilhas-chapada-diamantina melhor-epoca-trilhas-brasil bota-ou-tenis-trilha',
'travessia-lencois-maranhenses':'trilhas-nordeste-brasil hidratacao-trilha-quantos-litros planejamento-trilha-longo-curso-passo-a-passo',
'morro-dois-irmaos':'trilhas-faceis-rio-de-janeiro corcovado-floresta-tijuca-trilhas seguranca-trilha-regras',
'fernando-de-noronha-baia-do-sancho':'trilhas-nordeste-brasil codigo-lnt-deixar-nenhum-rastro melhores-parques-nacionais-trekking-brasil',
'canion-fortaleza':'melhores-trilhas-rs-canyons canion-itaimbezinho-guia-completo previsao-tempo-trilha-como-usar',
'pedra-do-sino':'travessia-petropolis-teresopolis-guia-completo trilhas-faceis-rio-de-janeiro preparo-fisico-trekking',
'chapada-dos-guimaraes-circuito-cachoeiras':'quando-obrigatorio-guia-trilhas-brasil hidratacao-trilha-quantos-litros melhores-parques-nacionais-trekking-brasil',
'pico-das-agulhas-negras':'melhores-trilhas-serra-da-mantiqueira trilhas-inverno-como-se-preparar seguranca-trilha-regras',
'travessia-vale-do-pati':'trilhas-chapada-diamantina planejamento-trilha-longo-curso-passo-a-passo quanto-custa-contratar-guia-trekking-brasil',
'trilha-cotovelo-vertice-itaimbezinho-cambara-do-sul-rs':'canion-itaimbezinho-guia-completo melhores-trilhas-rs-canyons trekking-criancas-guia-completo',
'pico-parana-serra-do-ibitiraquire':'melhores-trilhas-parana preparo-fisico-trekking orientacao-sem-gps-trilha',
'chapada-diamantina-vale-do-capao':'trilhas-chapada-diamantina melhor-epoca-trilhas-brasil mochila-ideal-trilhas-1-2-3-dias',
'pico-dos-marins':'melhores-trilhas-serra-da-mantiqueira preparo-fisico-trekking hipotermia-trilha-prevencao-tratamento',
'gruta-do-lapao':'trilhas-chapada-diamantina como-escolher-trilha-segura-brasil como-escolher-tenis-trilha',
'serra-da-canastra':'melhores-trilhas-minas-gerais animais-perigosos-trilhas-brasil hidratacao-trilha-quantos-litros',
'parque-nacional-superagui':'melhores-trilhas-parana ilha-do-mel-trilhas-parana codigo-lnt-deixar-nenhum-rastro',
'pico-do-caraca':'melhores-trilhas-minas-gerais preparo-fisico-trekking animais-peconhentos-trilhas-brasileiras',
'lagoa-azul-bonito':'quando-obrigatorio-guia-trilhas-brasil trekking-criancas-guia-completo melhor-epoca-trilhas-brasil',
'pedra-azul':'trilhas-espirito-santo-guia-completo bota-ou-tenis-trilha trekking-criancas-guia-completo',
'pedra-da-gavea':'corcovado-floresta-tijuca-trilhas trilhas-faceis-rio-de-janeiro seguranca-trilha-regras'}
assert set(LEIA)==set(TSL),set(TSL)^set(LEIA)
for k,v in LEIA.items(): assert all(x in TIT for x in v.split()),(k,[x for x in v.split() if x not in TIT])
NV={'easy':'Nível fácil','moderate':'Nível moderado','hard':'Nível difícil','expert':'Nível especialista'}
AJUSTE={
'travessia-petropolis-teresopolis':{'Altitude':'até 2.224 m'},'canion-itaimbezinho':{'Altitude':''},'canion-fortaleza':{'Desnível':'pequeno'},
'pico-das-agulhas-negras':{'Pernoite':'na Parte Alta, com reserva no parque'},'travessia-vale-do-pati':{'Pernoite':'casas de moradores, que servem refeições; áreas de camping','Água':'Rio Pati e córregos ao longo do vale (tratar a água)'},
'pico-parana-serra-do-ibitiraquire':{'Desnível':'cerca de 1.300 m'},'pico-do-caraca':{'Pernoite':'hospedagem no Santuário do Caraça, com reserva'},
'monte-roraima':{'Pernoite':'acampamentos dos rios Tek ou Kukenán; acampamento base; abrigos sob rocha no platô'},
'trilha-das-praias-rosa-norte-sul':{'Melhor época':'o ano todo; baleias de julho a novembro'},'cachoeira-da-fumaca':{'Melhor época':'janeiro a março, quando há mais água'},
'parque-nacional-superagui':{'Pernoite':'campings na Barra do Superagui; dois pontos na Praia Deserta, para quem faz a travessia'},
'gruta-do-lapao':{'Água':'riachos próximos ao acesso (tratar a água)'},'serra-da-canastra':{'Desnível':'pequeno'}}
OUTRAS={'monte-roraima':'travessia-vale-do-pati travessia-serra-fina travessia-lencois-maranhenses','lencois-de-paracuru':'travessia-lencois-maranhenses fernando-de-noronha-baia-do-sancho morro-do-pai-inacio',
'fernando-de-noronha-baia-do-sancho':'lencois-de-paracuru travessia-lencois-maranhenses trilha-das-praias-rosa-norte-sul','travessia-lencois-maranhenses':'lencois-de-paracuru travessia-vale-do-pati fernando-de-noronha-baia-do-sancho',
'lagoa-azul-bonito':'chapada-dos-guimaraes-circuito-cachoeiras vale-da-lua-e-cachoeiras gruta-do-lapao','chapada-dos-guimaraes-circuito-cachoeiras':'vale-da-lua-e-cachoeiras lagoa-azul-bonito cachoeira-da-fumaca',
'vale-da-lua-e-cachoeiras':'chapada-dos-guimaraes-circuito-cachoeiras serra-da-canastra cachoeira-da-fumaca',
'pico-parana-serra-do-ibitiraquire':'parque-nacional-superagui trilha-das-praias-rosa-norte-sul pico-dos-marins','parque-nacional-superagui':'pico-parana-serra-do-ibitiraquire trilha-das-praias-rosa-norte-sul fernando-de-noronha-baia-do-sancho'}
def km(a,b):
    x=[math.radians(float(v)) for v in (a['lat'],a['lng'],b['lat'],b['lng'])]; h=math.sin((x[2]-x[0])/2)**2+math.cos(x[0])*math.cos(x[2])*math.sin((x[3]-x[1])/2)**2; return 12742*math.asin(math.sqrt(h))
def perto(t):
    if t['slug'] in OUTRAS: return 'Outras trilhas para conhecer',[TSL[x] for x in OUTRAS[t['slug']].split()]
    D=sorted((km(t,o),o['id']) for o in TRILHAS if o is not t); p=[i for d,i in D if d<=350][:3]; assert len(p)==3,(t['slug'],D[:4]); tit='Trilhas perto daqui' if D[2][0]<=150 else 'Outras trilhas na região'; return tit,[TID[i] for i in p]
def frase_(x): x=x.strip(); return x[:1].upper()+x[1:]
def baixo(x): return x[:1].lower()+x[1:]
def placa(t):
    f=FICHA[t['slug']]; L=[('Distância',f['dist']),('Desnível',f['ganho']),('Duração',f['dur'])]
    if (t.get('maxAltitude') or 0)>300: L.append(('Altitude','até '+f'{t["maxAltitude"]:,} m'.replace(',','.')))
    L.append(('Melhor época',re.sub(r'\b(Janeiro|Fevereiro|Março|Abril|Maio|Junho|Julho|Agosto|Setembro|Outubro|Novembro|Dezembro)\b',lambda m:m.group(1).lower(),baixo(t['bestSeason']).replace('Jul-Nov','julho a novembro'))))
    L.append(('Água','; '.join(baixo(x) if x.split()[0] in('Riacho','Riachos','Nascentes','Poças','Pontos','Lagoas','Lagos','Córregos','Arroios','Fontes','Pia','Sem') else x for x in t['waterPoints']) if t.get('waterPoints') else 'leve a sua'))
    if t.get('campingPoints'): L.append(('Pernoite','; '.join(t['campingPoints'])))
    L.append(('Entrada',t['entranceFee'])); L.append(('Guia','obrigatório' if t['guideRequired'] else 'recomendado; confirme a regra com os condutores de Lençóis' if t['slug']=='gruta-do-lapao' else 'opcional, mas recomendado' if t['difficulty'] in('hard','expert') else 'opcional'))
    aj=AJUSTE.get(t['slug'],{}); L=[(k,aj.get(k,v)) for k,v in L]; L=[(k,re.sub(r'^Gratuito','gratuita',re.sub(r'^Pago','paga',re.sub(r'^Não confirmado','valor não confirmado',v))) if k=='Entrada' else v) for k,v in L]
    return f'<aside class="tkt-placa" aria-label="Dados da trilha"><h2>{NV[t["difficulty"]]}</h2><dl>'+''.join(f'<div><dt>{a}</dt><dd>{E(frase_(b))}</dd></div>' for a,b in L if b)+'</dl></aside>'
def bloco(s,ident):
    i=s.find(f'id="{ident}"')
    if i<0: return ''
    i=s.rfind('<section',0,i); r=corta(s,i,'section'); return s[i:i+len(s)-len(r)]
def ficha_nova(t):
    f=f"trilha/{t['slug']}/index.html"; s=open(OUT+f,encoding='utf-8').read(); head=s[:s.find('<body')]
    tit=html.unescape(re.search(r'<title>(.*?)</title>',head,re.S).group(1)).strip(); desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"',head).group(1)); ld=[json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>',head,re.S)]
    hero=bloco(s,'trekko-hero'); sub=re.search(r'<p class="th-sub">(.*?)</p>',hero,re.S).group(1).strip(); sub=sub[:sub.rindex(' — ')].strip(); fav=re.search(r'<div class="th-fav" hidden>.*?</div>',hero,re.S).group(0)
    ed=bloco(s,'trekko-editorial'); corpo=ed[ed.index('>',ed.index('class="ei"'))+1:ed.index('<p class="ef-sources"')].strip(); fontes=re.search(r'<p class="ef-sources">(.*?)</p>',ed,re.S).group(1); rev=re.search(r'Ficha revisada pela Equipe Trekko em <strong>(.*?)</strong>',ed).group(1)
    corpo=corpo.replace('As rochas do maciço têm cerca de 1,8 bilhão de anos.','As rochas do maciço têm perto de 2 bilhões de anos.')
    plano=re.search(r'<ul>.*?</ul>',bloco(s,'trekko-plan'),re.S).group(0); faq=bloco(s,'trekko-faq'); faq=re.sub(r' item(?:scope|prop="[^"]*"|type="[^"]*")','',faq); duv=re.findall(r'<details>\s*<summary>(.*?)</summary>\s*(.*?)\s*</details>',faq,re.S); assert bool(faq)==bool(duv),t['slug']
    tp,pt=perto(t); hub={'BA':'bahia','MG':'mg','RJ':'rio-de-janeiro','RS':'rio-grande-do-sul'}.get(t['uf']); est=f'/trilhas/{hub}/' if hub else f'/trilhas#estado-{t["uf"].lower()}'
    d=''.join(f'<details><summary>{a.strip()}</summary>{b}</details>' for a,b in duv)
    c=(f'<main id="conteudo"><div class="tk-larg tkt-topo" id="trekko-hero"><nav class="tk-migalha" aria-label="Caminho da página"><ol><li><a href="/">Início</a></li><li><a href="/trilhas">Trilhas</a></li><li><a href="{est}">{UF[t["uf"]]}</a></li></ol></nav>'
      f'<h1>{E(t["name"])}</h1><p class="tkt-lugar">{E(lugar(t))}</p><p class="tkp-sub">{sub}</p><p class="tkp-meta"><span>Ficha revisada em {rev}</span><span><a href="/politica-editorial/">Como conferimos os dados</a></span></p>{fav}</div>'
      f'<div class="tk-larg">{figura(t["slug"],"(max-width: 1200px) 100vw, 1160px",eager=True,maxw=1600,prop="16/9")}</div>'
      f'<div class="tk-larg tkt-corpo">{placa(t)}<article class="tkp-corpo">{corpo}<h2>Antes de sair</h2>{plano}'+(f'<h2>Dúvidas comuns</h2><div class="tkt-duvidas">{d}</div>' if d else '')
      +f'<p class="tkt-fontes">{fontes}</p><aside class="tkp-autor"><p><strong>Aviso.</strong> Atividades ao ar livre envolvem riscos. O Trekko traz informação de referência e não se responsabiliza por acidentes, mudanças de tempo ou alterações na trilha. Confira as condições do local e avise alguém do seu roteiro.</p><p><a href="/aviso-de-responsabilidade/">Aviso de responsabilidade completo</a> e <a href="/contato/">avise se algo mudou na trilha</a>.</p></aside></article></div>'
      f'<section class="tk-mais" aria-labelledby="perto"><h2 id="perto">{tp}</h2><ul class="tk-grade tk-grade--3">{"".join(cartao_trilha(x,texto=False) for x in pt)}</ul></section>'
      f'<section class="tk-mais" aria-labelledby="leia"><h2 id="leia">Leia também</h2><ul class="tk-grade tk-grade--3">{"".join(cartao_post(x) for x in LEIA[t["slug"]].split())}</ul></section></main>')
    og=f'/images/fotos/{t["slug"]}-og.jpg'; og=og if os.path.isfile(OUT+og[1:]) else None
    wr(f,pagina(tit,desc,f'/trilha/{t["slug"]}/',c,'trilhas',ld,og=og,extra='<script defer src="/assets/trekko-favoritos-v2.js"></script>\n'))
if __name__=='__main__':
    for t in TRILHAS: ficha_nova(t)
    print('fichas:',len(TRILHAS))
