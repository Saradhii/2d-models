"""Step 2. Put the drawings themselves on the shape. Every spot takes its pixels from the drawing that sees it best;
the drawn light is taken out first, with the same soft light the game uses, so the game picture gives the drawing back.
Reads work/body.npz, writes work/mesh.npz, work/light.json and textures/dog_color.png"""
import os,time,json;H=os.path.dirname(os.path.abspath(__file__))
import numpy as np,xatlas
from PIL import Image
from concurrent.futures import ProcessPoolExecutor as PE
from scipy.ndimage import gaussian_filter as gf,distance_transform_edt as edt,map_coordinates,binary_erosion as ero
from scipy.spatial import cKDTree
from shapes import *
import skeleton as sk
from masks import masks,pic
WORK=H+'/work';RES=2048;VS=('front','back','side','side2')
lin=lambda c:np.where(c>.04045,((np.maximum(c,0)+.055)/1.055)**2.4,c/12.92);srgb=lambda c:np.where(c>.0031308,1.055*np.maximum(c,1e-9)**(1/2.4)-.055,c*12.92)
def camn(n,v):
    """normal as the camera sees it: right, up, towards the camera (the left side uses the mirrored side drawing)"""
    X,F,Z=n[...,0],n[...,1],n[...,2];return np.stack({'front':(X,Z,F),'back':(-X,Z,-F),'side':(F,Z,-X),'side2':(F,Z,X)}[v],-1)
def rasterize(V,T,v,S=1200):
    """which triangle does each pixel of drawing v see, and where in it"""
    x,y=project(V,v);k=S/1200.;px=np.stack([x*k,y*k],-1);dep=np.linalg.norm(V-np.array(CAM[v],float),axis=1);z=np.full((S,S),1e9);idx=np.full((S,S),-1,np.int32);bc=np.zeros((S,S,3),np.float32);Q=px[T];DZ=dep[T]
    for t in range(len(T)):
        a,b,c=Q[t];d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(d)<1e-6: continue
        x0,y0=np.ceil(np.minimum(np.minimum(a,b),c)-.5).astype(int);x1,y1=np.floor(np.maximum(np.maximum(a,b),c)-.5).astype(int)
        x0,y0=max(x0,0),max(y0,0);x1,y1=min(x1,S-1),min(y1,S-1)
        if x1<x0 or y1<y0: continue
        X=np.arange(x0,x1+1)[None]+.5;Y=np.arange(y0,y1+1)[:,None]+.5;v_=((X-a[0])*(c[1]-a[1])-(Y-a[1])*(c[0]-a[0]))/d;w=((b[0]-a[0])*(Y-a[1])-(b[1]-a[1])*(X-a[0]))/d;u=1-v_-w;m=(u>=-1e-6)&(v_>=-1e-6)&(w>=-1e-6)
        if not m.any(): continue
        zz=u*DZ[t,0]+v_*DZ[t,1]+w*DZ[t,2];s=(slice(y0,y1+1),slice(x0,x1+1));m&=zz<z[s];z[s][m]=zz[m];idx[s][m]=t;bc[s][m]=np.stack([u,v_,w],-1)[m]
    return idx,bc,z
def load():
    B=np.load(WORK+'/body.npz');names=[str(n) for n in B['names']];return B,names
def soft_normals(V,N,r):
    """broad light for fur: the average direction of the surface around each point"""
    t=cKDTree(V);d,i=t.query(V,k=64,distance_upper_bound=r*2);ok=np.isfinite(d);i=np.where(ok,i,0);w=np.where(ok,np.exp(-(np.where(ok,d,0)/r)**2),0);n=(N[i]*w[...,None]).sum(1);return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
def basis(n,key): return np.stack([np.ones(n.shape[:-1]),n[...,1],np.clip(n@key,0,None)],-1)
def unwrap(B,names):
    big={'eye':1.9,'nose':1.5,'tongue':1.2,'mouth':1.2,'rim':1.35,'lid':.5,'claw':.8,'strapD':.6,'tab':.9,'tie':.9,'head':1.05,'body':.97,'bag':1.0};at=xatlas.Atlas()
    for n in names: s=next((v for k,v in big.items() if n.startswith(k)),1.);at.add_mesh((B[n+'_V']*s).astype(np.float32),B[n+'_T'].astype(np.uint32))
    co=xatlas.ChartOptions();co.max_cost=8.;co.max_iterations=2;po=xatlas.PackOptions();po.resolution=RES;po.padding=5;po.bilinear=True;po.bruteForce=False;at.generate(co,po);print('atlas',at.width,at.height,'pages',at.atlas_count,'pieces',at.chart_count,flush=True);return at
def view(a):
    """everything one drawing knows about the texture pixels"""
    v,V,N,W,T,PI,P,Nn,WP,pi,names=a;pose=sk.POSES[v];q,_=sk.skin(V,W,pose,N);idx,bc,z=rasterize(q,T,v);p,n=sk.skin(P,WP,pose,Nn);x,y=project(p,v);d=np.linalg.norm(p-np.array(CAM[v],float),axis=1);cam=np.array(CAM[v],float)-p;cam/=np.linalg.norm(cam,axis=1,keepdims=True);f=(n*cam).sum(1)
    zz=np.where(z<1e8,z,1e9);from scipy.ndimage import minimum_filter,maximum_filter;zmax=maximum_filter(np.where(z<1e8,z,-1),3);xi,yi=np.clip(np.rint(x-.5).astype(int),0,1199),np.clip(np.rint(y-.5).astype(int),0,1199);seen=d<zmax[yi,xi]+5.
    return v,seen,f,x,y,camn(n,v),idx,bc
if __name__=='__main__':
    t0=time.time();B,names=load();at=unwrap(B,names);Vs=[];Ns=[];Us=[];Ts=[];Ps=[];Wsk=[];o=0
    for i,n in enumerate(names):
        vm,ix,uv=at[i];V,N=B[n+'_V'],B[n+'_N']
        if n in('body','head','tail') or n.startswith(('arm','ear')): N=soft_normals(V,N,{'b':26.,'h':15.,'t':22.,'a':22.,'e':20.}[n[0]])
        if n.startswith('rim'): h=B['head_V'];hN=soft_normals(h,B['head_N'],15.);N=hN[cKDTree(h).query(V)[1]]
        if n.startswith('eye'): N=N*.35+np.array([0,.65,.0]);N/=np.linalg.norm(N,axis=1,keepdims=True)
        Vs.append(V[vm]);Ns.append(N[vm]);Us.append(uv);Ts.append(ix.astype(int)+o);Ps.append(np.full(len(vm),i));Wsk.append(B[n+'_W'][vm]);o+=len(vm)
    V,N,UV,T,PI,W=(np.concatenate(a) for a in(Vs,Ns,Us,Ts,Ps,Wsk));print('mesh',len(V),len(T),round(time.time()-t0,1),flush=True)
    # where is every texture pixel on the body?
    px=UV*RES;idx=np.full((RES,RES),-1,np.int32);bc=np.zeros((RES,RES,3),np.float32)
    for t,(a,b,c) in enumerate(px[T]):
        x0,y0=np.floor(np.minimum(np.minimum(a,b),c)-1).astype(int);x1,y1=np.ceil(np.maximum(np.maximum(a,b),c)+1).astype(int);x0,y0=max(x0,0),max(y0,0);x1,y1=min(x1,RES),min(y1,RES);d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(d)<1e-9 or x1<=x0 or y1<=y0: continue
        X=np.arange(x0,x1)[None]+.5;Y=np.arange(y0,y1)[:,None]+.5;v_=((X-a[0])*(c[1]-a[1])-(Y-a[1])*(c[0]-a[0]))/d;w=((b[0]-a[0])*(Y-a[1])-(b[1]-a[1])*(X-a[0]))/d;u=1-v_-w;m=(u>=-.02)&(v_>=-.02)&(w>=-.02)
        if m.any(): s=(slice(y0,y1),slice(x0,x1));idx[s][m]=t;bc[s][m]=np.stack([u,v_,w],-1)[m]
    on=idx>=0;tt=T[idx[on]];b=bc[on][...,None].astype(float);P=(V[tt]*b).sum(1);Nn=(N[tt]*b).sum(1);Nn/=np.linalg.norm(Nn,axis=1,keepdims=True)+1e-9;WP=(W[tt]*b).sum(1);pi=PI[tt[:,0]];print('texels',on.sum(),round(time.time()-t0,1),flush=True)
    np.savez(WORK+'/texels.npz',P=P.astype(np.float32),Nn=Nn.astype(np.float32),pi=pi.astype(np.int16),on=on)
    with PE(4) as ex: RV={r[0]:r[1:] for r in ex.map(view,[(v,V,N,W,T,PI,P,Nn,WP,pi,names) for v in VS])}
    print('views',round(time.time()-t0,1),flush=True)
    np.savez_compressed(WORK+'/mesh.npz',V=V,N=N,UV=UV,T=T,PI=PI,W=W,names=np.array(names),idx=idx)
    import pickle;pickle.dump(RV,open(WORK+'/views.pkl','wb'),4);print('done',round(time.time()-t0,1))
