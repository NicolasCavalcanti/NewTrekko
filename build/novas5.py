# -*- coding: utf-8 -*-
"""Equipamentos: página principal e método, com as listas reunidas."""
import re,html
from comum import *
from novas import *
CATEG=[('mochilas','Mochilas','mochileiros','Volume certo para o tempo de trilha, ajuste nas costas e o que pesa no bolso e no ombro.'),
 ('botas-e-tenis','Botas e tênis','tenis-de-trilha','Quando o tênis basta, quando a bota compensa e como provar o calçado antes de comprar.'),
 ('lanternas','Lanternas','travessia-serra-fina-2','Lúmens, autonomia e resistência à água para andar antes do sol nascer ou voltar no escuro.'),
 ('bastoes-de-caminhada','Bastões de caminhada','travessia-petropolis-teresopolis-2','Um ou dois, alumínio ou carbono, e como regular a altura na subida e na descida.'),
 ('hidratacao','Hidratação','garrafa-de-agua','Garrafa, reservatório e filtro: como levar água e como tratar a que você acha no caminho.'),
 ('camping','Camping','barracas','Barraca, saco de dormir e isolante para uma noite seca e quente na montanha.'),
 ('seguranca','Segurança','bussola-mapa','Navegação, sinalização e comunicação para quando o celular não ajuda.'),
 ('primeiros-socorros','Primeiros socorros','kit-aberto','O que colocar no kit, por que cada item importa e quanto isso pesa.'),
 ('pets-outdoor','Cachorro na trilha','cachorro-ao-lado','Peitoral, água, patas e as regras de cada parque para ir com o cachorro.')]
GUIAS_EQ=[('/equipamentos/comparativos/melhores-mochilas-de-ataque/','Mochilas de ataque: 4 modelos comparados','Quatro mochilas de 20 a 30 litros lado a lado: volume, costas, capa de chuva e peso.'),
 ('/equipamentos/comparativos/melhores-kits-primeiros-socorros-trilha/','Kit de primeiros socorros: montar ou comprar pronto?','O que costuma faltar nos kits prontos e três itens que completam qualquer um.'),
 ('/equipamentos/guias/como-escolher-mochila-de-trilha/','Como escolher uma mochila de trilha','Capacidade, sistema de costas, barrigueira e ajuste, passo a passo.'),
 ('/equipamentos/guias/o-que-levar-em-uma-trilha-de-um-dia/','O que levar em uma trilha de um dia','O essencial, o opcional e o que pode ficar em casa.'),
 ('/equipamentos/guias/kit-primeiros-socorros-para-trilha/','Kit de primeiros socorros para trilha','Kit básico, intermediário e de travessia, com o uso de cada item.')]
AVISO='<p class="tke-aviso">Esta seção tem links de afiliado. Como Associado Amazon, o Trekko ganha com compras qualificadas, sem custo a mais para você. <a href="/divulgacao-de-afiliados/">Saiba como funciona</a>.</p>'
def equipamentos():
    for u,_,_ in GUIAS_EQ: assert os.path.isfile(BASE+u.strip('/')+'/index.html'),u
    cards=''.join(f'<li class="tk-cartao">{foto_img(f,"(max-width: 640px) 100vw, (max-width: 1000px) 45vw, 380px",alt="")}<h3><a href="/equipamentos/{s}/">{n}</a></h3><p>{d}</p></li>' for s,n,f,d in CATEG)
    g=''.join(f'<li><a href="{u}">{E(t)}</a>{E(d)}</li>' for u,t,d in GUIAS_EQ); P=['filtro-agua-purificacao-trilha','bota-ou-tenis-trilha','sistema-camadas-roupa-trekking','o-que-levar-trilha-um-dia','o-que-levar-mochila-trilha-lista-completa','10-itens-essenciais-mochila-trekking']
    c=f'''<main id="conteudo"><div class="tk-larg"><div class="tk-topo"><h1>Equipamentos para trilha</h1><p>O que observar em cada item antes de comprar, para quem serve cada modelo e o que dá para deixar em casa.</p></div>{AVISO}
<ul class="tk-grade tk-grade--3 tk-grade--fim" style="margin-top:2rem">{cards}</ul></div>
<section class="tk-faixa tk-sec"><div class="tk-larg tki-fim"><div><h2 id="guias">Guias e comparativos</h2><ul class="tki-lista tke-lista">{g}</ul></div>
<div><h2>Como escolhemos</h2><p>A equipe lê a ficha técnica do fabricante e relatos de uso publicados por trilheiros, confere se o item é vendido no Brasil e fica com poucos modelos por categoria, cada um com a indicação de para quem serve.</p><p>Não testamos os modelos em laboratório nem em campo, e nenhuma marca paga para entrar na lista. Também não mostramos preço: ele muda a toda hora, e o valor certo é o da página do produto.</p><p><a href="/equipamentos/como-escolhemos/">Veja o método completo</a></p></div></div></section>
<section class="tk-larg tk-sec"><div class="tk-sec-topo"><h2>Do blog</h2><p><a href="/blog/equipamentos/">Ver todos sobre equipamentos</a></p></div><ul class="tk-grade tk-grade--3">{"".join(cartao_post(s) for s in P)}</ul></section></main>'''
    ld=[{'@context':'https://schema.org','@type':'CollectionPage','name':'Equipamentos para trilha','url':SITE+'/equipamentos/','inLanguage':'pt-BR','mainEntity':{'@type':'ItemList','numberOfItems':len(CATEG),'itemListElement':[{'@type':'ListItem','position':i+1,'name':n,'url':f'{SITE}/equipamentos/{s}/'} for i,(s,n,_,_) in enumerate(CATEG)]}}]
    wr('equipamentos/index.html',pagina('Equipamentos para trilha: como escolher | Trekko','Guias para escolher mochila, calçado, lanterna, bastão, barraca e hidratação para trilha, com critérios claros e links de afiliado identificados.','/equipamentos/',c,'equipamentos',ld))
def metodo():
    c=f'''<main id="conteudo"><div class="tkp"><nav class="tk-migalha" aria-label="Caminho da página"><ol><li><a href="/">Início</a></li><li><a href="/equipamentos/">Equipamentos</a></li><li aria-current="page">Como escolhemos</li></ol></nav>
<div class="tkp-topo"><h1>Como escolhemos os equipamentos</h1><p class="tkp-sub">O que fazemos, o que não fazemos e como os links de compra funcionam.</p><p class="tkp-meta"><span>Por <a href="/politica-editorial/">Equipe Trekko</a></span><span>Atualizado em 15 dez 2026</span></p></div>
<div class="tkp-corpo"><h2>O que fazemos</h2>
<ol><li><strong>Partimos do uso.</strong> Uma mochila para um dia e outra para uma travessia resolvem problemas diferentes. Cada modelo da lista vem com a indicação de para quem serve.</li>
<li><strong>Lemos a ficha técnica do fabricante.</strong> Volume, peso, material, sistema de costas, impermeabilização, lúmens, autonomia, capacidade: o que for decisivo em cada categoria.</li>
<li><strong>Lemos relatos de uso.</strong> Avaliações em lojas, fóruns e comunidades de trilha, com mais peso para quem usou o item no Brasil, com calor, umidade e chuva forte.</li>
<li><strong>Conferimos se é vendido aqui.</strong> Produto bom que não se acha no Brasil, ou que só chega por importação, fica de fora.</li>
<li><strong>Ficamos com poucos.</strong> Lista curta ajuda mais a decidir do que uma página com trinta modelos.</li></ol>
<h2>O que pesa na decisão</h2>
<ul><li><strong>Segurança:</strong> o item precisa funcionar nas condições para as quais é indicado. Em lanterna, calçado e primeiros socorros, isso vem antes de tudo.</li>
<li><strong>Durabilidade:</strong> material, costura, zíper e histórico de defeitos contados por quem usa.</li>
<li><strong>Adequação ao Brasil:</strong> barro, travessia de rio, mata fechada e calor pedem coisas que teste feito em clima frio não mostra.</li>
<li><strong>Peso e volume:</strong> tudo o que entra na mochila vai nas suas costas.</li></ul>
<h2>O que não fazemos</h2>
<ul><li>Não testamos os modelos em laboratório nem em campo. Quando uma informação vem do fabricante ou de relatos, o texto diz.</li>
<li>Não cobramos nem recebemos de marcas para incluir, tirar ou mudar a posição de um produto.</li>
<li>Não mostramos preço, estoque nem nota de loja. Esses dados mudam a toda hora, e o valor certo é o da página do produto.</li>
<li>Não somos uma loja. A compra, a entrega e a garantia são com quem vende.</li></ul>
<h2>Links de afiliado</h2>
<p>Os botões “Ver na Amazon” são links de afiliado. Como Associado Amazon, o Trekko ganha com compras qualificadas, sem custo a mais para você. Essa comissão não entra na escolha dos modelos. Os detalhes estão na <a href="/divulgacao-de-afiliados/">divulgação de afiliados</a>.</p>
<h2>Revisão</h2>
<p>Cada lista mostra a data da última revisão. Modelo que sai de linha ou passa a acumular queixas é retirado. Se você usa um equipamento e discorda do que leu aqui, ou quer sugerir outro, <a href="/contato/">escreva para a gente</a>: diga qual é o item, em que trilha usou e por quanto tempo.</p></div></div></main>'''
    wr('equipamentos/como-escolhemos/index.html',pagina('Como escolhemos os equipamentos | Trekko','O método do Trekko para indicar equipamentos de trilha: o que fazemos, o que não fazemos e como funcionam os links de afiliado.','/equipamentos/como-escolhemos/',c,'equipamentos'))
    for s,t in (('guias','Guias'),('comparativos','Comparativos')):
        wr(f'equipamentos/{s}/index.html',f'<!doctype html>\n<html lang="pt-BR">\n<head>\n<meta charset="utf-8">\n<title>Equipamentos para trilha | Trekko</title>\n<link rel="canonical" href="{SITE}/equipamentos/">\n<meta http-equiv="refresh" content="0; url=/equipamentos/#guias">\n</head>\n<body><p>Esta lista agora fica em <a href="/equipamentos/#guias">Equipamentos</a>.</p></body>\n</html>\n')
if __name__=='__main__': equipamentos(); metodo(); print('equipamentos ok')
