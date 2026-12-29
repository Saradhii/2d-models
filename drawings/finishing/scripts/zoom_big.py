"""zoom_big.py NAME-VIEW x0,y0,x1,y1 ... : pieces of the large picture on dark, each 900 high -> work/big/zoom.png (pixels of the large picture written at the edges)"""
import sys
from PIL import Image, ImageDraw
im=Image.open(f"/home/ubuntu/projects/2d-models-lab/cloud_in/big/{sys.argv[1]}.png").convert('RGBA'); o=[]
for g in sys.argv[2:]:
    b=[int(z) for z in g.split(',')]; q=im.crop(b); bg=Image.new('RGBA',q.size,(30,32,40,255)); bg.alpha_composite(q); k=900/q.height; q=bg.convert('RGB').resize((int(q.width*k),900),3); d=ImageDraw.Draw(q); st=20 if b[3]-b[1]<350 else 50
    for x in range(b[0]//st*st+st,b[2],st): d.line(((x-b[0])*k,0,(x-b[0])*k,8),fill=(255,80,80)); d.text(((x-b[0])*k+2,8),str(x),fill=(255,80,80))
    for y in range(b[1]//st*st+st,b[3],st): d.line((0,(y-b[1])*k,8,(y-b[1])*k),fill=(255,80,80)); d.text((10,(y-b[1])*k-5),str(y),fill=(255,80,80))
    o.append(q)
S=Image.new('RGB',(sum(q.width+10 for q in o),900)); x=0
for q in o: S.paste(q,(x,0)); x+=q.width+10
S.save('/home/ubuntu/projects/2d-models-lab/work/big/zoom.png'); print(S.size)
