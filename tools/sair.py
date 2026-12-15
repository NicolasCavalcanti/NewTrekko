import asyncio,json
from playwright.async_api import async_playwright
B='http://127.0.0.1:8765'; K='sb-nyvfwvydcwmbafzxfozk-auth-token'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); c=await b.new_context(viewport={'width':1280,'height':800}); req=[]
        async def rota(r):
            u=r.request.url
            if u.startswith(B): return await r.continue_()
            req.append(r.request.method+' '+u.split('?')[0][-60:])
            if '/auth/v1/logout' in u: return await r.fulfill(status=204,headers={'access-control-allow-origin':'*','access-control-allow-headers':'*','access-control-allow-methods':'*'},body='')
            return await r.abort()
        await c.route('**/*',rota); pg=await c.new_page(); er=[]; pg.on('pageerror',lambda e:er.append(str(e)[:200])); await pg.goto(B+'/sobre/')
        import base64,time
        jwt='.'.join(base64.urlsafe_b64encode(json.dumps(x).encode()).decode().rstrip('=') for x in({'alg':'HS256','typ':'JWT'},{'sub':'u1','exp':4102444800,'role':'authenticated'}))+'.sig'
        await pg.evaluate("([k,v])=>localStorage.setItem(k,v)",[K,json.dumps({'access_token':jwt,'refresh_token':'r','expires_at':4102444800,'expires_in':3600,'token_type':'bearer','user':{'id':'u1','email':'t@t.com','user_metadata':{'name':'Maria Teste'}}})]); await pg.reload(); await pg.wait_for_timeout(500)
        await pg.evaluate("document.querySelectorAll('#trekko-consent-overlay,#trekko-consent-wrap').forEach(e=>e.remove())")
        print('cabecalho:',(await pg.inner_text('.tkh-in > .tkh-conta')).replace('\n',' | ')); await pg.screenshot(path='/tmp/s2/sair1.jpg',type='jpeg',clip={'x':0,'y':0,'width':1280,'height':90})
        await pg.click('.tkh-in > .tkh-conta a:has-text("Sair")'); await pg.wait_for_timeout(3000)
        print('foi para',pg.url,'| sessão:',await pg.evaluate("k=>localStorage.getItem(k)",K),'| cabecalho:',(await pg.inner_text('.tkh-in > .tkh-conta')).replace('\n',' | ')); print((await pg.inner_text('#root'))[:300].replace('\n',' | ')); print([x for x in req if 'auth' in x],er); await b.close()
asyncio.run(main())
