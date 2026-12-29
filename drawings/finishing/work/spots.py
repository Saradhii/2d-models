"""spots.py NAME-VIEW:x,y,size[,raw] ... (8) : places of cloud_in/big pictures on dark -> work/heads.png"""
import sys
from PIL import Image, ImageDraw
L='/home/ubuntu/projects/2d-models-lab/'; a=sys.argv[1:]; W=Image.new('RGB',(2000,500*((len(a)+3)//4)),(28,30,36)); d=ImageDraw.Draw(W)
for i,q in enumerate(a):
    n,b=q.split(':'); z=b.split(','); x,y,s=map(int,z[:3]); p=f'work/big/five/{n}_raw.png' if len(z)>3 else f'cloud_in/big/{n}.png'
    c=Image.open(L+p).convert('RGBA').crop((x,y,x+s,y+s)).resize((490,490),Image.LANCZOS); W.paste(c,(500*(i%4),500*(i//4)),c); d.text((500*(i%4)+5,500*(i//4)+5),q,fill=(255,255,0))
W.save(L+'work/heads.png')
