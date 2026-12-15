# -*- coding: utf-8 -*-
"""Correções de 15/12/2026 nos artigos: números e lugares conferidos com as fichas e com fontes públicas."""
import re,html
def md(t):
    out=[]; lst=False
    def inl(x):
        x=html.escape(x,quote=False); x=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',x); return re.sub(r'\[([^\]]+)\]\(([^)]+)\)',lambda m:f'<a href="{m.group(2)}"'+(' target="_blank" rel="noopener"' if m.group(2).startswith('http') else '')+f'>{m.group(1)}</a>',x)
    for l in t.strip().split('\n'):
        l=l.strip()
        if not l: continue
        if l.startswith('- '):
            if not lst: out.append('<ul>'); lst=True
            out.append(f'<li>{inl(l[2:])}</li>'); continue
        if lst: out.append('</ul>'); lst=False
        if l.startswith('### '): out.append(f'<h3>{inl(l[4:])}</h3>')
        elif l.startswith('## '): out.append(f'<h2>{inl(l[3:])}</h2>')
        else: out.append(f'<p>{inl(l)}</p>')
    if lst: out.append('</ul>')
    return '\n'.join(out)
puro=lambda x:re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',x))).strip()
def secao(c,titulo,novo):
    """Troca a seção inteira (título e texto até o próximo título do mesmo nível ou maior)."""
    for m in re.finditer(r'<h([23])\b[^>]*>(.*?)</h\1>',c,re.S):
        if puro(m.group(2)).lower().startswith(titulo.lower()):
            f=re.compile(r'<h[2-%s]\b'%m.group(1)).search(c,m.end()); e=f.start() if f else len(c); return c[:m.start()]+(md(novo)+'\n' if novo else '')+c[e:]
    raise AssertionError('seção não achada: '+titulo)
def par(c,ini,novo):
    """Troca o parágrafo ou item que começa com esse texto."""
    for m in re.finditer(r'<(p|li)\b[^>]*>(.*?)</\1>',c,re.S):
        if puro(m.group(2)).startswith(ini):
            h=md(novo) if novo else ''
            if m.group(1)=='li' and novo: h=re.sub(r'^<ul>\s*|\s*</ul>$','',md('- '+novo))
            return c[:m.start()]+h+c[m.end():]
    raise AssertionError('parágrafo não achado: '+ini)
A={}
A['travessia-serra-fina-mantiqueira']=dict(tudo='''
A Serra Fina é a travessia que muita gente só tenta depois de ter feito quase todas as outras. São três ou quatro dias pela crista da Mantiqueira, com mais de 2.000 metros de subida acumulada, pouca água e noites que podem ficar abaixo de zero. Este guia resume o roteiro clássico, o que ela exige e como se preparar.
## O que é a Serra Fina
É um trecho da Serra da Mantiqueira na divisa de Minas Gerais, São Paulo e Rio de Janeiro. A travessia passa por duas das montanhas mais altas do país: a Pedra da Mina, com 2.798 metros, quarta mais alta do Brasil segundo o IBGE, e o Pico dos Três Estados, com 2.665 metros.
O percurso tem de 30 a 40 km, conforme os pontos de saída e de chegada. A maioria dos grupos faz em quatro dias; quem anda rápido e conhece a rota faz em três. Os dados completos estão na ficha da [Travessia Serra Fina](/trilha/travessia-serra-fina/).
## Para quem é
É uma travessia de nível especialista. Antes de pensar nela, você precisa:
- ter feito travessias de vários dias com mochila pesada;
- saber se orientar com GPS em terreno de montanha, inclusive com neblina;
- aguentar dias longos de subida levando água para o dia inteiro;
- conhecer [primeiros socorros](/blog/kit-primeiros-socorros-trilha/) e ter um plano para o caso de alguém se machucar longe da estrada.
Quem só fez trilhas de um dia deve passar antes por rotas intermediárias. A [Travessia Petrópolis–Teresópolis](/trilha/travessia-petropolis-teresopolis/) é um bom degrau.
## O roteiro clássico, dia a dia
### Dia 1: Toca do Lobo ao Alto do Capim Amarelo
A caminhada começa na Toca do Lobo, em Passa Quatro (MG), e sobe até os 2.392 metros do Capim Amarelo. É uma das subidas mais fortes da travessia, logo no primeiro dia e com a mochila cheia. Saia cedo e encha os recipientes de água na partida.
### Dia 2: Capim Amarelo à Pedra da Mina
O caminho segue pela crista, entre campos de altitude, bambuzais e trechos de pedra em que é preciso usar as mãos. O pernoite costuma ser na Pedra da Mina, o ponto mais alto da Serra da Mantiqueira.
### Dia 3: Pedra da Mina ao Pico dos Três Estados
A trilha desce ao Vale do Ruah, onde passa o Rio Verde, e volta a subir até o Três Estados. É o trecho mais exposto: há poucas saídas rápidas se o tempo virar.
### Dia 4: Três Estados à rodovia
A última etapa é uma descida longa até a BR-354, onde o transporte combinado antes espera o grupo.
## Água: o que define a logística
Costuma haver água em três lugares: na Toca do Lobo, no Rio Claro e no Rio Verde, no Vale do Ruah. Na crista não há nada. Calcule quanto você bebe e quanto vai para a comida em cada etapa, leve recipientes com folga e trate toda a água.
## Guia e regras
Não há exigência legal de guia, mas ele é muito recomendado para quem não conhece a rota. A neblina esconde o caminho em minutos, e errar a conta da água em um trecho de crista vira problema sério. Parte do acesso passa por propriedades particulares: confirme entradas e taxas antes de ir. Veja como [encontrar um guia com registro no CADASTUR](/blog/guia-cadastur-como-encontrar/).
## Quando ir
De abril a setembro, na estação seca, é o período mais seguro. No inverno os dias são mais estáveis, mas as noites nos cumes ficam perto de zero ou abaixo disso. No verão, as tempestades com raios tornam a crista perigosa.
## O que levar
- Saco de dormir e [camadas de roupa](/blog/sistema-camadas-roupa-trekking/) para temperatura negativa, em qualquer época
- Barraca que aguente vento forte: os acampamentos ficam em cumes e platôs, sem abrigo
- Recipientes para carregar água entre um ponto e outro, mais filtro ou pastilha
- Traçado salvo no GPS e no celular, com bateria extra
- Comida para um dia a mais do que o previsto
- Sacos para trazer de volta todo o lixo
Não há banheiro, lixeira nem estrutura nos pontos de acampamento, e fogueira não é opção. A lista geral está em [o que levar na mochila](/blog/o-que-levar-mochila-trilha-lista-completa/).
## Uma versão menor: a meia travessia
Da Toca do Lobo à Pedra da Mina são cerca de 18 km. É o jeito mais usado de conhecer a Serra Fina sem assumir os quatro dias, e ainda assim pede pernoite, frio e subida forte.
## Como chegar e como voltar
Passa Quatro, no Sul de Minas, é a base. Como a travessia termina longe de onde começa, combine o transporte de volta antes de pisar na trilha e deixe com alguém o roteiro e o dia previsto de saída.
''',sub='Roteiro dia a dia, pontos de água, época e preparo para a travessia mais exigente da Mantiqueira.')
A['trilhas-faceis-sao-paulo']=dict(tudo='''
São Paulo tem trilha para quem está começando, inclusive dentro da capital. Esta lista reúne oito lugares para um fim de semana, com o que esperar de cada um. Antes de sair, confira horário, ingresso e agendamento no site do parque: essas regras mudam com frequência.
## 1. Parque Estadual da Cantareira — Zona Norte de São Paulo
Uma das maiores florestas urbanas do mundo fica na Zona Norte da capital. No Núcleo Pedra Grande, a Trilha da Bica tem cerca de 1,5 km e é fácil, e a das Figueiras, cerca de 1,2 km, com alguns trechos inclinados. No Núcleo Engordador, a Trilha da Cachoeira soma cerca de 3 km.
A trilha mais famosa leva ao mirante da Pedra Grande, com vista para a cidade. São cerca de 9,5 km ida e volta, com subida: deixe para quando já tiver algum ritmo.
## 2. Parque Estadual do Juquery — Franco da Rocha
Protege o último trecho de Cerrado da Região Metropolitana. As trilhas passam por campo aberto e morros, com vista longa e pouca sombra. Leve chapéu, protetor e mais água do que levaria para uma trilha na mata. O ponto mais procurado é o mirante do Ovo da Pata.
## 3. Parque Estadual Campos do Jordão — o Horto Florestal
As trilhas cruzam a maior floresta de araucárias do estado e seguem rios de montanha, como o Sapucaí. Há opções curtas, boas para ir com crianças, e outras de meio dia. Entre junho e agosto faz frio de verdade: leve agasalho mesmo com sol.
## 4. Bauzinho — São Bento do Sapucaí
A [Pedra do Baú](/trilha/pedra-do-bau/) não é trilha de iniciante: a subida ao topo é feita por uma via ferrata de cerca de 600 degraus, com equipamento de segurança e agendamento. Mas, no mesmo monumento natural, o Bauzinho tem trilha curta e uma das melhores vistas do próprio Baú. É a escolha certa para a primeira visita. Cuidado com as bordas, que não têm grade.
## 5. Pedra Grande — Atibaia
O topo da Pedra Grande é uma laje enorme com vista para a cidade e para a serra, e também serve de rampa de voo livre. Dá para chegar de carro por estrada de terra e caminhar pelo alto. Subir a pé pela mata é mais puxado do que parece e já conta como trilha moderada.
## 6. Paranapiacaba — Santo André
A vila ferroviária, de arquitetura inglesa, fica na borda da Serra do Mar. As trilhas do Parque Natural Municipal Nascentes de Paranapiacaba são feitas com monitor ambiental, que você contrata na própria vila. Há percursos de todos os níveis. A neblina chega rápido, então vá cedo e leve capa de chuva.
## 7. Brotas
A cidade é conhecida pelas cachoeiras e pelos esportes de água. Muitas quedas ficam em fazendas e ecoparques, com trilha curta, ingresso e estrutura, como a Cassorova e a dos Quatis. Cada propriedade tem horário e regra próprios: escolha uma ou duas por dia.
## 8. Parque Estadual Intervales — Ribeirão Grande
Para quem quer mata fechada e silêncio. O parque, no Vale do Ribeira, tem trilhas curtas até cachoeiras e mirantes, cavernas com visita monitorada e é um dos melhores lugares do estado para observar aves. Fica longe da capital: compensa dormir na região.
## Como escolher entre as oito
- **Sem carro:** Cantareira e Paranapiacaba são as mais simples de alcançar por transporte público.
- **Com crianças pequenas:** Trilha da Bica, na Cantareira, e as trilhas curtas do Horto, em Campos do Jordão.
- **Para ver longe:** Juquery, Bauzinho e Pedra Grande de Atibaia.
- **Para dormir fora:** Intervales e Brotas.
## Dicas gerais para trilhas em São Paulo
**Regras e horários.** Os parques estaduais estão reunidos no [Guia de Áreas Protegidas](https://guiadeareasprotegidas.sp.gov.br/) do governo paulista, com contato, horário e atrativos de cada um.
**Época.** De abril a setembro chove menos e o chão fica mais firme. Depois de dias de chuva, o barro argiloso escorrega muito.
**Grupos de caminhada.** Há muitos na capital. Antes de entrar em um, veja quem organiza, se há guia com registro no CADASTUR e o que está incluído no valor.
Para a primeira saída, leia [o que levar em uma trilha de um dia](/blog/o-que-levar-trilha-um-dia/) e [como começar no trekking](/blog/como-comecar-trekking-iniciante/).
''',sub='Oito lugares para começar a caminhar no estado, da Cantareira ao Vale do Ribeira, com o que esperar de cada um.')
A['corcovado-floresta-tijuca-trilhas']=dict(tudo='''
O Parque Nacional da Tijuca fica inteiro dentro do Rio de Janeiro. Dá para sair do café da manhã, caminhar em Mata Atlântica e almoçar na praia. Este guia reúne as trilhas mais procuradas do parque e a subida ao Corcovado a pé.
## A floresta que foi replantada
Boa parte dessa mata não é original. No século XIX, o café tinha tomado as encostas, e a cidade começou a ficar sem água. A partir de 1861, dom Pedro II mandou recuperar a área, e milhares de mudas foram plantadas à mão. O parque nacional veio em 1961.
Ele é dividido em quatro setores: Floresta da Tijuca, Serra da Carioca, Pedra Bonita e Pedra da Gávea, e Pretos Forros e Covanca. Macacos-prego, quatis, tucanos e saguis aparecem com frequência. Não alimente nenhum deles.
## Pico da Tijuca: o ponto mais alto do parque
Com 1.021 metros, é o cume mais alto do parque e o segundo da cidade. A entrada é pelo Alto da Boa Vista, pela Estrada da Cascatinha. A trilha sobe pela mata, bem sinalizada, e termina em uma escadaria talhada na rocha, com corrente para apoiar as mãos. É de nível moderado e cabe em uma manhã.
Para uma versão mais longa, siga até o Bico do Papagaio, no mesmo setor.
## Corcovado a pé, pelo Parque Lage
A trilha clássica sai do Parque Lage, no Jardim Botânico, e chega ao pé do Cristo Redentor. É curta e muito íngreme, com raízes, travessia de riacho e um lance de rocha com corrente. Pode levar até quatro horas. Antes do fim, o caminho cruza a linha do trem: pare, olhe e escute.
- **Horário:** a entrada na trilha fecha à tarde, em geral às 15h. Comece de manhã.
- **Ingresso:** para entrar na área do monumento, é preciso comprar o bilhete.
- **Companhia:** vá em grupo e prefira os fins de semana, quando há mais gente no caminho.
## Pedra da Gávea: a mais difícil
A [Pedra da Gávea](/trilha/pedra-da-gavea/) tem cerca de 840 metros à beira-mar. São cerca de 7 km ida e volta, com cerca de 800 metros de subida e de cinco a sete horas de caminhada. Perto do topo está a Carrasqueira, uma parede de mais de 30 metros que se vence com mãos e pés.
A trilha começa no fim da Estrada do Sorimã, na Barra da Tijuca. Guia não é obrigatório, mas é muito recomendado para quem não tem experiência em escalada. Com chuva ou rocha molhada, não suba.
O nome vem da gávea dos navios, a plataforma no alto do mastro, que a forma da pedra lembra.
## Pedra Bonita: a vista com menos esforço
Vizinha da Gávea, tem 696 metros e uma trilha curta, que a maioria faz em menos de uma hora de subida. O acesso é por São Conrado, pela Estrada das Canoas, perto da rampa de onde saem as asas-deltas. O topo é largo e plano, com a Gávea bem na frente.
## Vista Chinesa e Cascatinha Taunay: quase sem caminhada
A Vista Chinesa é um mirante em estilo oriental, do começo do século XX, voltado para a Lagoa e para o mar. Fica na estrada do mesmo nome, acessível de carro, de bicicleta ou a pé pelo asfalto.
A Cascatinha Taunay, a maior queda-d’água do parque, fica logo depois da entrada do setor Floresta da Tijuca. É boa para ir com crianças ou para terminar um dia de trilha.
## Dicas para trilhar na Tijuca
- **Segurança:** não vá sozinho, evite horários vazios e leve o mínimo de objetos de valor. Pergunte na portaria quais trilhas estão abertas.
- **Horário:** o parque abre às 8h. O fechamento muda com a época do ano e com o setor.
- **Água:** leve pelo menos 1,5 litro por pessoa. Nos dias quentes, mais.
- **Chuva:** os temporais se concentram no verão. Pedra molhada e trovoada são motivo para adiar.
Se estiver começando, veja as [trilhas fáceis do Rio de Janeiro](/blog/trilhas-faceis-rio-de-janeiro/).
''',sub='Pico da Tijuca, Corcovado a pé, Pedra da Gávea e Pedra Bonita: como é cada trilha e por onde começar.')
A['trilhas-faceis-sao-paulo']['tudo']=A['trilhas-faceis-sao-paulo']['tudo'].replace('O parque, no Vale do Ribeira, tem','O parque, na Serra de Paranapiacaba, tem')+'\nFontes: [Semil-SP, atividades nos parques estaduais](https://semil.sp.gov.br/?p=119482); [Catraca Livre, trilhas da Cantareira](https://catracalivre.com.br/viagem-livre/parque-da-cantareira-e-otima-opcao-para-fazer-trilhas-em-sp/).'
A['corcovado-floresta-tijuca-trilhas']['tudo']+='\nFonte: [Riotur, Parque Nacional da Tijuca](https://riotur.rio/que_fazer/parquenacionaldatijuca/).'
A['trilhas-chapada-diamantina']=dict(ops=[
('sub','este conjunto de serras, chapadas, cachoeiras e grutas de arenito compõe uma paisagem que parece saída de um filme de ficção científica — e que, ao mesmo tempo, está impregnada de história, cultura e gastronomia nordestina.','o conjunto reúne serras, cachoeiras e grutas, com cidades históricas e boa comida no caminho.'),
('sub','é um complexo de unidades de conservação com centenas de trilhas catalogadas, cenários radicalmente diferentes entre si e uma oferta de hospedagem e guiamento que vai do mochileiro orçamentista ao viajante de conforto.','é uma região inteira, com áreas protegidas, fazendas e vilas, cenários bem diferentes entre si e hospedagem que vai do camping à pousada confortável.'),
('par','De Lençóis saem as trilhas','Da própria cidade dá para ir a pé ao Serrano, à Cachoeirinha e ao Ribeirão do Meio, que tem um escorregador natural de pedra. O Morro do Pai Inácio fica a cerca de 26 km, pela BR-242.'),
('par','Como chegar: voos',''),
('par','O Morro do Pai Inácio é o cartão-postal','O [Morro do Pai Inácio](/trilha/morro-do-pai-inacio/) é o cartão-postal mais fotografado da Chapada: um mirante natural a cerca de 1.120 metros de altitude, com vista aberta para os morros e vales do entorno.'),
('par','Distância: 3 km','**Distância:** cerca de 1 km ida e volta | **Desnível:** cerca de 150 m | **Dificuldade:** moderada'),
('par','A trilha tem trechos de rocha','A subida leva de 20 a 30 minutos. O trecho final é na própria rocha, e é bom usar as mãos. O acesso tem taxa municipal de R$ 20 (meia-entrada, R$ 10) desde abril de 2026.'),
('par','Nota: o pôr do sol','**Nota:** o pôr do sol é disputado, e o alto do morro enche nos fins de semana. Prefira dias de semana ou chegue cedo, e leve lanterna para descer.'),
('par','Trilha do Mirante Superior','**Por cima:** cerca de 12 km ida e volta a partir do Vale do Capão, em Palmeiras, em 4 a 6 horas. É moderada, com subida forte no começo, e termina em um mirante sem grade no alto da queda.'),
('par','Trilha da Base','**Por baixo:** percurso de cerca de três dias, com acampamento, por dentro do cânion até o pé da cachoeira. Tem escalaminhada e travessia de rio e é para quem já tem experiência.'),
('par','A trilha da base é uma das mais','Pelo parque, o condutor é opcional nas duas. Por baixo, vá com um condutor local.'),
('par','A Travessia do Vale do Pati é considerada','A [Travessia do Vale do Pati](/trilha/travessia-vale-do-pati/) é considerada por muita gente a mais bonita do Brasil. Conforme a entrada e a saída, leva de 3 a 6 dias e pode chegar a cerca de 70 km, por um vale onde só se entra a pé.'),
('par','Dificuldade: difícil. Condutor','**Dificuldade:** difícil. Não há exigência de condutor no parque, mas ele é fortemente recomendado: sem conhecer a região, é fácil se perder.'),
('par','O que esperar: noites','**O que esperar:** noites na casa de moradores, que servem refeições, ou em barraca; subidas longas entre um ponto de apoio e outro; e mirantes como o do Cachoeirão.'),
('par','Dois destinos que não são trilhas','Não são trilhas, mas combinam com um dia de descanso. São grutas com água azul, iluminadas pelo sol que entra por uma abertura na rocha.'),
('par','O efeito óptico das grutas','O facho de luz depende da época e da hora. No Poço Encantado, costuma aparecer entre abril e setembro, no fim da manhã. No Poço Azul, o calendário é outro: confirme com a administração de cada um antes de pegar a estrada.'),
('par','A AGUIATUR','Em Lençóis, no Vale do Capão, em Andaraí e em Mucugê, as associações de condutores indicam profissionais da região.'),
('sec','Quando Visitar a Chapada','''## Quando visitar a Chapada Diamantina
**Abril a outubro:** é a época mais seca, com trilha firme e céu limpo. De maio a setembro está o melhor período para o Vale do Pati e para o Morro do Pai Inácio.
**Novembro a março:** chove com frequência, e os rios sobem rápido, o que torna algumas travessias perigosas. Em compensação, é quando a Cachoeira da Fumaça tem mais água, principalmente de janeiro a março.
**Alta temporada:** julho, feriados prolongados e réveillon enchem as pousadas de Lençóis e do Capão. Reserve antes.'''),
('par','Dia 3: Cachoeira da Fumaça','**Dia 3:** Cachoeira da Fumaça por cima, saindo do Vale do Capão'),
('par','Dia 4: Gruta da Lapa Doce','**Dia 4:** Gruta da Lapa Doce e Pratinha, em Iraquara (dia de carro)'),
('par','Dia 5: Cachoeira do Sossego','**Dia 5:** Cachoeira do Sossego, com condutor, porque o caminho segue pelas pedras do rio'),
('sec','Hospedagem em Lençóis','''## Hospedagem em Lençóis
Lençóis tem de camping e hostel a pousada de charme, quase tudo a pé do centro. Quem quer dormir mais perto das trilhas pode dividir a viagem entre Lençóis e o Vale do Capão, que é menor e mais tranquilo.'''),
('sec','Como Chegar a Lençóis','''## Como chegar a Lençóis
**De avião:** a Azul opera voos diretos de Salvador e, desde junho de 2026, de [Belo Horizonte (Confins)](https://www.panrotas.com.br/aviacao/novas-rotas/2026/04/azul-anuncia-nova-rota-entre-confins-e-lencois-ba-a-partir-de-junho_228155.html). São poucos dias por semana: confira a grade antes de montar o roteiro.
**De ônibus ou carro:** de Salvador a Lençóis são cerca de 420 km, boa parte pela BR-242. De ônibus, a viagem leva de seis a sete horas.
**Dentro da Chapada:** as trilhas ficam longe umas das outras. Sem carro, combine o transporte com agência ou condutor.'''),
('sec','Gastronomia Local','''## O que comer
Procure os pratos da região, como o cortado de palma e o godó de banana-verde, herança dos tempos do garimpo. No Vale do Pati, a comida é a da casa de quem recebe você: avise sobre restrições antes de entrar no vale.''')])
A['trilhas-nordeste-brasil']=dict(ops=[
('sub','da maior cachoeira livre do Brasil ao sítio arqueológico mais importante da América do Sul','de uma das cachoeiras mais altas do país ao maior conjunto de pinturas rupestres das Américas'),
('par','Morro do Pai Inácio: o mirante','**[Morro do Pai Inácio](/trilha/morro-do-pai-inacio/):** o mirante mais conhecido da Chapada. São cerca de 1 km ida e volta, com trecho final de rocha. É uma boa primeira saída para quem chega a Lençóis.'),
('par','Cachoeira da Fumaça: a maior','**[Cachoeira da Fumaça](/trilha/cachoeira-da-fumaca/):** uma das mais altas do Brasil, com cerca de 340 metros. O vento espalha a água antes de ela chegar ao chão, e daí vem o nome. O acesso mais usado é por cima, com cerca de 12 km ida e volta a partir do Vale do Capão.'),
('par','Travessia do Vale do Pati: 55 km','**[Travessia do Vale do Pati](/trilha/travessia-vale-do-pati/):** de 3 a 6 dias e até cerca de 70 km, conforme a entrada e a saída, com pernoite na casa de moradores. O condutor não é obrigatório no parque, mas é muito recomendado.'),
('par','Melhor época: junho a novembro (seco','**Melhor época:** de abril a outubro, com trilha mais seca. A Fumaça tem mais água de janeiro a março.'),
('sec','Serra da Capivara','''## Serra da Capivara — Piauí: trekking entre pinturas rupestres
O Parque Nacional da Serra da Capivara, no sudeste do Piauí, reúne mais de mil sítios arqueológicos, muitos com pinturas rupestres, e é Patrimônio Mundial da UNESCO desde 1991. Vestígios achados ali alimentam até hoje o debate sobre quando o ser humano chegou às Américas.
As caminhadas passam por cânions e paredões de arenito, com passarelas junto às pinturas. O Boqueirão da Pedra Furada é o ponto mais visitado. A visita é feita com condutor credenciado, que conhece os circuitos abertos e explica o que se vê nas paredes.
**Melhor época:** de maio a setembro chove pouco e as manhãs são mais frescas. Comece cedo: o calor aperta antes do meio-dia.'''),
('sec','Chapada do Araripe','''## Chapada do Araripe — Ceará, Pernambuco e Piauí: a mata no semiárido
No alto da chapada, o ar é mais úmido do que no sertão em volta, e isso sustenta matas e nascentes. Ali ficam a Floresta Nacional do Araripe-Apodi, a primeira do Brasil, e o Geopark Araripe, conhecido pelos fósseis do Cretáceo.
O Crato (CE) é a base mais prática, com geossítios como o Batateiras por perto. As trilhas, os acessos e a melhor época estão no guia da [Chapada do Araripe](/blog/trilhas-chapada-araripe-ceara/).''')])
A['trilhas-faceis-rio-de-janeiro']=dict(ops=[
('sub','O Parque Nacional da Tijuca, a maior floresta urbana do planeta, fica inteiramente dentro dos limites da cidade e oferece dezenas de trilhas para todos os níveis de experiência.','O Parque Nacional da Tijuca, uma das maiores florestas urbanas do mundo, fica inteiro dentro da cidade e tem trilhas para todos os níveis.'),
('sub','O estado tem uma das maiores concentrações de trilhas por quilômetro quadrado do Brasil, com opções que vão da caminhada urbana ao trekking técnico em altitude.','O estado tem opções que vão da caminhada urbana ao trekking em altitude.'),
('par','O Parque Nacional da Tijuca é o ponto de partida','O Parque Nacional da Tijuca é o ponto de partida natural para quem mora no Rio ou está de passagem: são cerca de 3.960 hectares de Mata Atlântica, com boa sinalização e rotas para todos os níveis.'),
('par','Pico da Tijuca (1.021m)','**Pico da Tijuca (1.021 m):** a trilha mais clássica do parque, de nível moderado. Entra-se pelo Alto da Boa Vista, e o final é uma escadaria talhada na rocha. Cabe em uma manhã.'),
('par','Cascatinha de Taunay','**Cascatinha Taunay:** a maior queda-d’água do parque fica perto da entrada, quase sem caminhada. É boa para crianças e idosos.'),
('par','Pedra da Gávea: trilha mais difícil','**[Pedra da Gávea](/trilha/pedra-da-gavea/):** não é fácil. São cerca de 7 km ida e volta, com cerca de 800 m de subida e um trecho de escalada, a Carrasqueira. Só para quem já tem experiência.'),
('par','Horário: o parque abre às 8h','**Horário:** o parque abre às 8h. Chegar cedo garante estacionamento e evita o calor do meio-dia.'),
('sec','Pedra Bonita e Pedra da Gávea','''## Pedra Bonita — São Conrado
A Pedra Bonita é o ponto de partida dos voos de asa-delta e parapente mais famosos do Rio e tem uma das melhores trilhas curtas da cidade.
A subida leva menos de uma hora, pela mata, e termina em um topo largo, de frente para a Pedra da Gávea, São Conrado e o mar. O acesso é pela Estrada das Canoas. De transporte público, vá de metrô até São Conrado e siga de táxi ou carro de aplicativo.'''),
('par','Trilha da Pedra do Sino (1.692m)','**[Pedra do Sino](/trilha/pedra-do-sino/) (2.224 m):** não é fácil. São cerca de 22 km ida e volta a partir de Teresópolis, com cerca de 1.000 m de subida. Fica como meta para quando você já tiver outras trilhas nas pernas.'),
('par','Gruta do Inferno','**Trilhas curtas na sede de Teresópolis:** a Trilha Suspensa, em passarela, e a Cartão-Postal, com vista para o Dedo de Deus, são as melhores para começar.'),
('par','Pedra do Sino: inclusa',''),
('par','O Morro Dois Irmãos é possivelmente','O [Morro Dois Irmãos](/trilha/morro-dois-irmaos/) é uma das trilhas urbanas mais procuradas do Brasil. Começa no alto do Vidigal e vai até o cume do Irmão Maior, a 533 metros, com vista para Ipanema, Leblon, a Lagoa e o Cristo.'),
('par','Distância: 4 km ida e volta | Desnível: 450m','**Distância:** cerca de 3 km ida e volta | **Desnível:** cerca de 330 m | **Dificuldade:** moderada, com trechos íngremes'),
('par','Como acessar: subida de van','**Como acessar:** suba de mototáxi ou van até o campo de futebol no alto do Vidigal. Dali são de 40 minutos a uma hora de caminhada. Guias da comunidade organizam grupos e contam a história do lugar.'),
('par','Menor visitado que a Tijuca','Menos visitado que a Tijuca e bem maior (cerca de 12.500 hectares), o Parque Estadual da Pedra Branca fica na Zona Oeste, com Mata Atlântica densa e ruínas de antigas fazendas.'),
('par','Pico da Pedra Branca','**Pico da Pedra Branca (1.025 m):** é o ponto mais alto da cidade. A caminhada é longa, de dia inteiro, e pede preparo. Para começar, prefira as trilhas curtas das sedes do Pau da Fome e do Camorim.'),
('par','Ponta do Atalaia','**Pontal do Atalaia (Arraial do Cabo):** mirantes sobre o mar e a Ilha do Cabo Frio, com escadaria até as Prainhas.'),
('par','Trilha da Praia do Forno','**Praia do Forno:** caminhada curta a partir da Praia dos Anjos, com mirante no alto do morro. Leve água e protetor: quase não há sombra.'),
('par','Reserva: o Parque Nacional da Serra dos Órgãos','**Reserva:** na Serra dos Órgãos, o pernoite nas áreas de acampamento exige reserva on-line. Para trilhas de um dia, confira as regras no site do parque antes de sair.'),
('par','A apenas 165 km','A cerca de 170 km do Rio, o Itatiaia é o parque nacional mais antigo do Brasil. A parte baixa tem cachoeiras e Mata Atlântica; a parte alta, acima de 2.200 m, tem campos de altitude e picos rochosos.'),
('par','Trilha da Cachoeira de Itaporani','**Para iniciantes:** na parte baixa, as cachoeiras Itaporani e Véu da Noiva têm acesso por trilhas curtas. Na parte alta, o [Circuito 5 Lagos](/trilha/circuito-5-lagos-pedra-do-altar/) é o passo seguinte, de nível moderado.'),
('par','Como chegar: pela Via Dutra','**Como chegar:** pela Via Dutra (BR-116), com saída em Itatiaia para a parte baixa. Para a parte alta, o caminho é outro, por Engenheiro Passos, e só se chega de carro.')])
A['pico-da-bandeira-guia-completo']=dict(ops=[
('par','O acesso para o ponto de partida','Pelo lado mineiro, uma estrada de cerca de 6 km leva da portaria de Alto Caparaó até a Tronqueira, onde os carros ficam e a caminhada começa. Há trechos íngremes e de terra: depois de chuva, um carro mais alto ajuda.'),
('sec','A Trilha: Distância','''## A trilha: distância, desnível e opções
Da Tronqueira ao cume são cerca de 6,3 km, ou 12,6 km ida e volta, com cerca de 900 metros de desnível. No meio do caminho, a cerca de 3,7 km da largada, fica o Terreirão, a cerca de 2.370 metros, o último acampamento antes do topo.
### Em um dia
É puxado, mas possível para quem tem bom preparo. Saia cedo: as nuvens costumam fechar o cume a partir do meio da manhã, e a volta cansa tanto quanto a subida. O trecho final é de pedra, com blocos em que é bom usar as mãos.
### Em dois dias, com acampamento
É a opção mais usada por quem quer ver o nascer do sol lá de cima. Suba no primeiro dia até o Terreirão, durma e saia de madrugada para o cume, só com a mochila leve. O acampamento exige reserva no sistema do parque, com os dados de todo o grupo.
Números, água e acesso estão na ficha do [Pico da Bandeira](/trilha/pico-da-bandeira/).'''),
('par','Os primeiros quilômetros da trilha','Nas partes baixas do parque, a Mata Atlântica é densa, fria e úmida mesmo em dia de sol. Beija-flores e pica-paus são fáceis de ver.'),
('par','Acima de 2.200 metros','A trilha do cume já corre em campo de altitude, com gramíneas, bromélias e orquídeas pequenas, adaptadas ao frio e ao sol forte. Quase não há sombra.'),
('sub','Em dias claros, a vista alcança a Serra do Mar a leste e as serras do interior mineiro a oeste — um panorama de 360° que justifica cada metro de subida.','Em dias claros, a vista alcança serras de Minas Gerais e do Espírito Santo em todas as direções.'),
('par','No cume há uma estaca','Em dias de nevoeiro, comuns a partir do meio da manhã, o cume pode ficar fechado, com visibilidade de poucos metros. Se isso acontecer, siga as marcações e não corte caminho.'),
('par','Gralha-azul, tucano','**Tucanos, pica-paus e beija-flores:** frequentes na zona de mata'),
('par','O Parque Nacional do Caparaó tem equipe','Em emergência, ligue 193 (Bombeiros) ou 192 (SAMU) e avise a portaria do parque. Anote o telefone da administração na entrada.'),
('par','O parque exige que todos','Informe na portaria o seu destino e a hora prevista de volta, e avise também alguém de fora.'),
('sub','E se esta for sua primeira trilha de alta altitude, considere começar pela','Outra travessia clássica do Sudeste, com pernoite, é a'),
('sub',' para testar seu nível antes do Caparaó.','.')])
A['trilhas-santa-catarina']=dict(ops=[
('sub','No extremo norte, na divisa com o Paraná, o Parque Nacional de Aparados da Serra guarda','No extremo sul, na divisa com o Rio Grande do Sul, o Parque Nacional de Aparados da Serra guarda'),
('sub','No centro-oeste, a Serra Catarinense tem paisagens de campos de altitude que lembram os Andes. No litoral sul, praias selvagens acessíveis apenas a pé guardam alguns dos trechos mais bonitos da costa brasileira.','Na Serra Catarinense, os campos de altitude gelam no inverno. No litoral sul, trilhas ligam praias e costões de onde se veem baleias.'),
('sub','e, no inverno, a única neve natural do Brasil.','e, em alguns invernos, neve.'),
('par','Cascata do Avencal','**Cascata do Avencal:** queda de cerca de 100 metros perto do centro de Urubici, vista de mirantes em um parque pago. É um passeio curto, bom para famílias.'),
('par','Pico da Boa Vista','**Morro da Boa Vista — Urubici:** com cerca de 1.827 metros, é o ponto mais alto de Santa Catarina. O acesso passa por áreas particulares: vá com guia da região.'),
('par','O litoral sul de Santa Catarina','Entre Garopaba, Imbituba e Laguna, costões e dunas separam praias ainda pouco construídas. A [Trilha das Praias](/trilha/trilha-das-praias-rosa-norte-sul/) sai da Praia do Rosa: para o norte, pelos costões até a Praia Vermelha e a Ferrugem; para o sul, pelo Caminho do Rei até a Praia do Luz. São cerca de 6 km só de ida, com subidas curtas.'),
('par','A trilha não tem dificuldade técnica','Leve água, porque não há fonte no caminho, e confira a maré. De julho a novembro, as baleias-francas usam a região para ter filhotes e costumam ser vistas da costa.'),
('par','Menos conhecido que o Aparados','Menos conhecido que o Aparados da Serra, o Parque Nacional da Serra do Itajaí fica no Vale do Itajaí, perto de Blumenau e Indaial, e protege mais de 57 mil hectares de Mata Atlântica.'),
('par','As trilhas internas têm','As trilhas ficam em núcleos diferentes do parque, com regras próprias. Consulte o ICMBio sobre quais estão abertas antes de ir.'),
('sec','Serra Geral e Rota da Neve','''## E a neve?
A serra de Urubici, Urupema, São Joaquim e Bom Jardim da Serra é um dos lugares do Brasil com mais chance de neve, mas ela não é garantida: há anos com mais de um episódio e anos sem nenhum. Geada e temperatura negativa, essas sim, são comuns entre junho e agosto.
Com gelo no chão, trilha fácil vira trilha perigosa. Deixe as caminhadas de altitude para os dias secos e vá com guia local se a previsão for de frio extremo.'''),
('sec','Como Chegar em Cambará','''## Como chegar aos cânions
O fundo do Itaimbezinho fica em Praia Grande (SC), com acesso pela BR-101. As bordas ficam em Cambará do Sul (RS): de Santa Catarina, o caminho mais curto sobe a Serra do Faxinal, que tem trecho sinuoso e de terra. Confira as condições da estrada antes de sair, principalmente depois de chuva.''')])
A['melhores-trilhas-rs-canyons']=dict(ops=[
('sub','E o estado tem uma vantagem logística real: está a 1 hora de voo de São Paulo e a 2 horas do Rio, com voos diretos para Porto Alegre e Caxias do Sul.','E é fácil de alcançar: Porto Alegre e Caxias do Sul têm voos diretos de São Paulo.'),
('sub','com foco nos cânions do Planalto das Araucárias e nas trilhas de múltiplos dias disponíveis','com foco nos cânions e nas trilhas da serra'),
('par','Parque do Caracol (Canela)','**Parque do Caracol (Canela):** a Cascata do Caracol, com 131 metros de queda, é a principal atração. Há mirantes e trilhas curtas na mata de araucárias, boas para famílias.'),
('par','Trilha da Ferradura (Gramado)','**Parque da Ferradura (Canela):** o nome vem da curva que o Rio Caí faz no fundo do vale. Trilhas curtas levam aos mirantes do vale e da Cascata do Arroio Caçador.'),
('par','Morro Pelado','**Floresta Nacional de São Francisco de Paula:** trilhas entre araucárias, em área administrada pelo ICMBio. Confira horários e agendamento antes de ir.'),
('sec','Parque Estadual do Tainhas','''## Parque Estadual do Tainhas
Entre Jaquirana, São Francisco de Paula e Cambará do Sul, o parque protege campos, matas com araucárias e trechos do Rio Tainhas, com lajeados e cachoeiras como a do Passo do S. É bem menos visitado que os cânions e tem pouca estrutura: confira as regras com a Secretaria do Meio Ambiente do estado.'''),
('sec','Quando Visitar o Rio Grande do Sul','''## Quando visitar o Rio Grande do Sul
**Setembro a março:** dias longos e campos verdes. É a época indicada para o Cânion Fortaleza. Comece cedo, porque a neblina costuma subir à tarde.
**Outono e inverno:** mais dias de céu limpo e muito frio, com geada. As trilhas da borda do Itaimbezinho ficam bonitas pela manhã, com roupa adequada.
**Trilha do Rio do Boi:** de março a novembro, sempre conforme o nível do rio. Com chuva, ela fecha.'''),
('par','De avião: voo para Porto Alegre','**De avião:** voo para Porto Alegre ou Caxias do Sul e, de lá, carro alugado. Cambará do Sul fica a cerca de 190 km de Porto Alegre.'),
])
A['melhores-trilhas-minas-gerais']=dict(ops=[
('sub','e alpinistas que buscam o Pico da Bandeira ou as paredes graníticas do Caparaó','e quem busca altitude, no Pico da Bandeira'),
('par','Cachoeira da Farofa','**Cachoeira da Farofa:** a trilha mais procurada do parque. São cerca de 8 km a partir da portaria, quase planos, por campo aberto. Dá para alugar bicicleta na região e encurtar o dia.'),
('par','Cachoeira Véu de Noiva: 8 km','**Cachoeira Véu da Noiva:** fica fora do parque, em área com entrada paga, perto da estrada. É a opção para quem quer pouca caminhada.'),
('par','Trilha da Serra das Bandeirinhas','**Cânion das Bandeirinhas:** cerca de 12 km para ir e outros 12 para voltar. O terreno é plano, mas a distância e o sol fazem dela a mais exigente das três.'),
('sub',' — é comum avistar socós, gaviotas e aves endêmicas do campo rupestre',', inclusive espécies típicas do campo rupestre'),
('sec','Circuito da Penitência','''## Caminho dos Escravos e Biribiri — Diamantina
Diamantina tem um dos centros históricos mais bem preservados de Minas e boas caminhadas por perto. O Caminho dos Escravos, calçado em pedra por pessoas escravizadas, ligava a cidade ao distrito de Mendanha e ainda pode ser percorrido em parte.
No Parque Estadual do Biribiri, trilhas curtas levam às cachoeiras da Sentinela e dos Cristais, e a antiga vila operária de Biribiri rende uma parada para o almoço.'''),
('par','Dia 3: traslado para Conceição','**Dia 3:** traslado para a Serra do Cipó, com base em Santana do Riacho'),
('par','Dia 4–5: Serra do Cipó','**Dia 4–5:** Serra do Cipó, com a Cachoeira da Farofa no dia 4 e o Cânion das Bandeirinhas no dia 5')])
A['melhores-parques-nacionais-trekking-brasil']=dict(ops=[
('sub','O Brasil tem 74 parques nacionais distribuídos por todos os biomas.','O Brasil tem mais de 70 parques nacionais, espalhados por todos os biomas.'),
('sub','O parque tem boa estrutura de hospedagem e restaurantes dentro dos limites.','Há hotéis e restaurantes na parte baixa.'),
('sub','Pico das Agulhas Negras, Pedra do Couto, Vale das Flores','Pico das Agulhas Negras, Prateleiras, Circuito 5 Lagos'),
('sub','A Chapada tem trilhas para todos os perfis, mas as mais memoráveis exigem guia credenciado.','A Chapada tem trilhas para todos os perfis. O condutor é opcional no parque, mas faz muita diferença no Vale do Pati e nas rotas longas.'),
('sub','O parque tem capacidade limitada e reserva antecipada é necessária nos fins de semana e feriados.','As entradas são limitadas: compre o ingresso antes, principalmente em feriados.'),
('sub','Cânion 1, Cânion 2, Vale da Lua, Mirante da Janela','Trilha dos Saltos, Cânions e Cariocas, Travessia das Sete Quedas')])
A['monte-roraima-guia-completo']=dict(ops=[
('sub','é uma das experiências mais únicas que a natureza brasileira tem a oferecer','é uma das grandes expedições a pé da América do Sul'),
('sub','Um tepui com 2 bilhões de anos de história geológica, erguendo-se a 2.810 metros','É um tepui de rochas com cerca de 2 bilhões de anos, que se ergue a 2.810 metros'),
('par','Piscina do Roraima','**Jacuzzis:** piscinas naturais de água transparente e muito fria, com o fundo forrado de cristais de quartzo.'),
('par','El Foso','**El Foso:** um poço circular aberto na rocha pela erosão, com água no fundo e galerias em volta.'),
('par','Rã transparente','Sapinho-do-roraima (Oreophrynella quelchii), preto e do tamanho de uma unha'),
('par','Protetor solar fator 70+','Protetor solar com FPS alto, chapéu e óculos escuros')])
PRECO='Vale do Pati, quatro dias: R$ 800 a 1.500 por pessoa. Monte Roraima, pacote com logística: a partir de R$ 3.500'
A['por-que-contratar-guia-cadastur']=dict(ops=[('par','Expedição de 5+ dias',PRECO),
('sub','o cadastro é obrigatório e exige formação técnica, conhecimento sobre primeiros socorros e capacitação específica para conduzir grupos em trilhas e montanhas','o cadastro é obrigatório e depende do curso técnico de guia de turismo'),
('sub','Ele geralmente tem seguro de responsabilidade profissional.','Pergunte se ele tem seguro de responsabilidade civil e o que está coberto.')])
A['guia-cadastur-como-encontrar']=dict(ops=[('par','Expedições longas (Roraima',PRECO)])
A['melhores-trilhas-minas-gerais']['ops']+=[
('sub','O Parque Estadual do Itacolomi tem trilhas para todos os níveis, com o benefício de ser o único grande parque de trekking de Minas com uma cidade histórica UNESCO na porta de entrada.','O Parque Estadual do Itacolomi tem trilhas para todos os níveis, com a entrada a poucos minutos do centro histórico.'),
('par','Trilha do Mirante: 5 km','**Trilhas curtas:** saem da área de visitantes e servem para quem quer ver Ouro Preto do alto sem subir o pico.'),
('par','Trilha do Cume do Itacolomi','**Subida ao pico:** caminhada de dia inteiro, com campo rupestre e vista aberta no alto. Confira na portaria o horário-limite para começar.'),
('par','Dia 1–2: Ouro Preto','**Dia 1–2:** Ouro Preto e Parque Estadual do Itacolomi, com a subida ao pico no segundo dia'),
('sub','protege um dos últimos remanescentes de campos rupestres do Espinhaço intactos — um ecossistema de campo com flores amarelas de capítulos persistentes (as sempre-vivas) que floresceriam mesmo depois de colhidas.','protege campos rupestres da Serra do Espinhaço. O nome vem das sempre-vivas, flores que mantêm a forma e a cor mesmo depois de colhidas e secas.'),
('sec','Preparação Física Específica Para o Caparaó',"""## Preparo físico para o Caparaó
O Pico da Bandeira é a grande altitude mais acessível do Brasil, e isso faz muita gente subir sem preparo. São cerca de 900 metros de desnível, com frio e vento no trecho final.
Durma em Alto Caparaó na véspera, beba água ao longo do dia e leve agasalho em qualquer mês: a parte alta tem noites negativas no inverno e também no outono. Se aparecer dor de cabeça forte ou enjoo, pare e desça.
O passo a passo da subida está no [guia do Pico da Bandeira](/blog/pico-da-bandeira-guia-completo/).""")]
A['trilhas-amazonas-floresta-amazonica']=dict(ops=[
('sub','A Floresta Amazônica cobre 5,5 milhões de km² — maior que toda a Europa Ocidental.','A Floresta Amazônica cobre mais de 5 milhões de km² em nove países, e a maior parte fica no Brasil.'),
('sub','na Amazônia não há cumes, mirantes ou pôr do sol às 18h. O que você encontra','na Amazônia quase não há cume nem mirante. O que você encontra'),
('sub','encontrar uma aldeia ribeirinha','conhecer uma comunidade ribeirinha'),
('sub','OU sandália de rio (Crocs ou similar)','ou sandália de rio')])
A['trilha-da-costa-verde-rj']=dict(ops=[
('sub','ônibus da Rodovia e da Costa Verde saem do Rio (Rodoviária Novo Rio) para Angra (~2h30) e Paraty (~4h)','há ônibus da Rodoviária Novo Rio para Angra dos Reis (cerca de 3 horas) e para Paraty (cerca de 4h30)'),
('sub','São ~250km de Mata Atlântica','São cerca de 250 km de Mata Atlântica')])
A['chapada-dos-veadeiros-cerrado-sagrado']=dict(ops=[('sub','esculpiu o arenito por milhões de anos','esculpiu a rocha ao longo de muito tempo')])
A['trilhas-goias-alto-paraiso']=dict(ops=[
('sub','em que você tem chances de ver lobos-guarás, tamanduás-bandeiras e o impressionante display de vaga-lumes do cerrado','com chance de ver lobo-guará e, na época certa, os vaga-lumes do Cerrado')])
A['pedra-do-bau-guia-completo']=dict(ops=[
('par','Dica de roteiro','**Dica de roteiro:** reserve um dia para o Baú e outro para o Bauzinho e a Ana Chata. Com mais tempo, veja outras [trilhas de São Paulo](/trilhas#estado-sp).')])
A['travessia-petropolis-teresopolis-guia-completo']=dict(ops=[('sub','Gamacha ou perneira','Polaina ou perneira')])
A['por-que-contratar-guia-cadastur']['ops']+=[
('sub','Guias com registro no CADASTUR têm formação básica em primeiros socorros.','O curso de guia de turismo inclui noções de primeiros socorros.'),
('par','Parque Nacional da Serra dos Órgãos','**Trilha do Rio do Boi, no Itaimbezinho (RS/SC):** só com guia ou condutor credenciado'),
('par','Parques com acesso controlado','**Cachoeira Santa Bárbara (GO):** a visita é feita com guia da comunidade Kalunga'),
('sub','O guia tem formação nacional e pode atuar em qualquer área do país.','O registro do guia indica em que classe ele pode atuar: regional, excursão nacional, excursão internacional ou especializado em um tipo de atrativo.'),
('par','Em muitos parques nacionais, como','Em algumas áreas, como a [Trilha do Rio do Boi](/trilha/canion-itaimbezinho/), vale o credenciamento definido pelo próprio parque. Confirme qual habilitação é aceita na trilha que você vai fazer e se ela está em dia.')]
A['guia-cadastur-como-encontrar']['ops']+=[
('par','Ter formação em curso','Ter concluído o curso de formação de guia de turismo, na classe em que vai atuar'),
('par','Ter certidão negativa','Ter ensino médio completo e ser maior de idade'),
('par','AGUIATUR','Associações de condutores de Lençóis, Vale do Capão, Andaraí e Mucugê (Chapada Diamantina)'),
('par','Associação de Guias da Chapada dos Veadeiros','Associações de condutores de Alto Paraíso e de São Jorge (Chapada dos Veadeiros)'),
('par','AGUIA-RJ',''),
('par','Associações locais em Minas','Associações locais em Minas Gerais, no Rio de Janeiro, em Santa Catarina e no Rio Grande do Sul'),
('par','Plataformas online','**Na internet:** o próprio CADASTUR permite consultar prestadores por localidade. Na [busca de guias do Trekko](/guias/), você filtra por estado, cidade e nome, com dados da base pública do CADASTUR.'),
('sub','Cursos da Cruz Vermelha, SAMU ou CBME (Corpo de Bombeiros) são referência.','Cursos da Cruz Vermelha e do Corpo de Bombeiros são boas referências.'),
('sub','Red Flags: Sinais de Que Um Guia Não é Confiável','Sinais de alerta na hora de contratar'),
('sub','provavelmente está cortando algum corner — na formação, no seguro ou no equipamento de segurança','provavelmente está economizando em algum ponto: formação, seguro ou equipamento de segurança'),
('sub','qualquer profissional registrado tem o número memorizado e não hesita em mostrá-lo','quem tem registro mostra o número sem problema'),
('sub','e garante que você está com um profissional responsável legalmente pela condução','e deixa claro quem responde pela condução')]
A['o-que-e-guia-cadastur-por-que-contratar']=dict(ops=[
('sub','está previsto na Lei Geral do Turismo (Lei 11.771/2008) e no Decreto 7.381/2010','está previsto na Lei Geral do Turismo (Lei 11.771/2008), e a profissão é regulamentada pela Lei 8.623/1993'),
('par','Ter formação técnica ou superior','Ter concluído o curso de formação de guia de turismo, na classe em que vai atuar'),
('par','Apresentar certificação específica','Ter ensino médio completo e ser maior de idade'),
('par','Comprovar regularidade fiscal','Apresentar os documentos pedidos pelo Ministério do Turismo'),
('sub','Muitos guias CADASTUR têm seguro de responsabilidade profissional.','Pergunte também se ele tem seguro: o cadastro não garante isso.'),
('par','Guia CADASTUR: habilitação nacional','**Guia de turismo:** tem curso de formação e registro em uma classe, como regional, excursão nacional ou especializado em atrativo. A classe aparece no cadastro.')])
A['quando-obrigatorio-guia-trilhas-brasil']=dict(ops=[
('par','Parque Nacional da Serra dos Órgãos','**Parque Nacional da Serra dos Órgãos (RJ):** a Travessia Petrópolis–Teresópolis não exige guia, mas o pernoite nas áreas de acampamento precisa de reserva on-line, com vagas limitadas.'),
('par','Chapada dos Veadeiros (GO)','**Cachoeira Santa Bárbara (GO):** no território quilombola Kalunga, em Cavalcante, a visita só é feita com guia da comunidade. Nas trilhas do Parque Nacional da Chapada dos Veadeiros, confira na portaria se a que você escolheu pede condutor.'),
('par','Vale do Pati — Chapada','''**[Trilha do Rio do Boi, no Cânion Itaimbezinho](/trilha/canion-itaimbezinho/) (RS/SC):** o percurso por dentro do cânion só pode ser feito com guia ou condutor credenciado.
**[Circuito das Cachoeiras, na Chapada dos Guimarães](/trilha/chapada-dos-guimaraes-circuito-cachoeiras/) (MT):** é feito com condutor autorizado pelo parque e agendamento prévio.
**[Gruta do Lago Azul, em Bonito](/trilha/lagoa-azul-bonito/) (MS):** fica em um monumento natural estadual, e a visita é em grupo, com guia e voucher comprado em agência credenciada.'''),
('sub','é um profissional com habilitação nacional, podendo atuar em todo o Brasil.','é um profissional com curso de formação e registro no Ministério do Turismo, em uma classe que define onde ele atua.'),
('sub','Muitos parques nacionais exigem o condutor local, não necessariamente o guia CADASTUR nacional.','Alguns parques exigem o condutor local, e não necessariamente o guia com CADASTUR.'),
('sub','Parques Nacionais onde o Guia é Obrigatório','Onde o guia é obrigatório'),
('par','Pico da Neblina (AM)','**Pico da Neblina (AM):** o ponto mais alto do Brasil fica em área sobreposta à Terra Indígena Yanomami. A subida é uma expedição de vários dias, feita com operadora autorizada e condutores Yanomami.'),
('sec','Quando o Guia é Fortemente Recomendado',"""## Quando o guia é muito recomendado, mas não obrigatório
Em algumas trilhas, ir sem guia é permitido e, mesmo assim, é uma decisão de risco alto:
- Travessias de vários dias, como a do [Vale do Pati](/trilha/travessia-vale-do-pati/). Pela Portaria ICMBio nº 257/2019, o condutor é opcional no Parque Nacional da Chapada Diamantina
- Trilhas remotas e sem sinalização, o que inclui a maioria das trilhas fora de parques
- Cavernas, cânions e trilhas de litoral que dependem da maré
- Qualquer percurso que peça técnica de escalada ou rapel
Nesses casos, contratar um [guia com CADASTUR](/blog/o-que-e-guia-cadastur-por-que-contratar/) é uma decisão de segurança, não burocracia."""),
('par','Descubra trilhas seguras no Trekko','')])
A['quanto-custa-contratar-guia-trekking-brasil']=dict(ops=[
('sub','condução na trilha, seguro básico, conhecimento técnico. Raramente inclui transporte ou alimentação.','condução na trilha e, às vezes, seguro. Raramente inclui transporte ou alimentação.')])
def corrige(slug,c):
    a=A.get(slug)
    if not a: return c,None
    if 'tudo' in a: return md(a['tudo']),a.get('sub')
    for op in a['ops']:
        k=op[0]
        if k=='sec': c=secao(c,op[1],op[2])
        elif k=='par': c=par(c,op[1],op[2])
        else:
            if op[1]==op[2]: continue
            assert c.count(op[1])==1,(slug,c.count(op[1]),op[1][:80]); c=c.replace(op[1],op[2])
    return c,a.get('sub')
META={
'travessia-serra-fina-mantiqueira':dict(t='Travessia da Serra Fina: guia da travessia mais exigente da Mantiqueira',tit='Travessia da Serra Fina: guia completo | Trekko',d='Travessia da Serra Fina: roteiro de três a quatro dias, pontos de água, época, preparo e cuidados na crista mais exigente da Serra da Mantiqueira.',e='De 30 a 40 km pela crista da Mantiqueira, em três ou quatro dias: roteiro, água, época e preparo.'),
'trilhas-faceis-sao-paulo':dict(d='Oito lugares para começar a caminhar em São Paulo: Cantareira, Juquery, Campos do Jordão, Bauzinho, Atibaia, Paranapiacaba, Brotas e Intervales.',e='Da Cantareira ao Vale do Ribeira: oito lugares para começar a caminhar, com o que esperar de cada um.'),
'corcovado-floresta-tijuca-trilhas':dict(t='Trilhas no Corcovado e na Floresta da Tijuca: Mata Atlântica dentro do Rio',d='Trilhas da Floresta da Tijuca: Pico da Tijuca, Corcovado a pé pelo Parque Lage, Pedra da Gávea e Pedra Bonita, com horário, nível e segurança.',e='Pico da Tijuca, Corcovado a pé, Pedra da Gávea e Pedra Bonita: como é cada trilha e por onde começar.'),
'trilhas-chapada-diamantina':dict(e='Pai Inácio, Fumaça, Vale do Pati e grutas: como escolher as trilhas, quando ir e como montar o roteiro.'),
'trilhas-nordeste-brasil':dict(t='Trekking no Nordeste: as melhores trilhas e quando ir',sub='Chapadas, dunas, cânions e uma ilha oceânica: seis destinos para caminhar no Nordeste, com época e regras de cada um.'),
'trilhas-faceis-rio-de-janeiro':dict(sub='Trilhas curtas na capital e no estado, com nível, acesso e o que deixar para quando você tiver mais experiência.'),
'melhores-trilhas-rs-canyons':dict(e='Itaimbezinho, Fortaleza, Serra Gaúcha e Tainhas: onde caminhar no Rio Grande do Sul e como planejar a viagem.'),
'melhores-trilhas-minas-gerais':dict(t='As melhores trilhas de Minas Gerais: do Caparaó ao Espinhaço',d='Trilhas de Minas Gerais: Pico da Bandeira, Serra do Cipó, Itacolomi, Biribiri, Sempre-Vivas e Grande Sertão Veredas, com roteiro de cinco dias.',e='Pico da Bandeira, Serra do Cipó, Itacolomi, Diamantina e Grande Sertão Veredas: onde caminhar em Minas e como planejar.'),
'trilhas-goias-alto-paraiso':dict(d='Alto Paraíso de Goiás: trilhas do parque nacional, cachoeiras em áreas particulares, como chegar, melhor época e dicas de estrutura.',sub='Trilhas e cachoeiras em Alto Paraíso e nos arredores da Chapada dos Veadeiros, dentro e fora do parque nacional.'),
'por-que-contratar-guia-cadastur':dict(e='Conhecimento do lugar, preparo para imprevistos e renda para quem vive perto da trilha: o que muda com um guia registrado.'),
'guia-cadastur-como-encontrar':dict(sub='Como conferir o registro, o que perguntar e quais sinais pedem cautela antes de fechar com alguém.',e='Como conferir o registro, o que perguntar antes de contratar e onde procurar profissionais da região.'),
'chapada-dos-veadeiros-cerrado-sagrado':dict(e='Cachoeiras, rochas esculpidas pelo rio e um dos trechos mais protegidos do Cerrado: o que visitar e como ir com responsabilidade.'),
}
DATA_ISO='2026-12-15T10:00:00-03:00'
def para_md(c):
    """Texto do artigo em markdown, para data/blog.json."""
    c=re.sub(r'<(figure|script|style)\b.*?</\1>','',c,flags=re.S); c=re.sub(r'<!--.*?-->','',c,flags=re.S)
    c=re.sub(r'<h2\b[^>]*>(.*?)</h2>',r'\n\n## \1\n\n',c,flags=re.S); c=re.sub(r'<h3\b[^>]*>(.*?)</h3>',r'\n\n### \1\n\n',c,flags=re.S)
    c=re.sub(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>',r'[\2](\1)',c,flags=re.S); c=re.sub(r'</?(?:strong|b)\b[^>]*>','**',c)
    c=re.sub(r'<li\b[^>]*>\s*(.*?)\s*</li>',r'\n- \1',c,flags=re.S); c=re.sub(r'</(?:p|ul|ol|table|blockquote)>|<(?:ul|ol)\b[^>]*>','\n\n',c); c=re.sub(r'</t[dh]>\s*<t[dh]\b[^>]*>',' | ',c); c=re.sub(r'</tr>','\n',c)
    c=html.unescape(re.sub(r'<[^>]+>','',c)); c=re.sub(r'[ \t]+',' ',c); c=re.sub(r' *\n *','\n',c); return re.sub(r'\n{3,}','\n\n',c).strip()
