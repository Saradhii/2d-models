"""Step 1. Paint the face and eye pictures from the front drawing: flat colours, no painted light.
Run: python paint_face.py   (needs numpy, pillow)"""
import os,numpy as np
from PIL import Image,ImageDraw,ImageFilter
H=os.path.dirname(os.path.abspath(__file__));R=H+'/../../reference/characters/sloth';out=H+'/textures';K=2;N=1200*K
FACE=[(604,226),(622,218),(640,211),(680,209),(715,219),(745,238),(770,266),(790,300),(802,335),(811,368),(813,400),(805,430),(792,456),(772,476),(742,499),(700,517),(650,529),(600,533),(550,528),(500,513),(460,491),(434,466),(414,440),(398,414),(390,388),(391,362),(398,330),(406,300),(421,268),(446,243),(480,223),(520,210),(560,207),(588,216)]
PL=[(510,271),(528,281),(537,300),(536,326),(527,348),(508,364),(482,376),(456,391),(434,412),(418,436),(396,440),(380,410),(376,380),(398,352),(428,325),(453,297),(478,279)]
PR=[(697,269),(676,281),(667,300),(669,328),(682,349),(702,366),(736,383),(768,402),(787,428),(796,444),(820,440),(828,400),(816,368),(790,345),(768,320),(745,295),(724,277)]
rng=np.random.default_rng(1)
def smooth(p,n=8):
    p=np.array(p,float);q=[]
    for i in range(len(p)):
        a,b,c,d=p[i-1],p[i],p[(i+1)%len(p)],p[(i+2)%len(p)]
        for t in np.arange(n)/n:q.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(q)
def mask(p,blur,jag=0.):
    q=smooth(p,14)
    if jag:
        c=q.mean(0);v=q-c;v/=np.linalg.norm(v,axis=1,keepdims=True);q=q+v*(np.abs(rng.normal(0,jag,len(q)))[:,None])
    m=Image.new('L',(N,N));ImageDraw.Draw(m).polygon([tuple(x*K) for x in q],fill=255);return np.asarray(m.filter(ImageFilter.GaussianBlur(blur*K))).astype(float)/255
def lin(h):h=h.lstrip('#');return np.array([int(h[i:i+2],16) for i in(0,2,4)],float)/255
img=np.asarray(Image.open(f'{R}/front.png').convert('RGB').resize((N,N),Image.LANCZOS)).astype(float)/255
face=mask(FACE,2.6,2);patch=np.maximum(mask(PL,1.3,.7),mask(PR,1.3,.7))
def bl(a,r):return np.stack([np.asarray(Image.fromarray((np.clip(a[...,i],0,1)*65535).astype(np.int32)).convert('F').filter(ImageFilter.GaussianBlur(r)) if False else Image.fromarray((np.clip(a[...,i],0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(float)/255 for i in range(a.shape[-1])],-1)
# fine fur strokes of the drawing, kept only away from hard features
det=(img.mean(-1,keepdims=True)-bl(img.mean(-1,keepdims=True),5*K));block=Image.new('L',(N,N),255);d=ImageDraw.Draw(block)
for b in((440,285,536,374),(666,282,760,374),(545,308,664,398)): d.ellipse([x*K for x in b],fill=0)
d.line([(q[0]*K,q[1]*K) for q in smooth([(515,392),(545,409),(604,416),(662,410),(692,391)],6)[:-6]],fill=0,width=16*K)
edge=1-np.clip(np.abs(bl(patch[...,None],3*K)-.5)<.42,0,1)
det=det*(np.asarray(block.filter(ImageFilter.GaussianBlur(4*K))).astype(float)/255)[...,None]*edge*face[...,None]
cream=lin('ECD9C2');brown=lin('613B2A');fur=lin('7A5A4C')
yy,xx=np.mgrid[0:N,0:N]/K
c=np.broadcast_to(cream,(N,N,3)).copy()
warm=np.exp(-(((xx-600)/190)**2+((yy-455)/70)**2))[...,None];c=c*(1-warm*np.array([.05,.09,.11]))           # a little warmer round the chin
under=np.clip(bl(patch[...,None],9*K)-0,0,1);c=c*(1-under*.0)
c=c*(1-patch[...,None])+brown*patch[...,None];c=np.clip(c+det*1.15,0,1);c=fur*(1-face[...,None])+c*face[...,None]
im=Image.fromarray((c*255).astype(np.uint8));d=ImageDraw.Draw(im)
def stroke(p,w,col):                                                     # tapered ink line
    a_=np.array(p,float);a_=np.vstack([2*a_[0]-a_[1],a_,2*a_[-1]-a_[-2]]);q=smooth(a_,24)[24:24*len(p)+1];L=Image.new('L',(N,N));e=ImageDraw.Draw(L)
    for i,(x,y) in enumerate(q):
        t=i/(len(q)-1);r=w*K/2*(.45+.55*np.sin(np.pi*t)**.5);e.ellipse([x*K-r,y*K-r,x*K+r,y*K+r],fill=255)
    a=np.asarray(L.filter(ImageFilter.GaussianBlur(.6*K))).astype(float)[...,None]/255
    global im;A=np.asarray(im).astype(float);im=Image.fromarray((A*(1-a)+np.array(col)*a).astype(np.uint8))
stroke([(522,396),(533,404),(552,411),(578,415),(604,416.5),(632,415),(656,411),(675,404),(685,395)],3.1,(38,24,20))
stroke([(479,248),(492,244),(506,243),(517,244)],1.5,(120,95,75));stroke([(689,240),(703,239),(714,243),(724,249)],1.5,(120,95,75))
im.save(out+'/face.png');Image.fromarray((np.dstack([face]*3)*255).astype(np.uint8)).save(out+'/facemask.png')
# eyes: flat map in the same projection
e=Image.new('RGB',(N,N),(250,244,236));A=np.asarray(e).astype(float)
def disc(cx,cy,r,s=1.):return np.clip((r-np.hypot(xx-cx,yy-cy))/s+.5,0,1)[...,None]
for (ix,iy,ir),(px,py,pr),(hx,hy,hr) in(((494.8,329.4,26.6),(495.7,326.4,19.0),(481.8,314.6,6.0)),((706.8,327.4,26.6),(705.6,324.4,19.8),(690.4,313.7,5.0))):
    t=np.clip((yy-(iy-ir))/(2*ir),0,1)[...,None];rr=np.hypot(xx-ix,yy-iy)[...,None]/ir
    iris=(1-t**.9)*np.array([44,20,8])+t**.9*np.array([176,90,36]);iris=iris*(1-.35*np.clip((rr-.82)/.18,0,1));ang=np.arctan2(yy-iy,xx-ix)[...,None];iris=iris*(1+.03*np.sin(ang*41)+.02*np.sin(ang*67+1))
    m=disc(ix,iy,ir+.9);A=A*(1-m)+np.array([34,18,14])*m;m=disc(ix,iy,ir-.6,1.5);A=A*(1-m)+iris*m;m=disc(px,py,pr,2.);A=A*(1-m)+np.array([9,7,8])*m
    m=disc(hx,hy,hr,1.4);A=A*(1-m)+np.array([244,240,234])*m
Image.fromarray(np.clip(A,0,255).astype(np.uint8)).save(out+'/eyes.png')
