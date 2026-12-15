import asyncio,sys
from playwright.async_api import async_playwright
B='http://127.0.0.1:8765'
ROLA="""(async()=>{for(let y=0;y<document.documentElement.scrollHeight;y+=600){scrollTo(0,y);await new Promise(r=>setTimeout(r,70))}scrollTo(0,0);
await Promise.all([...document.images].map(i=>i.complete?0:new Promise(r=>{i.onload=i.onerror=r;setTimeout(r,4000)})))})()"""
async def main(out,items,w=1280,h=900,full=False,mobile=False):
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        c=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,is_mobile=mobile,has_touch=mobile)
        await c.route('**/*',lambda r: r.continue_() if r.request.url.startswith(B) else r.abort())
        for name,u in items:
            pg=await c.new_page()
            try:
                await pg.goto(B+u,wait_until='load',timeout=30000); await pg.wait_for_timeout(1200)
                await pg.evaluate("document.querySelectorAll('#trekko-consent-overlay,#trekko-consent-wrap').forEach(e=>e.remove())")
                if full: await pg.evaluate(ROLA); await pg.wait_for_timeout(300)
                await pg.screenshot(path=f'{out}/{name}.jpg',type='jpeg',quality=72,full_page=full)
                m=await pg.evaluate("({h:document.documentElement.scrollHeight,sw:document.documentElement.scrollWidth,w:innerWidth,semfoto:[...document.images].filter(i=>i.complete&&!i.naturalWidth).map(i=>i.src)})")
                print(name,u,m,await pg.title())
            except Exception as e: print('ERRO',name,u,str(e)[:150])
            await pg.close()
        await b.close()
if __name__=='__main__':
    a=sys.argv[2:]; full='--full' in a; mob='--mob' in a; items=[x.split('=',1) for x in a if not x.startswith('--')]
    asyncio.run(main(sys.argv[1],items,390 if mob else 1280,844 if mob else 900,full,mob))
