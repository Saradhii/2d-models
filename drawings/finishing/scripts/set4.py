# set4.py NAME [OUT] : the views next to each other, whole, on light grey -> work/big/set.png
import sys, os, numpy as np
from PIL import Image
L='/home/ubuntu/projects/2d-models-lab/'; n=sys.argv[1]; c=[]
for v in ['front','three_quarter','side','back']:
    p=f'{L}new/{n}/{v}.png'
    if not os.path.exists(p): continue
    im=Image.open(p).convert('RGBA'); im=im if im.width==1200 else im.convert('RGBa').resize((1200,1200),Image.LANCZOS).convert('RGBA'); a=np.asarray(im)[...,3]>60; x=np.where(a.any(0))[0]; c.append(im.crop((x.min()-15,60,x.max()+16,1160)))
W=sum(q.width for q in c)+20*len(c); o=Image.new('RGBA',(W,1100),(228,228,230,255)); x=10
for q in c: o.alpha_composite(q,(x,0)); x+=q.width+20
o.convert('RGB').save(sys.argv[2] if len(sys.argv)>2 else L+'work/big/set.png')
