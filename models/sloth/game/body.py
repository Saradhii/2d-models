"""Step 1. Shape of the game sloth. Every outline is measured from the three drawings.
Units are drawing pixels: X = picture right, F = towards the viewer, Z = up. Writes work/body.npz"""
import os,sys,time;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H+'/..')
import numpy as np
from scipy.interpolate import RBFInterpolator,PchipInterpolator as Pch
from scipy.ndimage import distance_transform_edt
from PIL import Image,ImageDraw
import fast_simplification as fs
import shapes as S0
from shapes import ell,smin,project,torso,collar_z,hem_z,sleeve_axis,W,FR,BK,CLAWS,TOES,foot,hand,poly,grad,GZ
WORK=H+'/work';os.makedirs(WORK,exist_ok=True)
sstep=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def mc(f,lo,hi,h):
    from skimage.measure import marching_cubes
    ax=[np.arange(l,u+h,h) for l,u in zip(lo,hi)];G=np.stack(np.meshgrid(*ax,indexing='ij'),-1);sh=G.shape[:3]
    v=f(G.reshape(-1,3)).reshape(sh);V,T,_,_=marching_cubes(v,0,spacing=(h,)*3);return V+np.array(lo),T
def light(V,T,n):
    """fewer triangles, same shape"""
    if len(T)<=n: return V,T
    a,b=fs.simplify(V.astype(np.float32),T.astype(np.int32),target_count=int(n),agg=8);return a.astype(float),b
# ------------------------------------------------------------------ head: bare face + fur hood
FACE=[(604,226),(622,218),(640,211),(680,209),(715,219),(745,238),(770,266),(790,300),(802,335),(811,368),(813,400),(805,430),(792,456),(772,476),(742,499),(700,517),(650,529),(600,533),(550,528),(500,513),(460,491),(434,466),(414,440),(398,414),(390,388),(391,362),(398,330),(406,300),(421,268),(446,243),(480,223),(520,210),(560,207),(588,216)]
_m=Image.new('L',(1200,1200));ImageDraw.Draw(_m).polygon(FACE,fill=255);_a=np.asarray(_m)>0
SD=distance_transform_edt(_a)-distance_transform_edt(~_a)                 # + inside the face, - in the fur
def face_sd(p):
    x,y=project(p,'front');return SD[np.clip(np.rint(y),0,1199).astype(int),np.clip(np.rint(x),0,1199).astype(int)]
def furry(p):
    """1 = fur, 0 = bare face"""
    return np.maximum(1-sstep(-9,7,face_sd(p)),1-sstep(40,72,p[...,1]))
# how much wider the face is than the first model: (F, Z, scale), read where the same point shows in the front and side drawing
FACEPTS=[(151,810,1.09),(195,810,1.0),(120,788,1.19),(92,740,1.17),(120,890,1.19),(98,840,1.20),(98,684,1.0),(105,660,.91),(130,635,.93),(150,640,.95),(150,700,1.0),(215,850,1.),(230,760,1.),(230,700,1.),(190,900,1.05),(290,760,1.),(150,560,1.),(150,980,1.2),(200,660,1.)]
KF=Pch([540,575,610,640,670,705,740,1041],[.72,.75,.81,.89,.95,.99,1.,1.]);ZK=np.array([560,610,635,660,685,710,735,760,785,810,835,860,885,910,935,960,990.])
class Head:
    def __init__(s): s.w=np.ones(len(ZK))*1.02;s.b=np.ones(len(ZK));s.make()
    def make(s):
        a=[(F,z) for F,z,_ in FACEPTS]+[(F,z) for z in ZK for F in(-220,-110,0,50)];v=[k for *_,k in FACEPTS]+[w for w in s.w for _ in range(4)]
        s.r=RBFInterpolator(np.array(a,float),np.array(v,float),kernel='thin_plate_spline',smoothing=20.);s.bk=Pch(ZK,s.b)
        gF=np.arange(-300,341,10.);gz=np.arange(480,1041,10.);A=np.stack(np.meshgrid(gF,gz,indexing='ij'),-1).reshape(-1,2)
        from scipy.interpolate import RegularGridInterpolator as RG;s.g=RG((gF,gz),np.clip(s.r(A),.85,1.45).reshape(len(gF),len(gz)),bounds_error=False,fill_value=None)
    def q(s,p):
        q=p.copy();q[...,0]=(p[...,0]-5*sstep(40,130,p[...,1]))/s.g(p[...,1:]).reshape(p.shape[:-1]);z=np.clip(p[...,2],560,990);k=s.bk(z);kf=KF(np.clip(p[...,2],560,1040));q[...,1]=np.where(p[...,1]<0,p[...,1]/k,np.where(p[...,1]>90,90+(p[...,1]-90)/(1-(1-kf)*1.7),p[...,1]));return q
    def skin(s,p): q=s.q(p);return smin(S0.head(q),ell(q,(0,-6,648),(181,158,112))+300*sstep(15,80,p[...,1]),24)
    def __call__(s,p):
        m=furry(p);brow=np.exp(-((p[...,0]/110)**2+((p[...,2]-930)/42)**2))*sstep(60,150,p[...,1]);d=s.skin(p)-m*(22-7*brow-9*sstep(45,90,p[...,1])*(1-brow));return np.maximum(d,body(p)+10-1500*sstep(4,64,p[...,2]-collar_z(tdir(p))))   # stays inside the collar
Hd=Head()
FUZZ=6.                                                                   # the thin fur pieces stick out about this much
Y=np.array([155,180,205,230,255,280,305,330,355,380,405,430,455,480,505]);A3={v:np.asarray(Image.open(f'{H}/../../../reference/characters/sloth/{v}.png'))[...,3]>127 for v in('front','side','back')}
ext=lambda v,y:(lambda x:(x.min(),x.max()))(np.where(A3[v][y])[0])
ZZ=1140.-Y;HW=np.array([(ext('front',y)[1]-ext('front',y)[0])/2/1.012-FUZZ for y in Y]);FB=np.array([ext('side',y)[0]-S0.SX+FUZZ for y in Y])
def fit_head():
    for it in range(4):
        V,T=mc(Hd,(-270,-260,540),(270,320,1010),9.);w=[];b=[]
        for z in ZZ:
            k=np.abs(V[:,2]-z)<7;w.append(np.abs(V[k,0]).max());b.append(V[k,1].min())
        w=np.array(w);b=np.array(b);print('  width error',np.round(w-HW).astype(int),'back error',np.round(b-FB).astype(int))
        if it==3: break
        # ratios act on the bare shape under the 22 px of fur
        rw=(HW-22)/np.maximum(w-22,20);rb=(FB+22)/np.minimum(b+22,-20);o=np.argsort(ZZ);Hd.w*=np.interp(ZK,ZZ[o],rw[o]);Hd.b=np.clip(Hd.b*np.interp(ZK,ZZ[o],rb[o]),.7,1.5);Hd.make()
def neck(p): return np.maximum(S0.neck(p)-8+14*np.exp(-((p[...,2]-622)/22)**2)*sstep(90,150,p[...,1]),body(p)+13-60*sstep(10,46,p[...,2]-collar_z(tdir(p))))
# ------------------------------------------------------------------ pyjama top: body and sleeves in one piece
def body(p):
    z=np.clip(p[...,2],200,652);w=W(z);f=FR(z);b=BK(z);m=(f+b)/2;d=(f-b)/2;x=np.abs(p[...,0]);y=np.abs(p[...,1]-m);r=((x/w)**2.25+(y/d)**2.25)**(1/2.25);r=np.maximum(r,1e-6);return (1-1/r)*np.hypot(x,y)
def tdir(p): return np.arctan2(p[...,0]/214.,(p[...,1]-15)/185.)
def sleeve(p,s):
    a0,a1=sleeve_axis(s);d=(a1-a0);L=np.linalg.norm(d);d=d/L;e1=np.cross(d,[0,1,0.]);e1/=np.linalg.norm(e1);q=p-a0;t=q@d/L;u=q@e1;v=q[...,1]-(a1-a0)[1]*t;r1=np.interp(t,[-.6,-.4,-.2,0,.25,.5,1],[18,42,59,68,72,72.3,69.5]);r2=np.interp(t,[-.6,-.4,-.2,0,.25,.5,1],[28,56,76,84,84.5,82,79]);k=np.maximum(np.hypot(u/r1,v/r2),1e-6)
    return np.maximum((1-1/k)*np.hypot(u,v),(t-.99)*L),t
def cut(d,p): return np.maximum(np.maximum(d,p[...,2]-collar_z(tdir(p))+2),226-p[...,2])
def top(p): return cut(body(p),p)
def sleeve1(p,s): return cut(sleeve(p,s)[0],p)                             # a piece of its own, like a sewn sleeve: the arm can lift without tearing the top
# ------------------------------------------------------------------ arms: one oval per height  (z: |x|, F, half width, half depth)
AK=np.array([(200,335,88,14,18),(228,336,85,29,37),(260,333,76,44,57),(300,321,63,54,74),(340,316,48,58,84),(380,310,30,57,83),(420,298,15,58,79),(470,283,2,51,70),(520,262,0,42,58)],float);AI=[Pch(AK[:,0],AK[:,i]) for i in range(1,5)]
def arm(p,s):
    z=np.clip(p[...,2],200,520);cx,cf,rx,rf=(i(z) for i in AI);u=p[...,0]*s-cx;v=p[...,1]-cf;k=np.maximum(np.hypot(u/rx,v/rf),1e-6);sl,t=sleeve(p,s);return np.maximum(np.maximum(np.maximum((1-1/k)*np.hypot(u,v),(212-p[...,2])),p[...,2]-505),sl+9-500*sstep(.93,1.35,t))
def trousers(p): return smin(S0.trousers(p),ell(p,(0,-2,200),(30,82,78)),46)   # the gap between the legs is a little lower than in the first model
def furfoot(p,s):
    m=1-sstep(48,78,p[...,1]);c=p-np.array([s*126.,-4,0]);h=np.maximum((np.hypot(c[...,0]/52,c[...,1]/60)-1)*52,p[...,2]-158)   # the leg goes on up inside the trousers
    q=p.copy();q[...,2]=np.maximum(q[...,2],112);h=np.maximum(h,trousers(q)+10);return np.maximum(smin(foot(p,s)-7*m,h,10),GZ-p[...,2])
def rows(V,zs,hw,Fb,Ff,lo):
    """scale a part, height by height, until it fills the drawn outline"""
    for _ in range(3):
        w=[];b=[];f=[]
        for z in zs: k=np.abs(V[:,2]-z)<8;w.append(np.abs(V[k,0]).max());b.append(V[k,1].min());f.append(V[k,1].max())
        o=np.argsort(zs);I=lambda t,v:np.interp(V[:,2],np.array(zs)[o],(np.array(t)/np.array(v))[o]);k=sstep(lo[0],lo[1],np.abs(V[:,0]))
        V[:,0]*=1+(I(hw,w)-1)*k;V[:,1]*=np.where(V[:,1]<0,I(Fb,b),I(Ff,f))
    return V
if __name__=='__main__':
    t0=time.time();fit_head();P={}
    V,T=mc(Hd,(-270,-260,540),(270,320,1010),6.);keep=(V[T][:,:,2].max(1)>556);T=T[keep];P['head']=light(V,T,7000)
    V,T=mc(neck,(-230,-190,470),(230,215,700),9.);T=T[(V[T][:,:,2].min(1)>478)];P['neck']=light(V,T,900)
    V,T=mc(top,(-365,-250,220),(365,265,632),6.);n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9;c=V[T].mean(1)
    if np.sum(n*(c-[0,15,430]))<0: raise SystemExit('triangles point inwards')
    drop=(c[:,2]<229)|((c[:,2]>collar_z(tdir(c))-4)&(n[:,2]>.6)&(np.hypot(c[:,0]/200,(c[:,1]-15)/175)<.93))
    P['top']=light(V,T[~drop],5600)
    for s,q in((-1,'R'),(1,'L')):
        x0,x1=sorted((s*60,s*365));V,T=mc(lambda p:sleeve1(p,s),(x0,-120,330),(x1,120,632),5.);n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9;c=V[T].mean(1);t=sleeve(c,s)[1];a0,a1=sleeve_axis(s);d=(a1-a0)/np.linalg.norm(a1-a0);P['sleeve'+q]=light(V,T[~((t>.975)&(n@d>.8)|(body(c)<-46))],1150)
    V,T=mc(trousers,(-262,-245,74),(262,225,350),6.);T=T[(V[T][:,:,2].max(1)>84)&(V[T][:,:,2].min(1)<300)]
    ys=[960,1000,1030,1050];V=rows(V,[1140-y for y in ys],[(ext('back',y)[1]-ext('back',y)[0])/2-1 if y>970 else 231 for y in ys],[ext('side',y)[0]-S0.SX for y in ys],[149,114,106,104],(60,150));P['trousers']=light(V,T,3400);TV,TT=V,T
    for s,n in((-1,'R'),(1,'L')):                                            # his own right / left
        x0,x1=sorted((s*200,s*400));V,T=mc(lambda p:arm(p,s),(x0,-100,195),(x1,170,512),6.);T=T[V[T][:,:,2].min(1)<485];P['arm'+n]=light(V,T,1300)
        x0,x1=sorted((s*245,s*345));V,T=mc(lambda p:hand(p,s),(x0,50,185),(x1,140,278),3.);P['hand'+n]=light(V,T,420)
        x0,x1=sorted((s*50,s*222));V,T=mc(lambda p:furfoot(p,s),(x0,-100,GZ-6),(x1,165,166),4.);P['foot'+n]=light(V,T,1050)
        for k,cl in enumerate(CLAWS(s)+TOES(s)):
            q=np.array(cl);V,T=mc(lambda p:poly(p,[(c[:3],c[3]) for c in cl],4),q[:,:3].min(0)-24,q[:,:3].max(0)+24,2.4);P[f'claw{n}{k}']=light(V,T,70)
    def snap(f,k,n=2):                                                      # put the corners of the light mesh back on the true surface
        V=P[k][0]
        for _ in range(n): V=V-np.clip(f(V),-4,4)[:,None]*grad(f,V,2.)*.8
        P[k]=(V,P[k][1])
    snap(Hd,'head');snap(top,'top');snap(lambda p:sleeve1(p,-1),'sleeveR');snap(lambda p:sleeve1(p,1),'sleeveL')
    hv=P['head'][0];k=sstep(.01,.08,furry(hv))[:,None];hn=grad(Hd,hv,3.)*(1-k)+grad(Hd,hv,18.)*k;hn/=np.linalg.norm(hn,axis=1,keepdims=True)   # soft light on the step between face and fur
    N={'head':hn,'neck':grad(neck,P['neck'][0],3.),'top':grad(top,P['top'][0],2.)}
    for s,n in((-1,'R'),(1,'L')): N['sleeve'+n]=grad(lambda p:sleeve1(p,s),P['sleeve'+n][0],2.);N['arm'+n]=grad(lambda p:arm(p,s),P['arm'+n][0],2.);N['foot'+n]=grad(lambda p:furfoot(p,s),P['foot'+n][0],2.);N['hand'+n]=grad(lambda p:hand(p,s),P['hand'+n][0],1.)
    f=np.cross(TV[TT[:,1]]-TV[TT[:,0]],TV[TT[:,2]]-TV[TT[:,0]]);n=np.zeros_like(TV)
    for i in range(3): np.add.at(n,TT[:,i],f)
    from scipy.spatial import cKDTree
    use=np.unique(TT);_,ix=cKDTree(TV[use]).query(P['trousers'][0],k=60);n=n[use][ix].sum(1);N['trousers']=n/np.linalg.norm(n,axis=1,keepdims=True)
    import details;X=details.make(Hd,P);UV={}
    for k in('rimR','rimL'): N[k]=X[k][2];X[k]=X[k][:2]
    for k,v in X.items(): P[k]=v[:2]; UV[k]=v[2] if len(v)>2 else None
    np.savez_compressed(WORK+'/body.npz',**{k+'_V':v[0] for k,v in P.items()},**{k+'_T':v[1] for k,v in P.items()},**{k+'_N':v for k,v in N.items()},**{k+'_Q':v for k,v in UV.items() if v is not None},names=list(P),eyes=details.EYE_INFO,hw=Hd.w,hb=Hd.b)
    print({k:len(v[1]) for k,v in P.items() if "claw" not in k},"all",sum(len(v[1]) for v in P.values()),round(time.time()-t0,1),"s")
    # quick outline check against the drawings
    for v in('back','side','front'):
        im=Image.new('L',(1200,1200));d=ImageDraw.Draw(im)
        for V,T in P.values():
            x,y=project(V,v);q=np.stack([x,y],-1)[T]
            for t in q: d.polygon([tuple(a) for a in t],fill=255)
        m=np.asarray(im)>0;a=A3[v];print(v,'overlap',round((m&a).sum()/(m|a).sum(),3),'too big',int((m&~a).sum()),'too small',int((a&~m).sum()));o=np.zeros((1200,1200,3),np.uint8)+230;o[m&a]=(170,170,170);o[m&~a]=(230,60,50);o[a&~m]=(50,90,230);Image.fromarray(o).save(f'{WORK}/fit_{v}.png')
