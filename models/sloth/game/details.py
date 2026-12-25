"""The separate small parts: eyes, eyelids that close, nose, buttons, collar, hems and cuffs."""
import numpy as np
from skimage.measure import points_in_poly
from shapes import *
import shapes as S0
EYES=[(488.,331.,[(454.8,334.7),(459,321),(467.6,311.3),(483.6,303.8),(495.5,301.9),(509.4,306.4),(517.7,316.3),(521.9,328.3),(519.8,340.3),(512.2,350.9),(502.4,356.6),(481.6,360.1),(467.6,354.5),(457.9,345.3)],120.),
      (712.,330.,[(745.3,332),(741.9,319.9),(733.2,310),(721,302.7),(708,299.9),(692.8,303.7),(683.4,312.9),(679.8,327),(682.8,338.3),(691.5,348.9),(706.3,355.6),(722.4,358.1),(734.5,353.9),(742.6,345.4)],60.)]
EYE_INFO=[]                                                               # centre and radius of each eyeball: the eyelid bones turn round it
def grid(P,cu=False,cv=False):
    a,b=P.shape[:2];I=np.arange(a*b).reshape(a,b);i=np.arange(a if cv else a-1);j=np.arange(b if cu else b-1);i,j=np.meshgrid(i,j,indexing='ij');i2=(i+1)%a;j2=(j+1)%b
    A,B,C,D_=I[i,j],I[i,j2],I[i2,j2],I[i2,j];return P.reshape(-1,3),np.concatenate([np.stack([A,B,C],-1).reshape(-1,3),np.stack([A,C,D_],-1).reshape(-1,3)])
def out(V,T,c):
    """make every triangle look away from c (a point, or one point per vertex)"""
    n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);m=V[T].mean(1);c=np.asarray(c,float);c=c[T].mean(1) if c.ndim==2 else c;f=(n*(m-c)).sum(1)<0;T=T.copy();T[f]=T[f][:,::-1];return V,T
def loopc(q,n):
    q=np.array(q,float);o=[]
    for i in range(len(q)):
        a,b,c,d=q[i-1],q[i],q[(i+1)%len(q)],q[(i+2)%len(q)]
        for t in np.arange(12)/12: o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    o=np.array(o);o=np.vstack([o,o[:1]]);l=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(o,axis=0),axis=1))]);u=np.linspace(0,l[-1],n,endpoint=False);return np.stack([np.interp(u,l,o[:,k]) for k in(0,1)],-1)
def band(center,up,outw,h,t,closed=True):
    """soft flat trim; Q = (length along it, height across it from -1 to 1)"""
    ph=np.radians([-90,-52,-20,20,52,90,180]);c=np.sin(ph);s=np.cos(ph);c[-1]=0;s[-1]=-.5;c[[0,5]]*=.92
    P=center[:,None]+h/2*c[None,:,None]*up[:,None]+t*s[None,:,None]*outw[:,None];al=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(center,axis=0),axis=1))])
    V,T=grid(P,True,closed);V,T=out(V,T,np.repeat(center,7,0));return V,T,np.stack([np.repeat(al,7),np.tile(c,len(al))],-1)
def frame(fn,th,z):
    e=.01;du=fn(th+e,z)-fn(th-e,z);dz=fn(th,z+2)-fn(th,z-2);n=np.cross(du,dz);n/=np.linalg.norm(n,axis=1,keepdims=True);n*=np.sign((n*(fn(th,z)-[0,10,0])*[1,1,0]).sum(1))[:,None];return n
def make(Hd,P):
    X={};skin=Hd.skin;EYE_INFO.clear();HP=P['head'][0];hx,hy=project(HP,'front');push=np.zeros(len(HP))
    for i,(x,y,q,ang0) in enumerate(EYES):
        nm='RL'[i];L=loopc(q,36);ctr=np.array([x,y]);H1=rayv(skin,L[:,0],L[:,1]);p=ray(skin,x,y);vd=np.array([CX,D,CZ])-p;vd/=np.linalg.norm(vd);R=49.;sg=np.sign(x-600)
        c=np.array([p[0]-sg*15.,148.,p[2]-1]);f=lambda a:np.linalg.norm(a-c,axis=-1)-R;EYE_INFO.append(None)
        E1=rayv(f,L[:,0],L[:,1]);rg=[]                                    # eyeball: rings from the middle to just behind the lids
        for g in(.001,.25,.5,.75,.95,1.06): z=ctr+(L-ctr)*g;e_=rayv(f,z[:,0],z[:,1]);miss=np.abs(f(e_))>1.;e_[miss]=rg[-1][miss] if rg else c;rg.append(e_)   # a corner can lie outside the ball
        X['eye'+nm]=out(*grid(np.stack(rg),True),c)
        lift=((E1-H1)@vd);rings=[E1-vd*4.]
        for u in np.linspace(0,1,7):
            px=ctr+(L-ctr)*(1+.95*u);Hh=rayv(skin,px[:,0],px[:,1]);rings.append(Hh+vd*((lift+1.5)*(1-u)**2*(1+u*.9)+1.3*np.sin(np.pi*min(u*1.6,1))-(4. if u==1 else 0))[:,None])
        V,T=out(*grid(np.stack(rings),True),c);fn_=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);n=np.zeros_like(V)
        for q in range(3): np.add.at(n,T[:,q],fn_)
        n/=np.linalg.norm(n,axis=1,keepdims=True);k=np.repeat(np.clip((np.arange(len(rings))-2)/3,0,1),36)[:,None];n=n*(1-k)+grad(skin,V,4.)*k;X['rim'+nm]=(V,T,n/np.linalg.norm(n,axis=1,keepdims=True))
        an=np.arctan2(-(L[:,1]-y),L[:,0]-x);rt=.12+3.3*np.clip(np.cos(an-np.radians(ang0))+.25,0,1.25)/1.25;Lt=L+(L-ctr)/np.linalg.norm(L-ctr,axis=1,keepdims=True)*(rt*.35)[:,None];pt=rayv(f,Lt[:,0],Lt[:,1])+vd*.9
        tg=np.roll(pt,-1,0)-np.roll(pt,1,0);tg/=np.linalg.norm(tg,axis=1,keepdims=True);a=np.cross(tg,vd);a/=np.linalg.norm(a,axis=1,keepdims=True);b=np.cross(tg,a);ph=np.linspace(0,2*np.pi,5,endpoint=False)
        X['line'+nm]=out(*grid(pt[:,None]+rt[:,None,None]*(np.cos(ph)[None,:,None]*a[:,None]+np.sin(ph)[None,:,None]*b[:,None]),True,True),np.repeat(pt,5,0))
        # moving lid: part of a slightly bigger ball. Open = tucked in above the eye. It turns down 80 degrees to close.
        fw=(E1.mean(0)-c)*[1,1,0];fw/=np.linalg.norm(fw);EYE_INFO[-1]=[*c,R,np.degrees(np.arctan2(fw[0],fw[1]))];rt_=np.cross(fw,[0,0,1.]);rt_/=np.linalg.norm(rt_);up=np.cross(rt_,fw);el=np.radians(np.linspace(40,128,12));az=np.radians(np.linspace(-80,80,19));EL,AZ=np.meshgrid(el,az,indexing='ij')
        rr=R+1.4;q3=c+rr*(np.sin(AZ)[...,None]*rt_+np.cos(AZ)[...,None]*(np.cos(EL)[...,None]*fw+np.sin(EL)[...,None]*up));V,T=grid(q3);V,T=out(V,T,c);X['lid'+nm]=(V,T,np.stack([np.degrees(AZ).ravel(),np.degrees(EL).ravel()],-1))
        an=np.arctan2(-(hy-y),hx-x);la=np.arctan2(-(L[:,1]-y),L[:,0]-x);o=np.argsort(la);rl=np.interp(an,np.concatenate([la[o]-2*np.pi,la[o],la[o]+2*np.pi]),np.tile(np.linalg.norm(L-ctr,axis=1)[o],3));g=np.hypot(hx-x,hy-y)/rl;push=np.maximum(push,np.where(HP[:,1]>70,5.*np.clip((1.93-g)/.14,0,1)+34.*np.clip((1.5-g)/.25,0,1),0))
    P['head'][0][:,1]-=push
    # nose
    nc=np.array([8.5,262,761.]);nose=lambda p:smin(smin(ell(p,nc+(0,0,-4),(39.5,27,21)),ell(p,nc+(0,-2,9),(29,25,18.5)),14),ell(p,nc+(1,-2,-16),(20,18,12)),12);nos=[ray(nose,582,362),ray(nose,627,362)]
    def nose2(p):
        d=nose(p)
        for h in nos: d=-smin(-d,ell(p,h+(0,2,0),(9,9,7.9)),3)
        return d
    from body import mc,light;V,T=mc(nose2,nc-(48,36,36),nc+(48,36,40),2.4);T=T[V[T][:,:,1].max(1)>244];X['nose']=light(V,T,900)
    # collar, bottom hem, button strip
    th=np.linspace(-np.pi,np.pi,57)[:-1];c=torso(th,hem_z(th)-2,-1.);n=frame(torso,th,hem_z(th)+0*th);X['hem']=band(c,np.broadcast_to([0,0,1.],c.shape),n,27,5.4)
    th=np.linspace(-np.pi,np.pi,65)[:-1];zc=collar_z(th);c=torso(th,zc,-2.);tg=np.roll(c,-1,0)-np.roll(c,1,0);n=frame(torso,th,zc);up=np.cross(n,tg);up/=np.linalg.norm(up,axis=1,keepdims=True);up*=np.sign(up[:,2])[:,None];X['collar']=band(c,up,n,27,7.)
    zz=np.linspace(hem_z(0.)-14,collar_z(0.)+9,14);tt=np.full(14,np.radians(-2.2));c=torso(tt,zz,4.);n=frame(torso,tt,zz);sd=np.cross(n,np.gradient(c,axis=0));sd/=np.linalg.norm(sd,axis=1,keepdims=True);X['placket']=band(c,sd,n,10,3.2,False)
    for i,(x,y) in enumerate(((607,660),(606,762),(605,878))):
        zt=(CZ+((1140-y)-CZ)/1.095);p=torso(np.array([np.radians((x-600+CX)*.25)]),np.array([zt]),4.5)[0];nn=frame(torso,np.array([.02]),np.array([zt]))[0];pr=np.array([(.1,2.4),(7,2.6),(9.6,5.8),(12,6.2),(13.4,2.),(12.8,-3)]);a=np.cross([0,0,1.],nn);a/=np.linalg.norm(a);b=np.cross(nn,a);ph=np.linspace(0,2*np.pi,16,endpoint=False)
        V=p+pr[:,0,None,None]*(np.cos(ph)[None,:,None]*a+np.sin(ph)[None,:,None]*b)+pr[:,1,None,None]*nn;V,T=grid(V,True);n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);T=T if (n@nn).sum()>0 else T[:,::-1];X[f'button{i}']=(V,T,np.stack([np.outer(pr[:,0],np.cos(ph)).ravel(),np.outer(pr[:,0],np.sin(ph)).ravel()],-1))
    # sleeve and trouser cuffs
    for s in(-1,1):
        n_='R' if s<0 else 'L';a0,a1=sleeve_axis(s);d=(a1-a0);LL=np.linalg.norm(d);d=d/LL;e1=np.cross(d,[0,1,0.]);e1/=np.linalg.norm(e1);e2=np.array([0,1.,0]);ph=np.linspace(0,2*np.pi,32,endpoint=False)
        c=a0+d*LL*.96+np.cos(ph)[:,None]*69*e1+np.sin(ph)[:,None]*78.5*e2;X['cuff'+n_]=band(c,np.broadcast_to(d,c.shape),np.cos(ph)[:,None]*e1+np.sin(ph)[:,None]*e2,24,6)
        V=P['trousers'][0];k=np.abs(V[:,2]-93)<9;q=V[k&(V[:,0]*s>0)];C=np.array([s*129,3.,93.]);an=np.arctan2(q[:,1]-C[1],q[:,0]-C[0]);r=np.hypot(q[:,0]-C[0],q[:,1]-C[1]);o=np.argsort(an);rr=np.interp(ph,np.concatenate([an[o]-2*np.pi,an[o],an[o]+2*np.pi]),np.tile(r[o],3));rr=np.array([np.mean(rr[(np.arange(-1,2)+j)%32]) for j in range(32)])
        ou=np.stack([np.cos(ph),np.sin(ph),0*ph],-1);X['legcuff'+n_]=band(C+ou*(rr+1.5)[:,None],np.broadcast_to([0,0,1.],ou.shape),ou,25,5.4)
    return X
