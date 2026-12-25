"""Step 3. Soft hair along the outlines, cut straight from the drawings. Every strip of hair is seen only from the side it was
drawn from, moves with the fur it grows on, and has the drawing's own see-through edges. Writes work/cards.npz, textures/dog_hair.png"""
import os,time,json,pickle;H=os.path.dirname(os.path.abspath(__file__))
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gf,gaussian_filter1d as g1,distance_transform_edt as edt,map_coordinates
from skimage.measure import find_contours
from shapes import *
from paint import WORK,lin,srgb,basis,camn
from masks import masks,pic,classes
import skeleton as sk
IN,OUT,STEP=-9,37,9.;HI=OUT-IN+1;PAD=2;AW=2048
t0=time.time();M=np.load(WORK+'/mesh.npz');V,N,T,PI,W=(M[k] for k in('V','N','T','PI','W'));names=[str(n) for n in M['names']];RV=pickle.load(open(WORK+'/views.pkl','rb'));Lj=json.load(open(WORK+'/light.json'));KEY,C=np.array(Lj['key']),np.array(Lj['coef']);L=lambda n:np.maximum(basis(n,KEY)@C,.16)
FUR=[i for i,n in enumerate(names) if n in('body','head','tail') or n.startswith(('ear','arm'))]
RT={'front':((1,0,0),(0,0,1)),'back':((-1,0,0),(0,0,1)),'side':((0,1,0),(0,0,1)),'side2':((0,1,0),(0,0,1))}
rows=[];O={k:[] for k in 'VNUTW'};nv=0;cur=[0,0]
def place(n):
    """room for n pixels of hair in the hair picture"""
    if cur[0]+n+2*PAD>AW: cur[0]=0;cur[1]+=HI+2*PAD
    x=cur[0]+PAD;cur[0]+=n+2*PAD;return x,cur[1]+PAD
paste=[];cache={}
for v in('front','back','side','side2'):
    u='side' if v=='side2' else v;idx,bc=RV[v][5],RV[v][6];part=np.where(idx>=0,PI[T[idx,0]],-1);F=np.isin(part,FUR);INN=[i for i,n in enumerate(names) if n.startswith(('eye','rim','lid','nose','tongue'))];Fc=np.isin(part,FUR+INN);a=pic(u);im=lin(a[...,:3]);A=a[...,3];K=masks(u);p3=a[...,:3];dark=((p3.max(-1)<(.62 if v=='back' else .40))|(p3[...,1]>p3[...,0]*.93))&(edt(~K['pack'])<16);bad=gf((K['pack']|K['nose']|K['mouth']|K['eye']|K['claw']|dark).astype(float),.8);al=A*np.clip(1.35-bad*1.7,0,1)
    good=(al>.8)&(edt(A>.5)>2.5);ii=edt(~good,return_indices=True)[1];ext=im[ii[0],ii[1]];k=np.clip(al*1.2-.1,0,1)[...,None];colr=im*k+ext*(1-k)                      # fur colour also under the see-through pixels
    n_seg=0
    for ci,c in enumerate(find_contours(gf(Fc.astype(float),1.6),.5)):
        if len(c)<70: continue
        d=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]);n=int(d[-1]);s=np.arange(n);y=np.interp(s,d,c[:,0]);x=np.interp(s,d,c[:,1]);y,x=g1(y,2.5,mode='wrap'),g1(x,2.5,mode='wrap');ty,tx=g1(np.gradient(y),7,mode='wrap'),g1(np.gradient(x),7,mode='wrap');l=np.hypot(tx,ty)+1e-9;nx,ny=ty/l,-tx/l
        if Fc[np.clip((y+ny*4).astype(int),0,1199),np.clip((x+nx*4).astype(int),0,1199)].mean()>.5: nx,ny=-nx,-ny
        yi,xi=np.clip(np.rint(y-ny*3.5).astype(int),0,1199),np.clip(np.rint(x-nx*3.5).astype(int),0,1199);j=np.arange(IN,OUT+1)[:,None];sy,sx=y+ny*j,x+nx*j;S=lambda q:map_coordinates(q,[sy,sx],order=1,mode='constant');Al=S(al);Cl=np.stack([S(colr[...,q]) for q in range(3)],-1)
        # another piece of fur just outside: that hair is already painted there
        ok=F[yi,xi];SP=part[np.clip(np.rint(sy).astype(int),0,1199),np.clip(np.rint(sx).astype(int),0,1199)];other=(SP>=0)&(SP!=part[yi,xi][None])&(j>0);Al=Al*(1-np.clip(gf(other.astype(float),1.)*2,0,1));fringe=(Al[-IN+3:]>.35).sum(0);use=ok&(g1((fringe>1).astype(float),5)>.08);Al[-3:]*=np.array([.7,.4,.1])[:,None]
        # cut the outline into runs that carry hair
        tr0=T[np.maximum(idx[yi,xi],0)];P3=(V[tr0]*bc[yi,xi][...,None]).sum(1);R3=np.tensordot((W[tr0]*bc[yi,xi][...,None]).sum(1),sk.matrices(sk.POSES[v]),1);P3=(R3[:,:,:3]@P3[:,[0,2,1]][...,None])[...,0]+R3[:,:,3];jump=np.concatenate([[False],(np.linalg.norm(np.diff(P3,axis=0),axis=1)>14)|(PI[tr0[1:,0]]!=PI[tr0[:-1,0]])]);lab=np.cumsum(jump)
        e=np.flatnonzero(np.diff(np.concatenate([[0],use.astype(int),[0]])));runs=[]
        for a0,a1 in zip(e[::2],e[1::2]):
            cut=[a0]+[k_ for k_ in range(a0+1,a1) if jump[k_]]+[a1];runs+=list(zip(cut[:-1],cut[1:]))
        for a0,a1 in runs:
            while a1-a0>34:
                b1=min(a1,a0+AW-8);m=b1-a0;gx,gy=place(m);paste.append((gx,gy,Cl[:,a0:b1],Al[:,a0:b1],None))
                q=np.unique(np.concatenate([np.arange(a0,b1-1,STEP),[b1-1]]).astype(int));t=idx[yi[q],xi[q]];b=bc[yi[q],xi[q]][...,None].astype(float);tri=T[t];p=(V[tri]*b).sum(1);w=(W[tri]*b).sum(1);nn=(N[tri]*b).sum(1);R=np.tensordot(w,sk.matrices(sk.POSES[v]),1);pos=(R[:,:,:3]@p[:,[0,2,1]][...,None])[...,0]+R[:,:,3];pos=pos[:,[0,2,1]]
                r,up=np.array(RT[v][0],float),np.array(RT[v][1],float);cam=np.array(CAM[v],float)-pos;dist=np.linalg.norm(cam,axis=1);cam/=dist[:,None];kpx=np.abs(np.array(CAM[v],float)-pos)@np.abs(np.array(VDIR[v],float))/D;o3=(nx[q,None]*r-ny[q,None]*up)*kpx[:,None]
                Rin=np.linalg.inv(R[:,:,:3]);ring=[];world=[]
                for jj,back in((IN,.0),(OUT*.35,.06),(OUT,.22)):
                    g=pos+o3*(3.5+jj)-np.array(VDIR[v],float)*(back*max(jj,0));world.append(g);g=(Rin@(g[:,[0,2,1]]-R[:,:,3])[...,None])[...,0][:,[0,2,1]];ring.append(g)
                # light: half outwards, half towards the viewer, the same as when the drawn light was taken out
                nv3=o3/np.linalg.norm(o3,axis=1,keepdims=True)*.55+np.array(VDIR[v],float)*.83;nv3/=np.linalg.norm(nv3,axis=1,keepdims=True);lt=L(camn(nv3,v));nd=(np.swapaxes(R[:,:,:3],1,2)@nv3[:,[0,2,1]][...,None])[...,0][:,[0,2,1]]
                full=np.stack([np.interp(np.arange(a0,b1),q,lt[:,h]) for h in range(3)],-1);paste[-1]=(gx,gy,Cl[:,a0:b1]/full[None],Al[:,a0:b1])
                Q=len(q)
                for r_,g in enumerate(ring): O['V'].append(g);O['N'].append(nd);O['W'].append(w);jj=(IN,OUT*.35,OUT)[r_];O['U'].append(np.stack([gx+(q-a0)+.5,np.full(Q,gy+jj-IN+.5)],-1))
                i=np.arange(Q-1);fn=np.cross(world[0][1:]-world[0][:-1],world[1][1:]-world[0][:-1]);flip=(fn@np.array(VDIR[v],float)).sum()<0   # every strip must face the drawing it was cut from
                for r_ in(0,1):
                    a_,b_,c_,d_=nv+r_*Q+i,nv+r_*Q+i+1,nv+(r_+1)*Q+i+1,nv+(r_+1)*Q+i;O['T']+= [np.stack([a_,c_,b_],1),np.stack([a_,d_,c_],1)] if flip else [np.stack([a_,b_,c_],1),np.stack([a_,c_,d_],1)]
                nv+=3*Q;n_seg+=1;a0=b1
    print(v,'strips',n_seg,round(time.time()-t0,1),flush=True)
AH=cur[1]+HI+2*PAD;AH2=int(np.ceil(AH/64)*64);tex=np.zeros((AH2,AW,4));w0=np.zeros((AH2,AW),bool)
for gx,gy,c,a in paste: s=(slice(gy,gy+HI),slice(gx,gx+c.shape[1]));tex[s]=np.concatenate([srgb(np.clip(c,0,1)),a[...,None]],-1);w0[s]=True
ii=edt(~w0,return_indices=True)[1];tex[...,:3]=tex[ii[0],ii[1],:3];Image.fromarray((np.clip(tex,0,1)*255+.5).astype(np.uint8)).save(H+'/textures/dog_hair.png')
Vc,Nc,Uc,Wc,Tc=(np.concatenate(O[k]) for k in 'VNUWT');Uc=Uc/[AW,AH2]
np.savez_compressed(WORK+'/cards.npz',V=Vc,N=Nc,U=Uc,W=Wc,T=Tc);print('hair picture',AW,AH2,'triangles',len(Tc),round(time.time()-t0,1))
