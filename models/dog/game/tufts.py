"""Step 3b. Fluffy fur for every angle: small pointed blades that lie on the body and lift a little at the tip.
Every blade carries the paint that lies under it, so the fur still shows the drawing. Writes work/tufts.npz"""
import os,time;H=os.path.dirname(os.path.abspath(__file__))
import numpy as np
from scipy.spatial import cKDTree
from shapes import *
from paint import WORK,RES
import body as Bd
t0=time.time();rng=np.random.default_rng(7);M=np.load(WORK+'/mesh.npz');V,N,UV,T,PI,W=(M[k] for k in('V','N','UV','T','PI','W'));names=[str(n) for n in M['names']];X=np.load(WORK+'/texels.npz');on=X['on'];yy,xx=np.where(on);TU=np.stack([xx+.5,yy+.5],1)/RES;P,Nn,pi=X['P'].astype(float),X['Nn'].astype(float),X['pi']
A3=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1)/2;SC=np.sqrt(np.bincount(pi,minlength=len(names))/np.maximum(np.bincount(PI[T[:,0]],A3,minlength=len(names)),1))   # texture pixels per unit, for every part
hard=cKDTree(V[np.isin(PI,[i for i,n in enumerate(names) if n.startswith(('bag','strap','buckle','tab','tie'))])]);claw=cKDTree(V[np.isin(PI,[i for i,n in enumerate(names) if n.startswith('claw')])]);nose=cKDTree(V[PI==names.index('nose')])
nrm=lambda d:d/np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-6)
CROWN=np.array([4.,-5.,1040.])
def flow(kind,p):
    X_,F,Z=p.T;s=np.sign(X_)+(X_==0);o=0*X_
    if kind=='head':
        d=nrm(p-CROWN);low=sstep(1010,850,Z)[:,None];d=d*(1-.6*low)+np.array([0,0,-1.])*low                    # from the crown, down all round
        br=(sstep(120,170,F)*sstep(840,870,Z)*(1-sstep(935,975,Z)))[:,None];d=d*(1-br)+nrm(np.stack([X_*.9+s*12,o,o+60.-np.abs(X_)*.9],1))*br    # brow: up and outwards
        mz=(sstep(185,225,F)*sstep(850,828,Z))[:,None];q=nrm(np.stack([X_,o-60.,(Z-812.)*1.1-26],1));return d*(1-mz)+q*mz      # muzzle: away from the nose
    if kind=='tail': t=tailpos(p);i=np.clip((t*59).astype(int),0,57);d=TC[i+1]-TC[i];d=nrm(np.stack([o,d[:,0],d[:,1]],1));c=np.stack([o,*TC[i].T],1);return d+.35*nrm(p-c)
    if kind=='arm': return np.stack([s*.16,o-.05,o-1.],1)
    if kind=='ear': return np.stack([s*.20,o-.05,o-1.],1)
    return np.stack([s*.14*sstep(20,120,np.abs(X_)),o-.10*np.sign(F),o-1.],1)
def scatter(part,gap,keep):
    tr=T[PI[T[:,0]]==part];q=V[tr];A=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1);n=int(A.sum()/2/gap**2*10);i=rng.choice(len(tr),n,p=A/A.sum());r=rng.random((n,2));r=np.where(r.sum(1,keepdims=True)>1,1-r,r);p=q[i,0]+r[:,:1]*(q[i,1]-q[i,0])+r[:,1:]*(q[i,2]-q[i,0]);p=p[keep(p)];t=cKDTree(p);dead=np.zeros(len(p),bool);out=[]
    for j in range(len(p)):
        if dead[j]: continue
        out.append(j);dead[t.query_ball_point(p[j],gap)]=True
    return p[out]
O={k:[] for k in 'VNUTW'};nv=0;PROF=(.30,1.,.72)
def blades(part,kind,p,ln,wd,lift,up):
    d=flow(kind,p);e=p+nrm(d)*ln;p=p[free(p+nrm(d)*ln*.8,8)&((eye(e)>60)|(part!='head'))]                             # never over the straps
    for q in (1.,.62,.38):                                                 # where the paint is cut: try a shorter blade
        ok=grow(part,kind,p,ln*q,wd*q**.4,[x*q**.5 for x in lift],up*q**.5,q>.5);p=p[~ok]
        if len(p)==0: break
def grow(part,kind,p,ln,wd,lift,up,strict):
    global nv
    i=names.index(part);k=np.where(pi==i)[0][::2];tree=cKDTree(P[k]);vk=np.where(PI==i)[0];vt=cKDTree(V[vk]);n=len(p);R=4;L=ln*rng.uniform(.75,1.25,n);w=wd*rng.uniform(.8,1.25,n);tip=up*rng.random(n)**2.2;jit=rng.normal(0,.12,(n,3));bend=rng.normal(0,.10,n);cur=p.copy();vs=[];ns=[];us=[];ok=np.ones(n,bool)
    root=k[tree.query(p)[1]];u0=TU[root];p0=P[root];mid=[]
    for r in range(R):
        q=k[tree.query(cur)[1]];g=Nn[q];b=P[q];d=flow(kind,b)+jit;d-=(d*g).sum(1,keepdims=True)*g;d=nrm(d);sd=nrm(np.cross(d,g));d=d+sd*(bend*r)[:,None];h=(lift[r]+tip*(r/(R-1))**1.6)[:,None]
        for s in((-1,1) if r<R-1 else (0,)):
            e=b+sd*(s*(w*PROF[r] if r<R-1 else w*0)/2)[:,None];qe=k[tree.query(e)[1]];ue=TU[qe];gap=np.linalg.norm(ue-u0,axis=1)*RES;fine=(gap<1.5*SC[i]*np.linalg.norm(P[qe]-p0,axis=1)+5)&(np.linalg.norm(P[qe]-e,axis=1)<9);ok&=fine;before=us[-2] if r and r<R-1 else (us[-1]+us[-2])/2 if r else u0;vs.append(e+g*h);ns.append(nrm(g+sd*s*.18));us.append(np.where(fine[:,None],ue,before))   # where the paint is cut there, stretch the last bit
        cur=b+d*(L/(R-1))[:,None]
    face=np.abs(Nn[root][:,[0,1]]).max(1)>.80;keep=ok if strict else ok|~face    # no patched blades where a drawing looks straight at the fur
    vs,ns,us=([q[keep] for q in a] for a in(vs,ns,us));n=int(keep.sum());done=keep if strict else np.ones(len(keep),bool)
    I=np.arange(n);J=lambda q:nv+q*n+I
    for v_,n_,u_ in zip(vs,ns,us):
        dd,jj=vt.query(v_,k=3);ww=1/(dd+1.);ww/=ww.sum(1,keepdims=True);O['V'].append(v_);O['N'].append(n_);O['U'].append(u_);O['W'].append((W[vk[jj]]*ww[...,None]).sum(1))
    t=[]
    for r in range(R-2): a,b,c,d_=J(2*r),J(2*r+1),J(2*r+2),J(2*r+3);t+=[np.stack([a,b,d_],1),np.stack([a,d_,c],1)]
    t.append(np.stack([J(2*R-4),J(2*R-3),J(2*R-2)],1));t=np.concatenate(t);O['T'].append(t);nv+=len(vs)*n;return done
free=lambda p,r=9:hard.query(p)[0]>r
eye=lambda p:np.min([np.linalg.norm(p-e,axis=1) for e in Bd.EYEC],0)
rim=cKDTree(V[np.isin(PI,[i for i,n in enumerate(names) if n.startswith('rim')])])
def fhead(p): m=Bd.in_mouth(p);return (eye(p)>62)&(rim.query(p)[0]>9)&(nose.query(p)[0]>22)&((m<np.where(p[:,2]>700,-34,-9))|(p[:,1]<150))&free(p,7)
G=1.0;h=names.index('head');p=scatter(h,13.*G,fhead);fc=(p[:,1]>150)|((p[:,1]>60)&(p[:,2]<760));cr=np.linalg.norm((p-CROWN)*[1,1,.5],axis=1)<52
blades('head','head',p[~fc&~cr],56,14,(.3,2.4,3.8,4.2),12);blades('head','head',p[fc&~cr],36,11.5,(.2,1.2,1.9,2.),6);blades('head','head',p[cr],50,12,(.3,6,13,22),26)
b=names.index('body');blades('body','body',scatter(b,14.6*G,lambda p:free(p,11)&(claw.query(p)[0]>13)&(p[:,2]>GZ+15)&(p[:,2]>95)&(p[:,2]<800)),54,15,(.3,2.2,3.6,4.),10)
blades('body','body',scatter(b,11.*G,lambda p:(claw.query(p)[0]>13)&(p[:,2]>GZ+12)&(p[:,2]<=95)),20,10,(.2,1.6,2.4,2.),5)
for s in 'RL':
    a=names.index('arm'+s);blades('arm'+s,'arm',scatter(a,14.*G,lambda p:free(p,6)&(claw.query(p)[0]>10)),50,14.5,(.3,2.2,3.6,4.),10)
    e=names.index('ear'+s);blades('ear'+s,'ear',scatter(e,12.5*G,lambda p:free(p,3)),38,12.5,(.2,1.5,2.4,2.6),7)
blades('tail','tail',scatter(names.index('tail'),12.5*G,lambda p:free(p,3)),58,13.5,(.3,2.4,3.8,4.2),11)
Vc,Nc,Uc,Wc,Tc=(np.concatenate(O[k]) for k in 'VNUWT');Vc[:,2]=np.maximum(Vc[:,2],GZ+1)
f=np.cross(Vc[Tc[:,1]]-Vc[Tc[:,0]],Vc[Tc[:,2]]-Vc[Tc[:,0]]);fl=(f*Nc[Tc[:,0]]).sum(1);print('facing out',round((fl>0).mean(),3))
f0=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);print('body facing out',round(((f0*N[T[:,0]]).sum(1)>0).mean(),3))
np.savez_compressed(WORK+'/tufts.npz',V=Vc,N=Nc,U=Uc,W=Wc,T=Tc);print('blades',len(Tc)//5,'triangles',len(Tc),round(time.time()-t0,1))
