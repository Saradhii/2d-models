"""Step 1. The shape of the game dog: rounded shapes measured from the drawings, then pulled onto the drawn outlines.
Writes work/body.npz"""
import os,time;H=os.path.dirname(os.path.abspath(__file__))
import numpy as np,fast_simplification as fs
from concurrent.futures import ProcessPoolExecutor as PE
from scipy.ndimage import distance_transform_edt as edt,gaussian_filter as gf,binary_opening,map_coordinates
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes,points_in_poly
from PIL import Image,ImageDraw
from shapes import *
import skeleton as sk
WORK=H+'/work';REF=H+'/../../../reference/characters/dog/';os.makedirs(WORK,exist_ok=True)
YAW=np.radians(sk.POSES['front']['Root'][1])
def turn(p,a=YAW):
    """the front drawing sees him turned a little"""
    q=np.array(p,float);X,F=q[...,0].copy(),q[...,1].copy();q[...,0]=X*np.cos(a)+F*np.sin(a);q[...,1]=F*np.cos(a)-X*np.sin(a);return q
def rays(f,x,y,t0=1900.):
    """points on surface f that the front drawing shows at pixels x,y"""
    x,y=np.asarray(x,float),np.asarray(y,float);d=np.stack([x-CX['front'],0*x-D,(1140-y)-CZ],-1);d/=np.linalg.norm(d,axis=1,keepdims=True);d=turn(d,-YAW);c=turn(np.array(CAM['front'],float),-YAW);t=np.full(len(x),t0)
    for _ in range(150):
        e=f(c+t[:,None]*d);t=np.minimum(t+e*.7,2900)
        if np.abs(e).max()<.03: break
    return c+t[:,None]*d
# ------------------------------------------------------------------ face, traced on the front drawing
MOUTH=[(569,414),(584,412),(598,408),(612,402),(620,398.5),(627,396),(634,398.5),(643,403),(656,408),(668,411.5),(675,413),(671,423),(664,434),(655,446),(645,453),(634,457),(624,458),(612,455.5),(600,449),(588,438),(577,426)]
EYES=[(559.5,266.,[(535.3,269.3),(536.9,258.8),(542.7,249.8),(551.7,243.5),(562.2,241),(571.7,244),(578,249.8),(582.3,257.7),(582.8,267.2),(580.2,275.7),(572.8,281.5),(562.2,285.4),(550.6,289.0),(543.2,286.8),(537.4,279.9)]),
      (671.,264.5,[(648.8,253.5),(654,245),(664.6,239.8),(675.2,240.8),(685.7,247.2),(692,256.7),(693.6,267.2),(691,277.8),(684.7,285.6),(673,284.1),(662.5,279.9),(653.6,275.1),(649.0,265.1)])]
def loopc(q,n):
    q=np.array(q,float);o=[]
    for i in range(len(q)):
        a,b,c,d=q[i-1],q[i],q[(i+1)%len(q)],q[(i+2)%len(q)]
        for t in np.arange(12)/12: o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    o=np.array(o);o=np.vstack([o,o[:1]]);l=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(o,axis=0),axis=1))]);u=np.linspace(0,l[-1],n,endpoint=False);return np.stack([np.interp(u,l,o[:,k]) for k in(0,1)],-1)
def sdimg(q):
    m=Image.new('L',(2400,2400));ImageDraw.Draw(m).polygon([(a*2,b*2) for a,b in loopc(q,200)],fill=255);m=np.asarray(m)>0;return (edt(m)-edt(~m))[::2,::2]/2
MSD=sdimg(MOUTH)
def in_mouth(p): x,y=project(turn(p),'front');return map_coordinates(MSD,[y,x],order=1,mode='nearest')
EYEC=np.array([(-52.6,181.,849.5),(51.5,181.,850.5)]);EYER=35.
def head(p):
    d=solidhead(p)
    for c in EYEC:                                                        # eye sockets
        r=np.hypot((p[...,0]-c[0])/1.05,p[...,2]-c[2]);dent=16*np.exp(-(r/27)**4)*sstep(120,170,p[...,1]);d=d+dent
    m=in_mouth(p);cut=np.maximum(-m,214-p[...,1]);return -smin(-d,cut,3.)
# ------------------------------------------------------------------ backpack straps, buckles, leather bits, claws
def grid(P,cu=False,cv=False):
    a,b=P.shape[:2];I=np.arange(a*b).reshape(a,b);i=np.arange(a if cv else a-1);j=np.arange(b if cu else b-1);i,j=np.meshgrid(i,j,indexing='ij');i2=(i+1)%a;j2=(j+1)%b
    A,B,C,E=I[i,j],I[i,j2],I[i2,j2],I[i2,j];return P.reshape(-1,3),np.concatenate([np.stack([A,B,C],-1).reshape(-1,3),np.stack([A,C,E],-1).reshape(-1,3)])
def out(V,T,c):
    n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);m=V[T].mean(1);c=np.asarray(c,float);c=c[T].mean(1) if c.ndim==2 else c;f=(n*(m-c)).sum(1)<0;T=T.copy();T[f]=T[f][:,::-1];return V,T
def ribbon(P,Nn,hw,th,m=44):
    """a soft flat band along the points P, facing Nn"""
    t=np.linspace(0,1,len(P));u=np.linspace(0,1,m);C=np.stack([Pch(t,np.array(P,float)[:,i])(u) for i in range(3)],-1);n=np.stack([Pch(t,np.array(Nn,float)[:,i])(u) for i in range(3)],-1);tg=np.gradient(C,axis=0);tg/=np.linalg.norm(tg,axis=1,keepdims=True);n-=(n*tg).sum(1,keepdims=True)*tg;n/=np.linalg.norm(n,axis=1,keepdims=True);w=np.cross(tg,n)
    a=np.radians([0,28,60,90,120,152,180,270]);sx=np.sign(np.cos(a))*np.abs(np.cos(a))**.6*hw;sy=np.sin(a)*th;sy[-1]=-th*1.2;V,T=grid(C[:,None]+sx[None,:,None]*w[:,None]+sy[None,:,None]*n[:,None],True);return out(V,T,np.repeat(C,8,0))
def onbody(P,Nn,B,up):
    """lay a line of points on the pulled body, up px above the fur"""
    V,T=B;N=normals(V,T);t=cKDTree(V);P=np.array(P,float);Nn=np.array(Nn,float);Nn/=np.linalg.norm(Nn,axis=1,keepdims=True)
    for _ in range(4): d,i=t.query(P,k=12);w=np.exp(-(d/12.)**2)+1e-9;h=(((P[:,None]-V[i])*N[i]).sum(-1)*w).sum(1)/w.sum(1);k=np.array(up,float)-h;P=P+Nn*k[:,None]*.8
    return P
def laid(B,up,P,Nn,*a): return ribbon(onbody(P,Nn,B,up),Nn,*a)
def strap(s,B): return laid(B,[5,5,5,5,5,5,5,5,5,2,-3],[(s*122,-104,656),(s*134,-60,673),(s*139,-12,677),(s*143,34,668),(s*146,74,640),(s*147,103,600),(s*146,123,555),(s*147,134,505),(s*151,137,455),(s*156,128,420),(s*160,112,396)],[(s*.75,-.2,.6),(s*.8,-.1,.6),(s*.82,.05,.57),(s*.78,.35,.5),(s*.66,.62,.42),(s*.5,.82,.25),(s*.4,.9,.1),(s*.36,.93,.02),(s*.36,.93,-.02),(s*.4,.9,-.1),(s*.45,.85,-.15)],20.5,6.)
def strap2(s,B): return laid(B,[2,4,4,4,4,3,2],[(s*120,-100,424),(s*150,-84,428),(s*171,-52,434),(s*181,-8,440),(s*181,40,446),(s*170,84,450),(s*158,106,452)],[(s*.5,-.85,0),(s*.65,-.75,0),(s*.88,-.45,0),(s*1,-.05,0),(s*1,.15,0),(s*.8,.6,0),(s*.6,.8,0)],15.,5.,26)
def box(c,r,n=4.):
    c,r=np.array(c,float),np.array(r,float);return lambda p:((np.abs((p-c)/r)**n).sum(-1)**(1/n)-1)*r.min()
def mc(f,lo,hi,h):
    ax=[np.arange(l,u+h,h) for l,u in zip(lo,hi)];G=np.stack(np.meshgrid(*ax,indexing='ij'),-1);v=f(G.reshape(-1,3)).reshape(G.shape[:3]);V,T,_,_=marching_cubes(v,0,spacing=(h,)*3);V=V+np.array(lo)
    if (np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])*(V[T].mean(1)-V.mean(0))).sum()<0: T=T[:,::-1]
    return V,T
def light(V,T,n):
    if len(T)<=n: return V,T.astype(int)
    a,b=fs.simplify(V.astype(np.float32),np.ascontiguousarray(T).astype(np.int32),target_count=int(n),agg=7);return a.astype(float),b.astype(int)
CLAWP=[(-1,434,1122,54),(-1,467,1124,82),(-1,519,1121,90),(1,710,1123,90),(1,757,1122,82),(1,795,1117,54)]
def claw(i): s,x,y,F=CLAWP[i];k=D/(D-F);X=(x-CX['front'])/k-F*np.sin(YAW);Z=CZ+(600-y)/k;return lambda p:np.maximum(smin(cap(p,(X,F-8,Z+12),(X,F+3,Z+4),6.5,6.5),cap(p,(X,F+3,Z+4),(X,F+5,Z-7),6.5,4.),5),GZ+.5-p[...,2])
PARTS={'body':(body,(-215,-200,8),(215,225,745),6.,9000),'head':(head,(-182,-100,540),(182,330,1012),4.,9500),'tail':(tail,(-100,-400,170),(100,-60,470),6.,1700),'bag':(bag,(-164,-256,340),(164,-60,740),5.,2600),'nose':(NOSE,(-60,250,725),(60,345,825),2.,1500),'tongue':(TONGUE,(-45,170,655),(45,285,725),4.,300)}
for s,q,(a,b) in((1,'L',(0,1)),(-1,'R',(1,0))):
    m=lambda lo,hi,s=s:((s*(lo[0] if s>0 else hi[0]),*lo[1:]),(s*(hi[0] if s>0 else lo[0]),*hi[1:]))
    PARTS['ear'+q]=(EAR[s],*m((100,-30,690),(240,145,952)),5.,950);PARTS['arm'+q]=(ARM[s],*m((90,-100,256),(315,120,662)),6.,1700)
    PARTS['buckle'+q]=(box((s*149,139,508),(19,7,21)),*m((122,125,480),(176,156,536)),3.,260)
    PARTS['tab'+q]=(box((s*87,-240,626),(12,8,14)),*m((70,-256,606),(104,-226,648)),3.,120);PARTS['tie'+q]=(box((s*86,-240,559),(11,12,30)),*m((70,-262,522),(102,-222,596)),3.,200)
for i in range(6): s,x,y,F=CLAWP[i];X=(x-600)/1.03-F*np.sin(YAW);PARTS['claw'+('L' if s>0 else 'R')+str(i)]=(claw(i),(X-12,F-24,14),(X+12,F+20,62),2.5,80)
def build(n): f,lo,hi,h,k=PARTS[n];return (n,*light(*mc(f,lo,hi,h),k))
def smooth(V,T,n=2,lam=.5,mu=-.52):
    """even out little bumps without shrinking"""
    e=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]);e=np.concatenate([e,e[:,::-1]]);c=np.bincount(e[:,0],minlength=len(V))[:,None]
    for _ in range(n):
        for l in(lam,mu): a=np.stack([np.bincount(e[:,0],V[e[:,1],q],minlength=len(V)) for q in range(3)],1)/np.maximum(c,1);V=V+l*(a-V)
    return V
def normals(V,T):
    _,inv=np.unique(np.round(V,2),axis=0,return_inverse=True);inv=inv.ravel();f=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);n=np.zeros((inv.max()+1,3))
    for i in range(3): np.add.at(n,inv[T[:,i]],f)
    n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9);return n[inv]
def raster(P,W,v,names=None,pose=None):
    im=Image.new('L',(1200,1200));d=ImageDraw.Draw(im)
    for n in names or P:
        V,T=P[n];x,y=project(sk.skin(V,W[n],pose or sk.POSES[v]),v)
        for t in np.stack([x,y],-1)[T]: d.polygon([tuple(a) for a in t],fill=255)
    return np.asarray(im)>0
def pull(P,W,rounds=5):
    """move the shapes so their outline lies on the drawn outline in every drawing"""
    GOAL={}
    for v in('front','side','back'): a=np.asarray(Image.open(REF+v+'.png'))[...,3]>127;a=binary_opening(a,iterations=4);GOAL[v]=gf(edt(a)-edt(~a),1.5)
    GOAL['side2']=GOAL['side'];gr={v:np.gradient(g) for v,g in GOAL.items()};fur=[n for n in P if n in('body','head','tail','bag') or n.startswith(('ear','arm'))]
    for it in range(rounds):
        got={n:[] for n in fur}
        for v in('front','back','side','side2'):
            m=raster(P,W,v);sd=edt(m)-edt(~m);dv=np.array(VDIR[v],float)
            for n in fur:
                V,T=P[n];q,nn=sk.skin(V,W[n],sk.POSES[v],normals(V,T));x,y=project(q,v);cam=np.array(CAM[v],float)-q;cam/=np.linalg.norm(cam,axis=1,keepdims=True);s=lambda a:map_coordinates(a,[y,x],order=1,mode='nearest')
                k=(np.abs((nn*cam).sum(1))<.42)&(np.abs(s(sd))<4.5);g=np.clip(s(GOAL[v]),-26,26)
                if v.startswith('side') and n in('head',): k&=~((q[:,1]>95)&(q[:,2]<705))           # the beard and mouth differ: the front drawing wins
                if v.startswith('side') and n=='bag': k&=q[:,2]>430                                   # the back drawing wins
                if v=='front' and n in('bag','tail'): k[:]=False
                if v=='side' and n in('body',): k&=~((q[:,0]>20)&(q[:,2]<215));                       # only the near leg
                if v=='side2' and n in('body',): k&=~((q[:,0]<-20)&(q[:,2]<215))
                if n=='head': k&=(np.min([np.linalg.norm(V-c,axis=1) for c in EYEC],0)>62)&(np.linalg.norm(V-[0,310,778],axis=1)>62)
                gx,gy=s(gr[v][1]),s(gr[v][0]);l=np.maximum(np.hypot(gx,gy),.2);mv=np.stack([-gx/l*g,-gy/l*g],-1);u=np.zeros((len(V),3))   # step on the picture, outwards
                if v=='front': u[:,0]=mv[:,0]
                elif v=='back': u[:,0]=-mv[:,0]
                else: u[:,1]=mv[:,0]
                u[:,2]=-mv[:,1];M=np.tensordot(W[n],sk.matrices(sk.POSES[v]),1)[:,:,:3];u=(np.swapaxes(M,1,2)@u[:,[0,2,1]][...,None])[...,0][:,[0,2,1]];got[n].append((V[k],u[k],(1.6 if v=='back' else 1.3 if v=='front' else 1.)*np.ones(k.sum())))
        for n in fur:
            a=np.concatenate([g[0] for g in got[n]]);u=np.concatenate([g[1] for g in got[n]]);w=np.concatenate([g[2] for g in got[n]])
            if len(a)<4: continue
            r=26. if it<2 else 18.;V,T=P[n];dd,i=cKDTree(a).query(V,k=min(24,len(a)));e=np.exp(-(dd/r)**2)*w[i];mv=(u[i]*e[...,None]).sum(1)/(e.sum(1,keepdims=True)+.35)
            nv=V+mv*.85;nv[:,2]=np.maximum(nv[:,2],GZ);P[n]=(smooth(nv,T,1) if n!='bag' else nv,T)
        print('  round',it,{v:round(float((lambda m,a:(m&a).sum()/(m|a).sum())(raster(P,W,v),np.asarray(Image.open(REF+v+'.png'))[...,3]>127)),3) for v in('front','side','back')},flush=True)
    return P
def shape_nose(P):
    """stretch the nose until its outline is the drawn one"""
    from masks import NOSE as Q
    V,T=P['nose'];L=loopc(Q,240);c=np.array([627.,336.]);la=np.arctan2(L[:,1]-c[1],L[:,0]-c[0]);lr=np.linalg.norm(L-c,axis=1);o=np.argsort(la);la,lr=la[o],lr[o]
    for _ in range(4):
        x,y=project(turn(V),'front');a=np.arctan2(y-c[1],x-c[0]);r=np.hypot(x-c[0],y-c[1]);b=((a+np.pi)/(2*np.pi)*48).astype(int)%48;mr=np.array([r[b==i].max() if (b==i).any() else np.nan for i in range(48)]);mr=np.where(np.isnan(mr),np.nanmean(mr),mr);mr=np.array([mr[(np.arange(-1,2)+i)%48].max() for i in range(48)]);mr=(np.roll(mr,1)+2*mr+np.roll(mr,-1))/4;ac=(np.arange(48)+.5)/48*2*np.pi-np.pi
        s=np.interp(a,la,lr,period=2*np.pi)/np.interp(a,ac,mr,period=2*np.pi);k=D/(D-V[:,1]);V=V.copy();V[:,0]+=(x-c[0])*(s-1)/k;V[:,2]-=(y-c[1])*(s-1)/k
        x,y=project(turn(V),'front');V[:,0]-=((x.min()+x.max())/2-627.5)/1.13;V[:,2]+=((y.min()+y.max())/2-335.7)/1.13
    P['nose']=(smooth(V,T,1),T)
def add_straps(P):
    for s,q in((1,'L'),(-1,'R')):
        P['strapU'+q]=strap(s,P['body']);P['strapD'+q]=strap2(s,P['body']);V=P['strapU'+q][0];k=np.abs(V[:,2]-508)<14;c=V[k][V[k][:,1].argsort()[-20:]].mean(0);B=P['buckle'+q][0];P['buckle'+q]=(B+[c[0]-s*149,c[1]-139+1.5,0],P['buckle'+q][1])
        for n in('tab','tie'):                                             # sit on the back of the bag
            V,T=P[n+q];b=P['bag'][0];c=V.mean(0);k=(np.abs(b[:,0]-c[0])<16)&(np.abs(b[:,2]-V[:,2].max())<16);P[n+q]=(V+[0,b[k,1].min()-2-c[1],0],T)
wide=lambda a:.26+.74*sstep(-.75,-.05,np.sin(a))   # how far the skin ring reaches: short below the eye, where the muzzle starts
def eyes(P):
    """eyeballs, the skin ring round them and lids that can turn down"""
    X={};HV=P['head'][0];hx,hy=project(turn(HV),'front');push=np.zeros(len(HV));skin=solidhead
    for i,(x,y,q) in enumerate(EYES):
        nm='RL'[i];c=EYEC[i];L=loopc(q,40);ctr=np.array([x,y]);f=lambda a:np.linalg.norm(a-c,axis=-1)-EYER;E1=rays(f,L[:,0],L[:,1]);vd=turn(np.array([0,1.,0]),-YAW);rg=[]
        for g in(.001,.25,.5,.75,.95,1.05): z=ctr+(L-ctr)*g;rg.append(rays(f,z[:,0],z[:,1]))
        X['eye'+nm]=out(*grid(np.stack(rg),True),c)
        H1=rays(skin,L[:,0],L[:,1]);lift=((E1-H1)@vd);rings=[E1-vd*4.]
        for u in np.linspace(0,1,8): px=ctr+(L-ctr)*(1+wide(np.arctan2(-(L[:,1]-y),L[:,0]-x))[:,None]*u);Hh=rays(skin,px[:,0],px[:,1]);rings.append(Hh+vd*((lift+.8)*(1-u)**2*(1+u*.8)+2.*np.sin(np.pi*u)-(3. if u==1 else 0))[:,None])
        X['rim'+nm]=out(*grid(np.stack(rings),True),c-np.array([0,60,0]))
        el=np.radians(np.linspace(46,134,12));az=np.radians(np.linspace(-84,84,19));EL,AZ=np.meshgrid(el,az,indexing='ij');r=EYER+1.1;V=c+r*np.stack([np.sin(AZ),np.cos(AZ)*np.cos(EL),np.cos(AZ)*np.sin(EL)],-1);X['lid'+nm]=out(*grid(V),c)
        an=np.arctan2(-(hy-y),hx-x);la=np.arctan2(-(L[:,1]-y),L[:,0]-x);o=np.argsort(la);rl=np.interp(an,np.concatenate([la[o]-2*np.pi,la[o],la[o]+2*np.pi]),np.tile(np.linalg.norm(L-ctr,axis=1)[o],3));g=1+(np.hypot(hx-x,hy-y)/rl-1)/wide(an);push=np.maximum(push,np.where(HV[:,1]>120,4.*np.clip((1.96-g)/.14,0,1)+26.*np.clip((1.55-g)/.25,0,1),0))
    HV=HV.copy();HV[:,1]-=push;P['head']=(HV,P['head'][1]);P.update(X);return P
if __name__=='__main__':
    t0=time.time()
    with PE(4) as ex: P={n:(V,T) for n,V,T in ex.map(build,PARTS)}
    for n in('body','head','tail','earL','earR','armL','armR'): P[n]=(smooth(*P[n],3),P[n][1])
    print('shapes',round(time.time()-t0,1),'s',flush=True);W={n:sk.weights(n,V) for n,(V,T) in P.items()};R0={n:V.copy() for n,(V,T) in P.items()}
    P=pull(P,W);P=eyes(P);shape_nose(P);HV,HT=P['head'];HV=HV.copy();d=cKDTree(P['nose'][0]).query(HV)[0];k=HV[:,1]>255;HV[k,1]-=(11*np.clip((26-d[k])/14,0,1));P['head']=(HV,HT)   # the nose sits on top of the fur
    add_straps(P);R0.update({n:P[n][0] for n in P if n not in R0});W={n:sk.weights(n,R0[n]) for n in P}
    N={n:normals(*P[n]) for n in P}
    np.savez_compressed(WORK+'/body.npz',names=list(P),**{n+'_V':v[0] for n,v in P.items()},**{n+'_T':v[1] for n,v in P.items()},**{n+'_N':v for n,v in N.items()},**{n+'_W':v for n,v in W.items()})
    print({n:len(v[1]) for n,v in P.items() if 'claw' not in n},'all',sum(len(v[1]) for v in P.values()),round(time.time()-t0,1),'s')
