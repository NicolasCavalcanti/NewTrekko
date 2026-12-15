import sys
from PIL import Image
# corta.py entrada saida altura  -> colunas lado a lado
a,b,H=sys.argv[1],sys.argv[2],int(sys.argv[3]); im=Image.open(a); w,h=im.size; n=(h+H-1)//H
s=Image.new('RGB',((w+12)*n,min(H,h)),'#888')
for k in range(n): s.paste(im.crop((0,k*H,w,min(h,(k+1)*H))),(k*(w+12),0))
s.save(b,quality=80); print(im.size,s.size)
