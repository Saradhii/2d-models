import os; os.chdir('/home/ubuntu/projects/2d-models-lab')
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
R=sys.argv[1]; names=["rabbit","dog","red-panda","fox","bison","sloth"]; FH=1052; top=130; base=top+FH
ims=[Image.open("new/red-panda/front.png" if n=="red-panda" else f"{R}/reference/characters/{n}/front.png").convert("RGBA") for n in names]
boxes=[]
for i in ims:
    a=np.asarray(i)[...,3]>127; y,x=np.where(a); boxes.append((max(x.min()-14,0),max(x.max()+15,0)))
gap=70; W=sum(b-a for a,b in boxes)+gap*7; out=Image.new("RGBA",(W,base+140),(229,229,232,255)); d=ImageDraw.Draw(out); f=ImageFont.load_default(44); s=ImageFont.load_default(26)
for p in range(0,101,10):
    y=base-FH*p//100; d.line((90,y,W-20,y),fill=(150,150,165) if p in(0,100) else (205,205,212),width=3 if p in(0,100) else 2); d.text((10,y-15),f"{p}%",fill=(100,100,115),font=s)
x=gap+40
for n,i,(a,b) in zip(names,ims,boxes):
    c=i.crop((a,0,b,1200)); out.alpha_composite(c,(x,base-1140)) if base>=1140 else out.alpha_composite(c.crop((0,1140-base,b-a,1200)),(x,0))
    t=n.replace("-"," ").capitalize()+(" (new)" if n=="red-panda" else ""); w=d.textlength(t,font=f); d.text((x+(b-a-w)/2,base+45),t,fill=(50,50,60),font=f); x+=b-a+gap
out.convert("RGB").save("new/red-panda/lineup-with-family.jpg",quality=93); print(out.size)
a=np.asarray(ims[2]); im=a[...,:3].astype(int); al=a[...,3]>127; y,_=np.where(al); H=y.max()+1-y.min()
# eye outline: whites+iris+pupil region found by hand on the canvas grid
print("height px",H,"= %.0f%% of fox"%(H/10.52))
b=[ims[2].crop((430,340,760,470)).resize((1980,780),Image.LANCZOS)]; bg=Image.new("RGBA",(1980,780),(0,0,0,255)); bg.alpha_composite(b[0]); g=ImageDraw.Draw(bg)
for k in range(0,330,20): g.line((k*6,0,k*6,780),fill=(0,255,255,255) if (430+k)%100==0 else (0,120,120,255))
bg.convert("RGB").save("work/eyes_grid.png")
