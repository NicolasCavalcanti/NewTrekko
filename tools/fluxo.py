import asyncio,json
from playwright.async_api import async_playwright
B='http://127.0.0.1:8765'; R=[]
def ok(n,c,x=''): R.append((('OK ' if c else 'FALHA '),n,x)); print('OK   ' if c else 'FALHA',n,x)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        async def ctx(mob=False,sess=False,consent=True):
            c=await b.new_context(viewport={'width':390 if mob else 1280,'height':800},is_mobile=mob,has_touch=mob); c.env=[]
            async def rota(r):
                u=r.request.url
                if u.startswith(B): return await r.continue_()
                if 'functions/v1/formularios' in u: c.env.append(json.loads(r.request.post_data or '{}')); return await r.fulfill(status=200,content_type='application/json',headers={'access-control-allow-origin':'*'},body='{"ok":true}')
                return await r.abort()
            await c.route('**/*',rota)
            if sess: await c.add_init_script("localStorage.setItem('sb-nyvfwvydcwmbafzxfozk-auth-token',JSON.stringify({access_token:'x.y.z',refresh_token:'r',expires_at:4102444800,expires_in:3600,token_type:'bearer',user:{id:'u1',email:'t@t.com',user_metadata:{name:'Maria Teste',favorites:[49]}}}))")
            return c
        async def abre(c,u):
            pg=await c.new_page(); pg.erros=[]; pg.on('pageerror',lambda e:pg.erros.append(str(e)[:200])); await pg.goto(B+u,wait_until='load'); await pg.wait_for_timeout(1300); return pg
        limpa="document.querySelectorAll('#trekko-consent-overlay,#trekko-consent-wrap').forEach(e=>e.remove())"
        # 1 consentimento aparece e some ao recusar
        c=await ctx(); pg=await abre(c,'/'); t=await pg.evaluate("document.querySelector('#trekko-consent-overlay,#trekko-consent-wrap')?.innerText||''"); ok('consentimento na home','privacidade' in t)
        bt=pg.get_by_role('button',name='Rejeitar',exact=False); n=await bt.count()
        if not n: bt=pg.get_by_role('button',name='Recusar',exact=False); n=await bt.count()
        if n: await bt.first.click(); await pg.wait_for_timeout(600)
        ok('recusar cookies fecha o aviso',n>0 and not await pg.evaluate("(()=>{const e=document.querySelector('#trekko-consent-overlay,#trekko-consent-wrap');return !!(e&&e.offsetParent!==null&&getComputedStyle(e).display!=='none'&&e.getBoundingClientRect().height>0)})()"),t[-160:].replace('\n',' | '))
        # 2 busca da home
        await pg.select_option('#uf','RJ'); await pg.select_option('#nivel','hard'); await pg.click('.tki-achar button'); await pg.wait_for_timeout(1200)
        ok('busca da home filtra trilhas',await pg.evaluate("[...document.querySelectorAll('#lista-trilhas>li')].filter(l=>!l.hidden).length")==4,pg.url[len(B):]+' '+await pg.inner_text('#conta-trilhas'))
        await pg.select_option('#mes','12'); ok('mês sem trilha mostra aviso','Nenhuma' in await pg.inner_text('#conta-trilhas'),await pg.inner_text('#conta-trilhas')); await pg.click('#limpar-trilhas'); ok('limpar filtros',await pg.inner_text('#conta-trilhas')=='31 trilhas',pg.url[len(B):])
        pg=await abre(c,'/trilhas?q=cachoeira'); ok('busca por texto',(await pg.evaluate("[...document.querySelectorAll('#lista-trilhas>li')].filter(l=>!l.hidden).length"))>=5,await pg.inner_text('#conta-trilhas'))
        # 3 guias
        pg=await abre(c,'/guias/?uf=BA&cidade=Lençóis'); await pg.evaluate(limpa); a=await pg.inner_text('#guias-aviso'); ok('busca de guias por cidade','guias encontrados em Lençóis' in a,a); await pg.click('#guias-mais'); ok('mostrar mais guias',await pg.evaluate("document.querySelectorAll('#guias-lista>li').length")>24)
        await pg.fill('#cidade',''); await pg.fill('#nome','kevan'); await pg.click('#busca-guias button'); await pg.wait_for_timeout(500); ok('busca de guia por nome','1 guia encontrado' in await pg.inner_text('#guias-aviso'),await pg.inner_text('#guias-aviso'))
        await pg.click('#guias-lista a'); await pg.wait_for_timeout(1200); ok('abre o perfil',(await pg.inner_text('h1'))=='Kevan Ibri Drouet',pg.url[len(B):]+' '+(await pg.inner_text('#guia-dados'))[:120].replace('\n',' '))
        pg=await abre(c,'/guia/?n=99999999999'); ok('guia inexistente','não encontrado' in (await pg.inner_text('h1')))
        pg=await abre(c,'/guias/'); await pg.evaluate(limpa); await pg.fill('#nome','05151240423'); await pg.click('#busca-guias button'); await pg.wait_for_timeout(1200); ok('número leva ao perfil','/guia/?n=' in pg.url,pg.url[len(B):]+' '+await pg.inner_text('h1'))
        # 4 entradas antigas
        for u,q in (('/?entrar=1','/perfil/'),('/?cadastrar=1&voltar=/trilha/pedra-azul/','/perfil/'),('/#access_token=a.b.c&refresh_token=r&type=signup','/perfil/'),('/#access_token=a&type=recovery','/redefinir-senha/'),('/trilha/11','/trilha/morro-do-pai-inacio/'),('/blog/','/blog'),('/guia/21693391070','/guia/?n=21693391070'),('/perfil?tab=favoritos','/perfil/')):
            pg=await abre(c,u); ok('endereço antigo '+u[:45],pg.url[len(B):].startswith(q),pg.url[len(B):][:60]+' '+str(pg.erros))
        pg=await abre(c,'/perfil/?cadastrar=1'); ok('cadastro abre',await pg.evaluate("[...document.querySelectorAll('[role=dialog]')].some(d=>/tipo de conta|Criar/i.test(d.innerText))"))
        await pg.evaluate(limpa)
        # 5 cadastro de guia: validação do CADASTUR pelo arquivo pequeno
        req=[]; pg.on('request',lambda r:req.append(r.url))
        try:
            await pg.get_by_role('button',name='Guia',exact=False).first.click(timeout=3000); await pg.wait_for_timeout(500); cp=pg.locator('[role=dialog] input').first; await cp.fill('21693391070'); await pg.locator('[role=dialog]').get_by_role('button',name='Validar',exact=False).first.click(timeout=3000); await pg.wait_for_timeout(1200)
            tx=await pg.evaluate("[...document.querySelectorAll('[role=dialog]')].map(d=>d.innerText).join(' ')"); ok('valida CADASTUR no cadastro','AARON' in tx.upper(),' '.join(u[len(B):] for u in req if 'data/' in u)+' '+tx[:260].replace('\n',' '))
        except Exception as e: ok('valida CADASTUR no cadastro',False,str(e)[:200]+' '+(await pg.evaluate("[...document.querySelectorAll('[role=dialog]')].map(d=>d.innerText).join(' ')"))[:300])
        # 6 sessão aberta
        c2=await ctx(sess=True); pg=await abre(c2,'/trilha/pedra-azul/'); ok('cabeçalho mostra Meu perfil','Meu perfil' in await pg.inner_text('.tkh')); ok('favorito marcado','Nos seus favoritos' in await pg.inner_text('#trekko-hero')); 
        pg=await abre(c2,'/perfil/'); tx=await pg.inner_text('#root'); ok('perfil com sessão',len(tx)>80,tx[:160].replace('\n',' ')+str(pg.erros))
        # 7 formulários
        pg=await abre(c,'/contato/'); await pg.evaluate(limpa); await pg.select_option('form select',index=1); 
        for s,v in (('input[name=nome],input[name=name]','Teste'),('input[type=email]','teste@exemplo.com'),('form textarea','Mensagem de teste')): await pg.locator('form '+s.replace('form ','') if not s.startswith('form') else s).first.fill(v)
        await pg.locator('form button[type=submit]').first.click(); await pg.wait_for_timeout(1500); ok('contato envia',len(c.env)==1,json.dumps(c.env[-1:],ensure_ascii=False)[:200]+' | '+(await pg.evaluate("document.querySelector('main')?.innerText.match(/(Mensagem enviada|Recebemos|Obrigad)[^\\n]*/)?.[0]||''")))
        pg=await abre(c,'/guias/ativar-perfil/'); await pg.evaluate(limpa); v=await pg.evaluate("['form-success','form-error'].map(i=>getComputedStyle(document.getElementById(i)).display)"); ok('avisos do formulário escondidos',v==['none','none'],str(v))
        for i,x in (('nome','Guia Teste'),('email','g@exemplo.com'),('whatsapp','11999999999'),('cidade','Lençóis'),('regiao','Chapada'),('trilhas','Pati'),('descricao','Teste')): await pg.fill('#'+i,x)
        await pg.select_option('#estado','BA'); await pg.click('#submit-btn'); await pg.wait_for_timeout(1500); v=await pg.evaluate("['form-success','form-error'].map(i=>getComputedStyle(document.getElementById(i)).display)"); ok('ativação envia e confirma',len(c.env)==2 and v==['block','none'],str(v)+str(pg.erros))
        # 8 celular: menu
        m=await ctx(mob=True); pg=await abre(m,'/blog'); await pg.evaluate(limpa); await pg.click('.tkh-menu summary'); ok('menu no celular',await pg.is_visible('.tkh-painel a[href="/guias/"]')); await pg.keyboard.press('Escape'); ok('Esc fecha o menu',not await pg.evaluate("document.querySelector('.tkh-menu').open"))
        pg=await abre(c,'/trilhas/bahia/'); await pg.evaluate(limpa); s=pg.locator('main select, .section select').first; await s.select_option(index=1); await pg.wait_for_timeout(400); ok('filtro das listas funciona',await pg.evaluate("[...document.querySelectorAll('.trail-card')].filter(e=>e.offsetParent).length")<5,str(pg.erros))
        await b.close()
    print(sum(1 for r in R if r[0].startswith('OK')),'de',len(R))
asyncio.run(main())
