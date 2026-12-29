"""ba.py NAME-VIEW:x,y,size ... (8) : main (top) and new (bottom), same place"""
import sys
from PIL import Image, ImageDraw
L='/home/ubuntu/projects/2d-models-lab/'; a=sys.argv[1:]; r=(len(a)+3)//4; W=Image.new('RGB',(2000,1000*r),(200,200,205)); d=ImageDraw.Draw(W)
for i,q in enumerate(a):
    n,b=q.split(':'); x,y,s=map(int,b.split(','))
    for j,p in enumerate(('work/cloth/main/','cloud_in/big/')):
        c=Image.open(L+p+n+'.png').convert('RGBA').crop((x,y,x+s,y+s)).resize((495,495),Image.LANCZOS); W.paste(c,(500*(i%4),1000*(i//4)+500*j),c)
    d.text((500*(i%4)+5,1000*(i//4)+5),q,fill=(255,0,0))
W.save(L+'work/heads.png')
