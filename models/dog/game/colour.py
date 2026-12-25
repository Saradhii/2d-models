"""Step 2b. Mix the drawings into two textures with the same layout: one for seeing him from the front or back, one for the sides.
Broad colours are mixed softly, single hairs come from one drawing only."""
import os,time,json,pickle,sys;H=os.path.dirname(os.path.abspath(__file__))
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gf,distance_transform_edt as edt,map_coordinates,binary_erosion as ero
from scipy.spatial import cKDTree
from shapes import *
from paint import WORK,RES,VS,lin,srgb,basis,camn
from masks import masks,pic,classes
from concurrent.futures import ProcessPoolExecutor as PE
import body as Bd,skeleton as sk
t0=time.time();MZ=np.load(WORK+'/mesh.npz');V,N,UV,T,PI,W,names=(MZ[k] for k in('V','N','UV','T','PI','W','names'));names=[str(n) for n in names];MIDX=MZ['idx'];X=np.load(WORK+'/texels.npz');P,Nn,pi,on=(X[k] for k in('P','Nn','pi','on'));P=P.astype(float);RV=pickle.load(open(WORK+'/views.pkl','rb'));nT=len(P)
TRI=MIDX[on]
st=lambda *k:np.isin(pi,[i for i,m in enumerate(names) if m.startswith(k)])
D3={v:lin(pic(v)[...,:3]) for v in('front','back','side')};E3={v:lin(pic(v,True)[...,:3]) for v in D3};M3={v:masks(v) for v in D3}
# ---------------------------------------------------------------- the soft light: drawing = plain colour x light(direction)
NP={}
for v in D3:
    idx,bc=RV[v][5],RV[v][6];ok=idx>=0;n=(N[T[idx[ok]]]*bc[ok][...,None]).sum(1);ps=(W[T[idx[ok]]]*bc[ok][...,None]).sum(1);n=sk.skin(n*0,ps,sk.POSES[v],n)[1];NP[v]=(ok,camn(n/np.linalg.norm(n,axis=1,keepdims=True),v))
def dirv(az,el): a,e=np.radians([az,el]);return np.array([np.sin(a)*np.cos(e),np.sin(e),np.cos(a)*np.cos(e)])
NK=[];RK=[]
for v in D3:
        ok,n=NP[v];m=(ero(M3[v]['A'],iterations=8)&(M3[v]['fur']|M3[v]['pack']))[ok];r=(gf(D3[v][::1],(3,3,0))/np.maximum(gf(E3[v],(3,3,0)),.02))[ok];k=np.where(m)[0][::61];NK.append(n[k]);RK.append(r[k])
NK=np.concatenate(NK);R=np.clip(np.concatenate(RK),.1,2.5)
def fit(key):
    A=basis(NK,key);reg=np.diag([0,1,0.])*len(A)*.02;c=np.linalg.solve(A.T@A+reg,A.T@R);e=np.abs(A@c-R).mean();return c,e
BRIGHT=1.30                                                               # a little extra light, so no colour has to be brighter than white
best=min(((fit(dirv(a,e))[1],a,e) for a in(-70,-50,-30) for e in(20,40,60)));KEY=dirv(*best[1:]);C,_=fit(KEY);C=C*BRIGHT
print('light error',round(best[0],3),'key from',best[1:],'\n',np.round(C,3),round(time.time()-t0,1),flush=True)
L=lambda n:np.maximum(basis(n,KEY)@C,.16)
# ---------------------------------------------------------------- plain colours seen by every drawing
def low(a,m,s): w=gf(m.astype(float),s)+1e-4;return np.stack([gf(a[...,i]*m,s)/w for i in range(3)],-1)
S_=14.;furp=st('body','head','tail','ear','arm','rim');packp=st('bag','strap');LO=np.zeros((nT,3));WL=np.zeros(nT);HI=np.zeros((nT,3));WH=np.zeros(nT)
smp=lambda im,x,y:np.stack([map_coordinates(im[...,i],[y-.5,x-.5],order=1,mode='nearest') for i in range(3)],-1)
KIND=np.zeros(nT,int);KN=['fur','head','ear','pack','leather','nose','eye','fur','claw','mouth','tail','ring']
for a_,b_ in(('head',1),('rim',11),('ear',2),('bag',3),('strap',3),('buckle',4),('tab',4),('tie',4),('nose',5),('eye',6),('claw',8),('lid',-1),('tail',10)): KIND[st(a_)]=b_
IM=Bd.in_mouth(P);KIND[st('tongue')|(st('head')&(P[:,1]>150)&(P[:,2]>652)&(P[:,2]<735)&((IM>.2)|((IM>-1.5)&(P[:,1]<252))))]=9
def dim(h,m): l=h@np.array([.3,.6,.1]);return h*(np.maximum(l,m)/np.maximum(l,1e-3))[:,None]     # hairs never get darker than this
def gather(v):
    ok,f,x,y,cn,_,_=RV[v];u='side' if v=='side2' else v;CL=classes(u);im=D3[u];o_=np.zeros(nT);lo_=np.zeros((nT,3));hi_=np.zeros((nT,3))
    for q,nme in enumerate(KN):
        m=CL[nme];k=np.where((KIND==q)&ok&(f>.03))[0]
        if m.sum()<30 or len(k)==0: continue
        d,ii=edt(~m,return_indices=True);sd=edt(m)-d;ext=im[ii[0],ii[1]]                    # colours grow outwards a few pixels, so soft drawing edges never leak in
        lf=low(im,m,S_ if q<4 or q>=10 else 5.);s=map_coordinates(sd,[y[k]-.5,x[k]-.5],order=1,mode='nearest');lo=smp(lf,x[k],y[k]);full=smp(ext,x[k],y[k]);e_=sstep(-3.,-11.,s)[:,None];full=full*(1-e_)+lo*e_;r=22. if q<4 or q>=10 else 12.
        o_[k]=sstep(-r,-r*.4,s)*(.25+.75*sstep(-2,3,s));lo_[k]=lo;hi_[k]=dim(np.clip(full/np.maximum(lo,1e-3),.12,4.),(.40 if q in(0,10) or (q==1 and v!='front') else .12))
    if v.startswith('side'): o_[st('head')&(P[:,1]>192)&(P[:,2]>803)&(np.abs(P[:,0])<80)&(Nn[:,2]>.30)]*=.02      # top of the muzzle: the side drawing has the shadow of the eye there
    k=np.where(o_>.004)[0];return v,(k,lo_[k]/L(cn[k]),hi_[k],o_[k],f[k])
with PE(4) as ex: AL=dict(ex.map(gather,VS))
print('gathered',round(time.time()-t0,1),flush=True)
# the side drawing has its own colour mood: match it to front and back where they overlap
base=np.zeros((nT,3));bw=np.zeros(nT)
for v in('front','back'): k,lo,_,o,f=AL[v];w=o*np.clip(f-.3,0,1);base[k]+=lo*w[:,None];bw[k]+=w
def gain(m):
    r=[]
    for v in('side','side2'): k,lo,_,o,f=AL[v];j=m[k]&(o>.6)&(f>.4)&(bw[k]>.15);r.append(base[k[j]]/bw[k[j]][:,None]/np.maximum(lo[j],1e-3))
    return np.median(np.concatenate(r),0)
GF,GB=gain(furp),gain(packp);print('side drawing against front and back: fur',np.round(GF,2),'bag',np.round(GB,2))
CR=classes('front')['head']|classes('front')['ring']
def mix(look):
    LO=np.zeros((nT,3));WL=np.zeros(nT);HI=np.zeros((nT,3));WH=np.zeros(nT);SG=np.ones((nT,3));SG[furp]=np.clip(GF,.7,1.4)**(.45 if look=='A' else 0);SG[packp]=np.clip(GB,.7,1.4)**(.45 if look=='A' else 0)
    CF=np.zeros(nT);FM=np.zeros(nT);NEYE=(np.min([np.hypot(P[:,0]-e[0],P[:,2]-e[2]) for e in Bd.EYEC],0)<46)&(P[:,1]>150)&(P[:,2]>812)&(Nn[:,1]>.30)
    SB=np.full(nT,.46) if look=='A' else np.where(st('head','rim'),1.5,2.6)   # how much the side drawing counts
    SH=np.ones(nT)                                                             # single hairs on the side of the head stay the ones of the side drawing, front hairs would look stretched there
    if look=='A':                                                             # what front or back can see at all, even at a flat angle, takes their paint
        for v in('front','back'): k,_,_,o,f=AL[v];q=k[(o>.03)&(f>np.where(np.isin(KIND[k],[1,2,10,11]),.05,.30))&furp[k]];SB[q]=.10;SH[q[KIND[q]==1]]=4.
    SO=np.zeros(nT)
    for v in VS:
        k,lo,hi,o,f=AL[v]
        if v.startswith('side'): SO[k]=np.maximum(SO[k],o)
        if v.startswith('side'):
            lo=lo*SG[k]
        b=np.ones(len(k)) if v in('front','back') else SB[k];b=b*np.where(np.isin(KIND[k],[5,9])|NEYE[k],1. if v=='front' else (.03 if look=='A' else np.where(st('nose')[k],1.,.05)),1.);wl=o**2*np.clip((f-.02)*b,0,3)**4;wh=o**2*np.clip((f-.02)*b*(SH[k] if v.startswith('side') else 1),0,3)**10;CF[k]=np.maximum(CF[k],sstep(.12,.5,o)*sstep(.05,.2,f));FM[k]=np.maximum(FM[k],o*f);LO[k]+=lo*wl[:,None];WL[k]+=wl;HI[k]+=hi*wh[:,None];WH[k]+=wh
    have=WL>1e-9;lowc=LO/np.maximum(WL,1e-12)[:,None];hic=np.where((have&(WH>1e-26))[:,None],HI/np.maximum(WH,1e-30)[:,None],1.);conf=CF*have;
    lum=lowc@np.array([.3,.6,.1]);k=st('body','head','arm','tail','rim')&np.isin(KIND,[0,1,10])&(FM<.6)&((P[:,1]<90)|~st('head'));lowc=lowc*np.where(k&(lum>1e-6),(np.maximum(lum,.19)/np.maximum(lum,1e-6))**.8,1.)[:,None]   # no dark stains of the drawn shadows
    if look=='B':                                                             # the brow seen from the side: the drawing has the eye's shadow there, so use the fur colour next to it
        de=np.min([np.linalg.norm(P-e,axis=1) for e in Bd.EYEC],0);h=np.isin(KIND,[1,11])&(P[:,2]>835);tg=np.median(lowc[h&(de<120)&(SO>.6)],0);w=.85*sstep(125,85,de)*h*(1-sstep(.2,.6,SO));lowc=lowc*(1-w[:,None])+tg*w[:,None]
    # ---------------------------------------------------------------- places no drawing shows: same colours as the fur next to them, hairs from the back of the head
    tri=TRI;vc=np.zeros((len(V),3));vw=np.zeros(len(V));q=np.where(conf>.4)[0]
    for j in range(3): i=T[tri[q],j];vw+=np.bincount(i,minlength=len(V));vc+=np.stack([np.bincount(i,lowc[q,c],minlength=len(V)) for c in range(3)],1)
    vc/=np.maximum(vw,1)[:,None]
    for i,n in enumerate(names):
        k=np.where(PI==i)[0];g=k[vw[k]>8];b=k[vw[k]<=8]
        if len(b)==0: continue
        if len(g)==0: g=np.where(PI==names.index('bag' if n.startswith('strap') else 'body'))[0];g=g[vw[g]>8]
        d,j=cKDTree(V[g]).query(V[b],k=min(40,len(g)));w=1/(d+12.)**3;vc[b]=(vc[g[j]]*w[...,None]).sum(1)/w.sum(1,keepdims=True)
    def tex_bary():
        px=UV*RES;yy,xx=np.where(on);a,b,c=(px[T[tri,j]] for j in range(3));d=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]);X_,Y_=xx+.5,yy+.5;v_=((X_-a[:,0])*(c[:,1]-a[:,1])-(Y_-a[:,1])*(c[:,0]-a[:,0]))/d;w=((b[:,0]-a[:,0])*(Y_-a[:,1])-(b[:,1]-a[:,1])*(X_-a[:,0]))/d;return np.stack([1-v_-w,v_,w],-1)
    bcT=tex_bary();fillc=(vc[T[tri]]*bcT[...,None]).sum(1)
    bk=D3['back'];lf=low(bk,ero(M3['back']['fur'],iterations=2),S_);HB=np.clip(bk/np.maximum(lf,1e-3),.3,2.);tr=lambda t,a,b:a+np.abs((t/(b-a))%2-1)*(b-a);HF=lambda u,v:smp(HB,tr(u,500,700),tr(v,195,345));wn=np.abs(Nn.astype(float))**5;wn/=wn.sum(1,keepdims=True);hf=HF(P[:,1]+60.,P[:,2]*1.)*wn[:,:1]+HF(P[:,0]*1.,P[:,2]*1.)*wn[:,1:2]+HF(P[:,0]*1.,P[:,1]*1.)*wn[:,2:];fur=furp[:,None];hf=np.where(fur,.55+.45*hf,1.)*.84;c_=conf[:,None];out=(lowc*c_+fillc*(1-c_))*(hic*c_+hf*(1-c_))
    r,g,b=out.T;a,d=(.86,.62) if look=='A' else (.92,.76);out=np.where(furp[:,None],np.stack([r,np.minimum(g,a*r),np.minimum(b,d*r)],1),np.where(packp[:,None],np.stack([r,np.minimum(g,1.4*r),np.minimum(b,.62*g)],1),out))   # no blue shadows in the fur and on the bag
    # ---------------------------------------------------------------- face extras
    hm=(KIND==9)&~st('tongue');out=np.where((hm&(conf<.6))[:,None],lin(np.array([8,4,5])/255.),out)
    tl=st('tail');g3=srgb(np.clip(out,0,1));bad=tl&((g3.max(1)<.42)|(g3[:,1]>g3[:,0]*.93));out[bad]=np.median(out[tl],0)      # the shadow of the bag at the tip of the tail
    # eyelids: when they are closed they show the brow fur above the eye, and a dark line of lashes
    m=st('lid');ec=Bd.EYEC[(P[m][:,0]>0).astype(int)];q=P[m]-ec;el=np.degrees(np.arctan2(q[:,2],q[:,1]));rr=np.hypot(q[:,1],q[:,2]);e2=np.radians(el-88);px,py=project(Bd.turn(ec+np.stack([q[:,0],rr*np.cos(e2),rr*np.sin(e2)],1)),'front')
    y0=237.;c_=smp(low(D3['front'],CR,1.2),px,y0-9-np.clip(py-y0,-6,70)*.62)/L(np.array([[.05,.30,.95]]))*1.12;dk=np.maximum(sstep(44,46.,el)*(1-sstep(51.,54,el)),sstep(59,62,el)*(1-sstep(69,72,el)))[:,None];out[m]=c_*(1-dk)+lin(np.array([26,16,12])/255.)*dk
    C8=np.zeros((RES,RES,3));C8[on]=srgb(np.clip(out,0,1));ii=edt(~on,return_indices=True)[1];C8=C8[ii[0],ii[1]];os.makedirs(H+'/textures',exist_ok=True);im8=(np.clip(C8,0,1)*255+.5).astype(np.uint8);Image.fromarray(im8).save(H+'/textures/dog_'+('color' if look=='A' else 'side')+'.png',compress_level=1);return look,np.percentile(out,[50,99,99.9]).round(3)
with PE(2) as ex: print('brightest',dict(ex.map(mix,'AB')))
json.dump({'key':KEY.tolist(),'coef':C.tolist()},open(WORK+'/light.json','w'));print('texture',round(time.time()-t0,1),flush=True)
# ---------------------------------------------------------------- quick picture of the result, seen like the drawings
if len(sys.argv)>1:
    for v in D3:
        tx=lin(np.asarray(Image.open(H+'/textures/dog_'+('side' if v=='side' else 'color')+'.png')).astype(float)/255)
        ok,n=NP[v];idx,bc=RV[v][5],RV[v][6];uv=(UV[T[idx[ok]]]*bc[ok][...,None]).sum(1)*RES;c=smp(tx,uv[:,0],uv[:,1])*L(n);o=np.zeros((1200,1200,4));o[ok]=np.concatenate([srgb(np.clip(c,0,1)),np.ones((len(c),1))],1);Image.fromarray((o*255+.5).astype(np.uint8)).save(f'{sys.argv[1]}/r_{v}.png')
    print('pictures',round(time.time()-t0,1))
