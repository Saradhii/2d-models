"""Step 2. Unwrap the shape and paint one texture for it. The fur detail is taken from the drawings; painted light is removed first.
Reads work/body.npz, writes work/mesh.npz, textures/sloth_color.png and textures/sloth_normal.png"""
import os,sys,time;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H+'/..');sys.path.insert(0,H)
import numpy as np,xatlas,bpy
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter as gf,distance_transform_edt as edt,binary_erosion,map_coordinates
from scipy.interpolate import PchipInterpolator as Pch
from mathutils.bvhtree import BVHTree
from shapes import project,torso,W,FR,BK,hem_z,collar_z,sleeve_axis,D,CZ
import body as Bd
from body import sstep,WORK,Hd,face_sd
import details
from details import loopc
from scipy.spatial import cKDTree
RES=2048;R=H+'/../../../reference/characters/sloth/';t0=time.time();rng=np.random.default_rng(3)
hexc=lambda h:np.array([int(h.lstrip('#')[i:i+2],16) for i in(0,2,4)],float)/255
Z=np.load(WORK+'/body.npz',allow_pickle=True);names=[str(n) for n in Z['names']];Bd.Hd.w=Z['hw'];Bd.Hd.b=Z['hb'];Bd.Hd.make()
# ---------------------------------------------------------------- unwrap
big={'eye':2.2,'nose':1.5,'claw':.8,'neck':.6,'line':.5,'hand':1.1,'button':1.6,'rim':1.4,'lid':.8,'foot':.9,'head':1.12}
at=xatlas.Atlas();sc=[next((v for k,v in big.items() if n.startswith(k)),1.) for n in names]
for n,s in zip(names,sc): at.add_mesh((Z[n+'_V']*s).astype(np.float32),Z[n+'_T'].astype(np.uint32))
co=xatlas.ChartOptions();co.max_cost=6.;co.max_iterations=2;po=xatlas.PackOptions();po.resolution=RES;po.padding=5;po.bilinear=True;po.bruteForce=False
at.generate(co,po);print('atlas',at.width,at.height,'count',at.atlas_count,'charts',at.chart_count,'filled',round(at.utilization,2) if np.isscalar(at.utilization) else at.utilization,round(time.time()-t0,1),flush=True)
def smooth_n(V,T):
    _,inv=np.unique(np.round(V,3),axis=0,return_inverse=True);inv=inv.ravel();f=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);n=np.zeros((inv.max()+1,3))
    for i in range(3): np.add.at(n,inv[T[:,i]],f)
    n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9);return n[inv]
Vs=[];Ns=[];Us=[];Ts=[];Ps=[];Qs=[];o=0;AOs=[]
allV=[];allT=[];oo=0
for n in names:                                                           # things that make soft contact shadows
    if n.startswith(('lid','arm','hand','claw','hem','collar','cuff','legcuff','placket','button','rim','eye','line','nose')): continue
    allV.append(Z[n+'_V']);allT.append(Z[n+'_T']+oo);oo+=len(allV[-1])
bvh=BVHTree.FromPolygons(np.concatenate(allV).tolist(),np.concatenate(allT).tolist())
dirs=rng.normal(size=(40,3));dirs/=np.linalg.norm(dirs,axis=1,keepdims=True)
from mathutils import Vector
for i,n in enumerate(names):
    vm,ix,uv=at[i];V=Z[n+'_V'];T=Z[n+'_T'];N=smooth_n(V,T)
    if n+'_N' in Z: g=Z[n+'_N'];N=np.where((g*N).sum(1,keepdims=True)>.2,g,N)
    ao=np.ones(len(V))
    if not n.startswith(('eye','line','lid','rim','nose')):
        for k in range(len(V)):
            d=dirs+N[k]*1.001;d/=np.linalg.norm(d,axis=1,keepdims=True);p=Vector(V[k]+N[k]*2.5);s=0.
            for q in d:
                h=bvh.ray_cast(p,Vector(q),110.)[3]
                if h is not None: s+=1-h/110.
            ao[k]=1-s/len(d)
    if len(V)>300:                                                       # even out the shadows
        e=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]);e=np.concatenate([e,e[:,::-1]])
        for _ in range(8): a_=ao.copy();c_=np.ones(len(V));np.add.at(a_,e[:,0],ao[e[:,1]]);np.add.at(c_,e[:,0],1);ao=a_/c_
    Vs.append(V[vm]);Ns.append(N[vm]);Us.append(uv);Ts.append(ix.astype(int)+o);Ps.append(np.full(len(vm),i));AOs.append(ao[vm]);Qs.append(Z[n+'_Q'][vm] if n+'_Q' in Z else np.zeros((len(vm),2)));o+=len(vm)
V=np.concatenate(Vs);N=np.concatenate(Ns);UV=np.concatenate(Us);T=np.concatenate(Ts);PI=np.concatenate(Ps);Q=np.concatenate(Qs);AO=np.concatenate(AOs);print('mesh',len(V),len(T),round(time.time()-t0,1),flush=True)
# ---------------------------------------------------------------- where is every texture pixel on the body?
px=UV*RES;idx=np.full((RES,RES),-1,np.int32);bc=np.zeros((RES,RES,3),np.float32)
for t,(a,b,c) in enumerate(px[T]):
    x0,y0=np.floor(np.minimum(np.minimum(a,b),c)-1).astype(int);x1,y1=np.ceil(np.maximum(np.maximum(a,b),c)+1).astype(int);x0,y0=max(x0,0),max(y0,0);x1,y1=min(x1,RES),min(y1,RES)
    d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    if abs(d)<1e-9 or x1<=x0 or y1<=y0: continue
    X=np.arange(x0,x1)[None]+.5;Yy=np.arange(y0,y1)[:,None]+.5;v=((X-a[0])*(c[1]-a[1])-(Yy-a[1])*(c[0]-a[0]))/d;w=((b[0]-a[0])*(Yy-a[1])-(b[1]-a[1])*(X-a[0]))/d;u=1-v-w;e=-.02;m=(u>=e)&(v>=e)&(w>=e)
    if m.any(): s=(slice(y0,y1),slice(x0,x1));idx[s][m]=t;bc[s][m]=np.stack([u,v,w],-1)[m]
on=idx>=0;tt=T[idx[on]];b=bc[on][...,None].astype(float);P=(V[tt]*b).sum(1);Nn=(N[tt]*b).sum(1);Nn/=np.linalg.norm(Nn,axis=1,keepdims=True)+1e-9;q=(Q[tt]*b).sum(1);ao=(AO[tt]*b[...,0]).sum(1);pi=PI[tt[:,0]];print('texels',on.sum(),round(time.time()-t0,1),flush=True)
# ---------------------------------------------------------------- fur detail from the drawings, without their light
def drawing(v):
    a=np.asarray(Image.open(R+v+'.png').convert('RGBA')).astype(float)/255;c=a[...,:3];A=a[...,3]>.9;fur=A&(c[...,2]<c[...,1]+.02)&(c.max(-1)>.16)
    if v=='front': fur&=(Bd.SD<-3)
    if v=='side':
        yy,xx=np.mgrid[0:1200,0:1200];edge=np.interp(yy,[200,230,250,300,380,440,500,530],[770,740,700,672,660,662,684,740]);fur&=~((xx>edge)&(yy<530))
    fur=binary_erosion(fur,iterations=2);L=c@[.3,.59,.11];w=gf(fur.astype(float),16)+1e-4;lo=gf(L*fur,16)/w;d=np.where(fur,L/np.maximum(lo,.05),1.)
    return np.clip(d,.5,1.10),gf(binary_erosion(fur,iterations=3).astype(float),2),c
DR={v:drawing(v) for v in('front','side','back')}
smp=lambda im,x,y,o_=1:map_coordinates(im,[y,x],order=o_,mode='nearest')
def views(p,n,tilt=.25):
    """fur detail at p, mixed from the drawings that see it best"""
    s=p*[-1,1,1];s[:,0]=-np.abs(p[:,0]);acc=0;ws=1e-6
    for v,d,pp in(('back',(0,-1,tilt),p),('front',(0,1,tilt),p),('side',(1,0,tilt),s)):
        d=np.array(d,float);d/=np.linalg.norm(d);nn=n.copy();nn[:,0]=np.abs(nn[:,0]) if v=='side' else nn[:,0];w=np.clip(nn@d,0,1)**5;x,y=project(pp,v);w=w*np.clip(smp(DR[v][1],x,y)*1.4-.4,0,1);acc=acc+w*smp(DR[v][0],x,y);ws=ws+w
    return acc/ws,np.clip(ws*8,0,1)
FURB=hexc('C3AE9A');FURF=hexc('C3A690');FURA=hexc('AD8F7E')               # back of head, front of head, arms
def warm(c,d): return c*np.stack([d,d**1.07,d**1.13],-1)
col=np.zeros((len(P),3));hgt=np.zeros(len(P))
def noise(p,s,k=1.):
    q_=p/s;return (np.sin(q_[:,0]*1.7+np.sin(q_[:,2]*1.3)*2)+np.sin(q_[:,1]*1.9+np.sin(q_[:,0]*1.1)*2)+np.sin(q_[:,2]*2.3+np.sin(q_[:,1]*1.6)*2))/3*k
nm=np.array(names);isp=lambda *k:np.isin(pi,[i for i,n in enumerate(names) if n.startswith(k)])
# head: bare face in the front, fur everywhere else
FP=np.asarray(Image.open(H+'/../textures/face.png').convert('RGB')).astype(float)/255;FP=np.clip((FP**2.2*[1.12,1.24,1.22])**(1/2.2),0,1)
def frontpic(im,p): x,y=project(p,'front');k=im.shape[0]/1200;return np.stack([smp(im[...,i],x*k,y*k) for i in range(3)],-1)
m=isp('head','neck');p=P[m];n=Nn[m];d,ok=views(p,n)
CR=np.array([0,-48,985.]);v=p-CR;r=np.linalg.norm(v,axis=1);ph=np.arctan2(v[:,0],-v[:,1]);tri=np.abs((ph*150/150+1)%4-2)-1;dc=smp(DR['back'][0],600+tri*125,186+np.minimum(r,300));k=sstep(.55,.8,n[:,2])[:,None][:,0];k=np.maximum(k,1-ok);d=d*(1-k)+dc*k
base=FURB+(FURF-FURB)*sstep(-20,150,p[:,1])[:,None];c=warm(base,1+(d-1)*.80);f=(1-sstep(0,.45,Bd.furry(p)))*(pi[m]==names.index('head'));c=c*(1-f[:,None])+frontpic(FP,p)*f[:,None];q_=Bd.furry(p);col[m]=c*(1-.15*(sstep(.05,.3,q_)*(1-sstep(.7,.98,q_))*sstep(40,75,p[:,1])))[:,None];hgt[m]=(d-1)*(1-f)*3.2
def eyedist(p):
    """distance to the drawn eye outline (inside is minus) and how much we are on the lash side, up and outwards"""
    from skimage.measure import points_in_poly
    x,y=project(p,'front');d=np.full(len(p),99.);u=np.zeros(len(p))
    for ex,ey,q_,a0 in details.EYES:
        L=loopc(q_,120);j=np.hypot(x-ex,y-ey)<90;z_=np.stack([x[j],y[j]],-1);e=cKDTree(L).query(z_)[0];e*=np.where(points_in_poly(z_,L),-1,1);d[j]=e;an=np.arctan2(ey-y[j],x[j]-ex);u[j]=np.clip((np.cos(an-np.radians(a0))+.35)/1.35,0,1)
    return d,u
m=isp('rim');d_,u_=eyedist(P[m]);k=.85*np.exp(-np.maximum(d_,0)/(.6+4.*u_))*(.10+.90*u_);col[m]=frontpic(FP,P[m])*(1-k[:,None])+hexc('140D0B')*k[:,None]   # soft dark lash line round the eye
m=isp('eye');E=np.asarray(Image.open(H+'/../textures/eyes.png').convert('RGB')).astype(float)/255;d_,u_=eyedist(P[m]);k=sstep(-3.2,.3,d_)*(.55+.35*u_);col[m]=frontpic(E,P[m])*[.93,.92,.90]*(1-k[:,None])+hexc('140D0B')*k[:,None]
m=isp('line');col[m]=hexc('120C0A')
m=isp('lid');e=q[m,1];brown=(hexc('613B2A')**2.2*[.86,.95,1.0])**(1/2.2);k=(sstep(48.5,50.,e)*(1-sstep(54.5,56,e)))[:,None];col[m]=brown*(1+.05*noise(P[m],3.)[:,None])*(1-k)+hexc('120C0A')*k
m=isp('arm');p=P[m];d,ok=views(p,Nn[m],0.);d=1+(d-1)*ok;col[m]=warm(np.broadcast_to(FURA,p.shape),1+(d-1)*.85);hgt[m]=(d-1)*3.2
m=isp('foot');p=P[m];d,ok=views(p,Nn[m],0.);d=1+(d-1)*ok;k=sstep(48,70,p[:,1]+noise(p,5.,9.))[:,None];col[m]=warm(np.broadcast_to(FURA,p.shape),d)*(1-k)+hexc('A6623F')*(1+.04*noise(p,4.))[:,None]*k;hgt[m]=(d-1)*3*(1-k[:,0])
m=isp('hand');p=P[m];col[m]=hexc('AC6B4C')*(1+.04*noise(p,3.))[:,None]
m=isp('claw');p=P[m];g=np.zeros(m.sum())
for i in np.unique(pi[m]):
    j=pi[m]==i;f=p[j,1] if names[i][-1] in '3456' else -p[j,2];g[j]=(f-f.min())/(np.ptp(f)+1e-6)
col[m]=hexc('6A584C')*(1-g[:,None])+hexc('43372F')*g[:,None]
m=isp('nose');p=P[m];col[m]=hexc('37322F')*(1+.05*noise(p,2.2))[:,None];hgt[m]=noise(p,2.)*.10;k=np.minimum(*[np.linalg.norm((p-h)*[1,.6,1.1],axis=1) for h in(np.array([-10.,284,752]),np.array([32.,284,752]))]);h_=[S for S in ()]
from shapes import ray,ell,smin
nc=np.array([8.5,262,761.]);nf=lambda p:smin(smin(ell(p,nc+(0,0,-4),(39.5,27,21)),ell(p,nc+(0,-2,9),(29,25,18.5)),14),ell(p,nc+(1,-2,-16),(20,18,12)),12)
k=np.zeros(len(p))
for hp in(ray(nf,582,362),ray(nf,627,362)): k=np.maximum(k,1-sstep(.75,1.12,np.linalg.norm((p-hp-[0,-1,0])/[9,9,7.9],axis=1)))
col[m]=col[m]*(1-k[:,None])+hexc('070606')*k[:,None]
# ---------------------------------------------------------------- pyjamas: stripes measured in the front and back drawing
LIGHT,DARK,TRIM=hexc('B5A0D1'),hexc('A58CC6'),hexc('B39AD5')
FD=[(379,393),(416,439),(469,498),(532,562),(590,629),(661,689),(718,745),(771,792),(812,827)];BD=[(395,411),(431,456),(484,513),(548,578),(629,659),(674,694),(728,757),(781,796)]
FL=[(385,398),(420,443),(468,498),(526,553),(579,621),(650,675),(702,728),(753,776),(794,811)];BL=[(397,406),(429,456),(486,517),(549,578),(628,656),(686,695),(713,740),(767,798)]
def lut(xf,af,xb,ab,fd,bd,arc):
    """dark stripes round the whole body, as angles; the unseen sides are filled with the same rhythm"""
    I=lambda x,a:(lambda o_:lambda v:np.interp(v,x[o_],a[o_]))(np.argsort(x));f,g=I(xf,af),I(xb,ab);A=[tuple(f(v) for v in s) for s in fd];B=[tuple(sorted(g(v)%(2*np.pi) for v in s)) for s in bd];B.sort();S=[(a%(2*np.pi),b%(2*np.pi)) if a>=0 else (a+2*np.pi,b+2*np.pi) for a,b in A]
    S=[(a,b if b>a else b+2*np.pi) for a,b in S];hi=max(b for a,b in A);lo=2*np.pi+min(a for a,b in A)
    for u,w_ in((hi,B[0][0]),(B[-1][1],lo)):
        k=max(int(round((w_-u)*arc/52)),1);e=(w_-u)/(2*k-1) if k>1 else w_-u
        for i in range(k-1): S.append((u+e*(2*i+1),u+e*(2*i+2)))
    t=np.linspace(0,2*np.pi,8192,endpoint=False);L=np.zeros(8192)
    for a,b in S+B: L[((t>=a)&(t<b))|((t+2*np.pi>=a)&(t+2*np.pi<b))]=1
    return lambda th:np.interp(np.mod(th,2*np.pi)/(2*np.pi)*8192,np.arange(8193),np.append(gf(L,2.2,mode='wrap'),gf(L,2.2,mode='wrap')[0]))
tf=np.linspace(-1.5,1.5,600);tb=np.linspace(np.pi-1.5,np.pi+1.5,600);qf=torso(tf,np.full(600,CZ+(1140-848-CZ)*(1-235/D)));qb=torso(tb,np.full(600,CZ+(1140-780-CZ)*(1+195/D)*1.0));TOPL=lut(project(qf)[0],tf,project(qb,'back')[0],tb,FD,BD,215.)
def seamline(d,w): return np.exp(-(d/w)**2)
def cloth(p,s,dark=0.,stitch=0.):
    s=s*(1-.38*sstep(40,-60,p[:,1]));c=LIGHT*(1-s[:,None])+DARK*s[:,None];wv=.012*np.sin(p[:,2]*2.1+p[:,0]*1.1)*np.sin((p[:,0]+p[:,1])*1.9)+.012*noise(p,9.);return c*(1+wv-.42*dark-.22*stitch)[:,None]
m=isp('top');p=P[m];z=np.clip(p[:,2],200,652);f,bk,w=FR(z),BK(z),W(z);th=np.arctan2(p[:,0]/w,(p[:,1]-(f+bk)/2)/((f-bk)/2));s=TOPL(th);db=Bd.body(p);dk=np.zeros(len(p))
back=p[:,1]<0;dk=np.maximum(dk,seamline(p[:,0],1.1)*back*.5);st=((np.abs(p[:,0]-3.4)<1.1)&back&((p[:,2]/6.5)%1<.6)).astype(float)
dk=np.maximum(dk,seamline(p[:,1]-7,1.2)*(np.abs(p[:,0])>100)*.85);col[m]=cloth(p,s,dk,st);hgt[m]=-dk*1.2
for sd,q_ in((-1,'sleeveR'),(1,'sleeveL')):
    m=isp(q_);pj=P[m];ds,t=Bd.sleeve(pj,sd);a0,a1=sleeve_axis(sd);d=(a1-a0)/np.linalg.norm(a1-a0);e1=np.cross(d,[0,1,0.]);e1/=np.linalg.norm(e1);u=pj-a0;ph=np.arctan2(u[:,1]-3*t,u@e1);s=sstep(.23,.27,np.abs((ph*9/(2*np.pi)+.25+.5)%1-.5));dk=seamline(Bd.body(pj),1.5)*.75;col[m]=cloth(pj,s,dk);hgt[m]=-dk*1.2
TZ=np.arange(88,250,12.);TW=np.array([np.abs(Z['trousers_V'][np.abs(Z['trousers_V'][:,2]-z)<9][:,0]).max()+1 for z in TZ])
def tr_angle(p):
    wz=np.interp(p[:,2],TZ,TW);a=np.arcsin(np.clip(p[:,0]/wz,-1,1));a=np.where(p[:,1]>-4,a,np.pi-a);dz=np.interp(p[:,2],[80,120,200,240],[90,98,172,200]);a2=np.arctan2(p[:,0]/wz,(p[:,1]+4)/dz);a=(a+np.pi)%(2*np.pi)-np.pi;w_=sstep(.84,.97,np.abs(p[:,0]/wz));df=(a2-a+np.pi)%(2*np.pi)-np.pi;return a+df*w_
VT=Z['trousers_V'];x_,y_=project(VT);kf=(np.abs(y_-985)<9)&(VT[:,1]>20);xb,yb=project(VT,'back');kb=(np.abs(yb-1000)<9)&(VT[:,1]<-20);TRL=lut(x_[kf],tr_angle(VT[kf]),xb[kb],tr_angle(VT[kb])%(2*np.pi),FL,BL,205.)
m=isp('trousers');p=P[m];s=TRL(tr_angle(p));dk=seamline(p[:,0],1.1)*.5*(p[:,2]>112);dk=np.maximum(dk,seamline(p[:,1]-7,1.2)*(np.abs(p[:,0])>150)*.85);col[m]=cloth(p,s,dk);hgt[m]=-dk*1.2
m=isp('hem','collar','cuff','legcuff','placket');p=P[m];st=((np.abs(np.abs(q[m,1])-.62)<.075)&((q[m,0]/6.5)%1<.62)).astype(float);col[m]=TRIM*(1.02+.012*noise(p,7.)-.12*st)[:,None];hgt[m]=-st*.4
m=isp('button');u=q[m];r=np.hypot(*u.T);h_=np.minimum(np.hypot(u[:,0]-3.3,u[:,1]),np.hypot(u[:,0]+3.3,u[:,1]));k=1-sstep(1.5,2.4,h_);col[m]=(hexc('B08FD0')*(1-.10*sstep(9,7.5,r)*(r>6))[:,None])*(1-k[:,None])+hexc('6F5392')*k[:,None]
ao=np.where(pi==names.index('neck'),np.maximum(ao,.45+.35*sstep(40,-30,P[:,1])),ao);ao=np.where(isp('top','sleeve'),np.maximum(ao,.6),ao);soft=np.clip(ao,.25,1)**np.where(isp('top','sleeve','trousers','hem','collar','cuff','legcuff','placket','button'),.42,.6)
def edge(k,d,w,s): soft[k]=soft[k]*(1-s*np.clip(1-d/w,0,1)**2)              # soft shadow next to a trim
k=isp('top');p=P[k];cz=collar_z(tdir(p) if False else Bd.tdir(p));edge(k,np.maximum(cz-13-p[:,2],0),22,.22)
for sd in(-1,1):
    a0,a1=sleeve_axis(sd);d=a1-a0;LL=np.linalg.norm(d);d=d/LL;k=isp('sleeve')&(P[:,0]*sd>150)
    t=(P-a0)@d;edge(k&(t>.5*LL),np.maximum(.96*LL-12-t[k&(t>.5*LL)],0),16,.16);k=isp('arm')&(P[:,0]*sd>0);edge(k,np.maximum(t[k]-.96*LL-10,0),34,.45)
k=isp('head','neck');edge(k,np.maximum(P[k][:,2]-Bd.collar_z(Bd.tdir(P[k]))-10,0),34,.38)
k=isp('trousers');edge(k,np.maximum(212-P[k][:,2],0),30,.30);k=isp('foot');edge(k,np.maximum(82-P[k][:,2],0),24,.40)
k=isp('top')&(P[:,1]>0);edge(k,np.maximum(np.abs(P[k][:,0]+6)-6,0),9,.20);soft=soft;soft=np.where(isp('eye'),1,soft);tint=np.stack([soft**.92,soft**1.05,soft**1.02],-1);col=np.clip(col*tint,0,1)
# ---------------------------------------------------------------- write pictures, growing the edges so no gaps show
def grow(a):
    d,ii=edt(~on,return_indices=True);return a[ii[0],ii[1]]
C=np.zeros((RES,RES,3));C[on]=col;C=grow(C);os.makedirs(H+'/textures',exist_ok=True);Image.fromarray((np.clip(C,0,1)*255+.5).astype(np.uint8)).save(H+'/textures/sloth_color.png')
G=np.zeros((RES,RES));G[on]=hgt;G=gf(grow(G),.6);gy,gx=np.gradient(G);k=1.0;nx,ny=-gx*k,gy*k;l=np.sqrt(nx**2+ny**2+1);NM=np.stack([nx/l,ny/l,1/l],-1);inner=edt(on)>2;NM[~inner]=[0,0,1];Image.fromarray((NM*127.5+127.5+.5).astype(np.uint8)).resize((1024,1024),Image.BOX).save(H+'/textures/sloth_normal.png')
np.savez_compressed(WORK+'/mesh.npz',V=V,N=N,UV=UV,T=T,PI=PI,AO=AO,idx=idx,names=np.array(names),eyes=Z['eyes']);print('done',round(time.time()-t0,1))
