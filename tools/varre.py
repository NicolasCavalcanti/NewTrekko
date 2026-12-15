import asyncio,re,glob,os,sys,json
from playwright.async_api import async_playwright
R='/home/claude/newtrekko/'; B='http://127.0.0.1:8765'
U=[]
for f in sorted(glob.glob(R+'**/*.html',recursive=True)):
    r=f[len(R):]
    if os.path.getsize(f)<1500: continue
    U.append('/' if r=='index.html' else '/'+r[:-10] if r.endswith('/index.html') else '/'+r[:-5])
async def main(w,h,mob):
    res={}
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        sem=asyncio.Semaphore(2)
        c=await b.new_context(viewport={'width':w,'height':h},is_mobile=mob,has_touch=mob,user_agent=None)
        await c.route('**/*',lambda r: r.continue_() if r.request.url.startswith(B) else r.abort())
        async def um(u):
            async with sem:
                pg=await c.new_page(); L=[]
                pg.on('pageerror',lambda e:L.append('JS '+str(e)[:160])); pg.on('console',lambda m:L.append('CON '+m.text[:160]) if m.type=='error' and 'ERR_FAILED' not in m.text else None)
                pg.on('response',lambda r:L.append(f'{r.status} {r.url[len(B):]}') if r.status>=400 and r.url.startswith(B) and r.url!=B+u else None)
                try:
                    await pg.goto(B+u,wait_until='load',timeout=30000); await pg.wait_for_timeout(250); await pg.evaluate("(async()=>{for(let y=0;y<document.documentElement.scrollHeight;y+=1500){scrollTo(0,y);await new Promise(r=>setTimeout(r,25))}scrollTo(0,0)})()")
                    m=await pg.evaluate("""()=>{const W=document.documentElement.clientWidth;const largo=[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();if(r.right<=W+1||r.width===0)return false;let p=e.parentElement;while(p){const o=getComputedStyle(p).overflowX;if(o!=='visible')return false;p=p.parentElement}return getComputedStyle(e).position!=='fixed'}).slice(0,3).map(e=>e.tagName+'.'+(e.className&&e.className.baseVal===undefined?e.className:'')+' '+Math.round(e.getBoundingClientRect().right));return {sw:document.documentElement.scrollWidth,W,largo,serif:[...document.querySelectorAll('p,h1,h2,figcaption,li,a,button')].filter(e=>e.offsetParent&&!/Inter|Sora/i.test(getComputedStyle(e).fontFamily)).slice(0,2).map(e=>e.tagName+':'+getComputedStyle(e).fontFamily.slice(0,30)+':'+e.innerText.slice(0,25))}}""")
                    if m['sw']>m['W']+1: L.append(f"LARGURA {m['sw']}>{m['W']} {m['largo']}")
                    if m['serif']: L.append('FONTE '+str(m['serif']))
                except Exception as e: L.append('ERRO '+str(e)[:120])
                if L: res[u]=L
                await pg.close()
        await asyncio.gather(*[um(u) for u in U]); await b.close()
    return res
w=int(sys.argv[1]); r=asyncio.run(main(w,800,w<700)); print('largura',w,'páginas',len(U),'com aviso',len(r))
for u,l in list(r.items())[:40]: print(' ',u,l[:4])
