"""keep_cloth.py NAME-VIEW COLOUR [share] [x0,y0,x1,y1 ...] : the enlarger turns fine knitting or ribs into cracked leather. In the cloth of this colour (green | rust | H0-H1-S-V in OpenCV units | poly = only inside the polygons "x,y x,y ...", without strong yellow | H0-H1-S0-S1-V0-V1, several joined with + | check105 = dark or checked cloth with its light squares, beside white fur | plain = like poly, but not sharpened, for eye reflections) the large picture gets the original stitches (smoothly enlarged, a little sharpened) and only `share` (0.15) of the enlarger's version. Boxes (3000 px) limit it. Starts from cloud_in/big and overwrites it; original from new/NAME/VIEW.png"""
import os, sys, re, numpy as np, cv2
from PIL import Image
L='/home/ubuntu/projects/2d-models-lab/'; q,colour=sys.argv[1:3]; rest=sys.argv[3:]; share=float(rest.pop(0)) if rest and ',' not in rest[0] else .15; n,v=q.rsplit('-',1)
g=np.array(Image.open(L+f'cloud_in/big/{q}.png').convert('RGBA')).astype(np.float32); o=Image.open(L+f'new/{n}/{v}.png').convert('RGBa').resize((3000,3000),Image.BICUBIC); o=np.array(o).astype(np.float32); oa=o[...,3:]/255; oc=o[...,:3]/np.maximum(oa,1e-3)
s=cv2.resize(np.array(Image.open(L+f'new/{n}/{v}.png').convert('RGBA')),(1200,1200)); hsv=cv2.cvtColor(s[...,:3],cv2.COLOR_RGB2HSV); h,sa,va=[hsv[...,i].astype(int) for i in range(3)]
t={'green':(35,88,60,20),'rust':(2,14,120,40)}
away=[r[4:] for r in rest if r.startswith('not:')]; polys=[r for r in rest if ' ' in r]; rest=[r for r in rest if ' ' not in r and not r.startswith('not:')]; SH=float(os.environ.get('SHARP',1)); GR=float(os.environ.get('GRAIN',.030)); KEEPHAND=os.environ.get('RAW')
if colour in ('poly','plain'):
    m=np.zeros((1200,1200),np.uint8); cv2.fillPoly(m,[(np.array([[float(z) for z in w.split(',')] for w in r.split()])/2.5).round().astype(np.int32) for r in polys],1); m=(m>0)&((colour=='plain')|~((h>=18)&(h<=34)&(sa>115)))
elif colour.startswith('check'):                                                                    # check105 = dark cloth and checks: pixels darker than 105 and the light squares between them
    m=((va<int(colour[5:]))&(s[...,3]>200)).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11)))>0
elif colour in t: a,b,c,d=t[colour]; m=(h>=a)&(h<=b)&(sa>=c)&(va>=d)
else:
    m=np.zeros(h.shape,bool)
    for one in colour.split('+'):
        z=list(map(int,re.split('[-:]',one))); a,b,c,d=z[:4] if len(z)==4 else (z[0],z[1],z[2],z[4]); e,f=(255,255) if len(z)==4 else (z[3],z[5])
        bh,bs,bv=[cv2.GaussianBlur(hsv[...,i],(0,0),2.5).astype(int) for i in range(3)] if len(z)==6 else (h,sa,va); bh=h if len(z)==4 or a>0 else bh
        m|=(bh>=a)&(bh<=b)&(bs>=c)&(bs<=e)&(bv>=d)&(bv<=f)
m=(m&(s[...,3]>200)).astype(np.uint8)
if colour!='plain': m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7))); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
if colour!='plain':
    k,lab,st,_=cv2.connectedComponentsWithStats(m); m=np.isin(lab,[i for i in range(1,k) if st[i,4]>1500]).astype(np.uint8); m=cv2.erode(m,np.ones((3,3),np.uint8))
M=cv2.GaussianBlur(cv2.resize(m.astype(np.float32),(3000,3000),interpolation=cv2.INTER_LINEAR),(0,0),3)
if rest:
    B=np.zeros((3000,3000),np.float32)
    for b in rest: x0,y0,x1,y1=map(int,b.split(',')); B[y0:y1,x0:x1]=1
    M*=cv2.GaussianBlur(B,(0,0),6)
if away:
    B=np.ones((3000,3000),np.float32)
    for b in away: x0,y0,x1,y1=map(int,b.split(',')); B[y0:y1,x0:x1]=0
    M*=cv2.GaussianBlur(B,(0,0),6)
if polys and colour not in ('poly','plain'):
    B=np.zeros((3000,3000),np.float32); cv2.fillPoly(B,[np.array([[float(z) for z in w_.split(',')] for w_ in r_.split()]).round().astype(np.int32) for r_ in polys],1); M*=cv2.GaussianBlur(B,(0,0),6)
if KEEPHAND:                                                                                      # places of the published picture that were repaired by hand stay (RAW = the untouched enlarged picture)
    ra=np.array(Image.open(KEEPHAND).convert('RGBA')).astype(np.float32); dif=(np.abs(ra[...,:3]*ra[...,3:]-g[...,:3]*g[...,3:]).max(-1)/255>10).astype(np.uint8); dif=cv2.dilate(cv2.morphologyEx(dif,cv2.MORPH_OPEN,np.ones((3,3),np.uint8)),np.ones((13,13),np.uint8)).astype(np.float32); M*=1-np.clip(cv2.GaussianBlur(dif,(0,0),3),0,1); print('repaired by hand, stays:',f'{dif.mean()*100:.2f}%')
w=oc+SH*(1.1*(oc-cv2.GaussianBlur(oc,(0,0),2.6))+.5*(oc-cv2.GaussianBlur(oc,(0,0),6))); rng=np.random.default_rng(5); gr=cv2.GaussianBlur(rng.normal(0,1,(3000,3000)).astype(np.float32),(0,0),.9); gr/=gr.std()
lum=w.mean(-1,keepdims=True); w=w*(1+gr[...,None]*GR)                                       # fine wool grain, otherwise it looks out of focus beside the sharp fur
w=oc if colour=='plain' else w
w=np.clip(w,0,255)*(1-share)+g[...,:3]*share; M=(M*(oa[...,0]>.98))[...,None]; g[...,:3]=g[...,:3]*(1-M)+w*M; print(q,'cloth',f'{(M>.5).mean()*100:.1f}% of the picture')
Image.fromarray(g.round().clip(0,255).astype(np.uint8)).save(L+f'cloud_in/big/{q}.tmp.png'); os.replace(L+f'cloud_in/big/{q}.tmp.png',L+f'cloud_in/big/{q}.png')
