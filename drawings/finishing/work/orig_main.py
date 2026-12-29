"""orig_main.py NAME-VIEW:x,y,size ... : original (top) and main (bottom), same place"""
import sys
from PIL import Image, ImageDraw
L='/home/ubuntu/projects/2d-models-lab/'; a=sys.argv[1:]; r=(len(a)+3)//4; W=Image.new('RGB',(2000,1000*r),(200,200,205)); d=ImageDraw.Draw(W)
for i,q in enumerate(a):
    m,b=q.split(':'); n,v=m.rsplit('-',1); x,y,s=map(int,b.split(','))
    for j,p in enumerate((f'new/{n}/{v}.png',f'repo/reference/characters/{n}/{v}.png')):
        im=Image.open(L+p).convert('RGBA'); k=im.width/3000; c=im.crop((int(x*k),int(y*k),int((x+s)*k),int((y+s)*k))).resize((495,495),Image.LANCZOS if k==1 else Image.BICUBIC); W.paste(c,(500*(i%4),1000*(i//4)+500*j),c)
    d.text((500*(i%4)+5,1000*(i//4)+5),q,fill=(255,0,0))
W.save(L+'work/heads.png')
