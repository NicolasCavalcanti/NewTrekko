"""Baixa do Wikimedia Commons as fotos do manifest.json e grava versões reduzidas em out/."""
import io,json,os,time,urllib.parse,urllib.request
from PIL import Image,ImageOps
Image.MAX_IMAGE_PIXELS=None
UA='TrekkoSiteBuilder/1.0 (https://www.trekko.com.br; contato@trekko.com.br) python-urllib'
M=json.load(open('manifest.json',encoding='utf-8')); os.makedirs('out',exist_ok=True); info={}; erros=[]
def baixar(f,w):
    u='https://commons.wikimedia.org/w/index.php?title=Special:Redirect/file/'+urllib.parse.quote(f.replace(' ','_'))+(f'&width={w}' if w else '')
    for n in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=90) as r: return r.read()
        except Exception as e:
            print('  tentativa',n+1,f[:50],e); time.sleep(4*(n+1))
    return None
for p in M['photos']:
    i=p['id']; d=baixar(p['file'],1920) or baixar(p['file'],None)
    if not d: erros.append(i); continue
    try: im=ImageOps.exif_transpose(Image.open(io.BytesIO(d))).convert('RGB')
    except Exception as e: erros.append(i+': '+str(e)); continue
    W,H=im.size
    if W/H>2: n=int(H*2); x=(W-n)//2; im=im.crop((x,0,x+n,H)); W,H=im.size   # panorâmicas: corte central 2:1
    sizes=[]
    for w in [480,960]+([1600] if p.get('large') else []):
        if w>W and w!=480 and w-W>60: w=W
        r=im.resize((w,round(H*w/W)),Image.LANCZOS) if w!=W else im
        n=f'{i}-{ {480:480,960:960}.get(w,1600 if p.get("large") and w>960 else 960)}.webp'
        r.save('out/'+n,'WEBP',quality=74,method=6); sizes.append((r.width,r.height))
    if p.get('og'):
        t=1200/630; w,h=im.size
        c=im.crop(((w-int(h*t))//2,0,(w-int(h*t))//2+int(h*t),h)) if w/h>t else im.crop((0,(h-int(w/t))//2,w,(h-int(w/t))//2+int(w/t)))
        c.resize((1200,630),Image.LANCZOS).save(f'out/{i}-og.jpg','JPEG',quality=78,optimize=True,progressive=True)
    info[i]={'w':sizes[1][0] if len(sizes)>1 else sizes[0][0],'h':sizes[1][1] if len(sizes)>1 else sizes[0][1],'sizes':sizes}
    print('ok',i,(W,H)); time.sleep(0.6)
json.dump({'info':info,'erros':erros},open('out/info.json','w'),indent=1)
print('total',len(info),'erros',erros)
