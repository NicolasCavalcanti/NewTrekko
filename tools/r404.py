import asyncio
from playwright.async_api import async_playwright
B='http://127.0.0.1:8765'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); c=await b.new_context(); await c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(B) else r.abort())
        for u in('/trilhas/sao-paulo/','/trilhas/santa-catarina/','/trilhas/parques/parque-nacional-da-tijuca/','/trilhas/cidades/teresopolis/','/equipamentos/ofertas/','/trilhas/','/nao-existe','/trilha/5','/guia/21693391070','/sobre.html','/blog/nao-existe/'):
            pg=await c.new_page(); e=[]; pg.on('pageerror',lambda x:e.append(str(x)[:100])); r=await pg.goto(B+u); await pg.wait_for_timeout(700); print(u,'->',pg.url[len(B):],r.status,(await pg.inner_text('h1'))[:50],e); await pg.close()
        await b.close()
asyncio.run(main())
