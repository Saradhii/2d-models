"""match_tint.py NAME VIEW KIND [from=front,side] [boxes to leave alone x0,y0,x1,y1 (1200 px) ...] : gives cloth or fur of a turned view the tint it has in the finished views (a cold or grey shadow side is a typical fault). KIND: green | purple | yellow | greyfur. Brightness and detail stay; only the slow colour shift goes. Input work/NAME-VIEW_before.png, output new/NAME/VIEW.png"""
import sys, numpy as np, cv2
L='/home/ubuntu/projects/2d-models-lab/'; n,v,kind=sys.argv[1:4]; rest=sys.argv[4:]; src=['front','side']
if rest and rest[0].startswith('from='): src=rest.pop(0)[5:].split(',')
def load(p): a=cv2.imread(p,cv2.IMREAD_UNCHANGED).astype(np.float32); return a,cv2.cvtColor(a[...,:3]/255,cv2.COLOR_BGR2Lab)
def mask(a,lab):
    h=cv2.cvtColor(a[...,:3].astype(np.uint8),cv2.COLOR_BGR2HSV); H,S,V=[h[...,i].astype(int) for i in range(3)]; ok=a[...,3]>250
    if kind=='green': return ok&(H>=35)&(H<=88)&(S>=50)&(V>=20)
    if kind=='yellow':
        m=(ok&(H>=15)&(H<=40)&(S>=95)&(V>=90)).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); c=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(61,61))); return (c>0)&ok&(H>=15)&(H<=42)&(S>=48)&(V>=90)
    if kind=='purple': return ok&(H>=105)&(H<=168)&(S>=26)&(V>=60)
    bl=cv2.GaussianBlur(lab,(0,0),4); c=np.hypot(bl[...,1],bl[...,2]); return ok&(bl[...,0]<74)&(bl[...,0]>18)&(bl[...,2]<13)&(bl[...,1]<8.5)&~((H>=118)&(H<=165)&(S>=60))
bins=np.arange(0,101,4); acc=np.zeros((len(bins),3))
for s in src:
    a,lab=load(L+f'new/{n}/{s}.png'); m=mask(a,lab); i=np.digitize(lab[...,0][m],bins)-1
    for k in range(3): acc[:,k]+=np.bincount(i,None if k==2 else lab[...,k+1][m],len(bins))
ok=acc[:,2]>300; T=[np.interp(np.arange(0,101),bins[ok]+2,acc[ok,k]/acc[ok,2]) for k in range(2)]
a,lab=load(L+f'work/{n}-{v}_before.png'); m=mask(a,lab).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
k,lb,st,_=cv2.connectedComponentsWithStats(m); m=np.isin(lb,[i for i in range(1,k) if st[i,4]>400]).astype(np.float32)
for b in rest: x0,y0,x1,y1=map(int,b.split(',')); m[y0:y1,x0:x1]=0
G=lambda x,s:cv2.GaussianBlur(x,(0,0),s); w=G(m,14)+1e-3; l=np.clip(lab[...,0],0,100); out=lab.copy(); soft=np.minimum(1,G(cv2.dilate(m,np.ones((3,3))),1.6))
for k in range(2):
    want=np.interp(l,np.arange(0,101),T[k]); d=G((want-lab[...,k+1])*m,14)/w; print('ab'[k],'shift mean',round(float(d[m>0].mean()),1)); out[...,k+1]+=d*soft
b=cv2.cvtColor(out,cv2.COLOR_Lab2BGR)*255; a[...,:3]=np.where(soft[...,None]>0.01,b,a[...,:3]); cv2.imwrite(L+f'new/{n}/{v}.png',a.round().clip(0,255).astype(np.uint8))
