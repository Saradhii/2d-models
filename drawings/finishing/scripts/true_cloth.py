"""true_cloth.py SMALL.png RAW_LARGE.png LARGE.png OUT.png [MASK.jpg] : puts the original fabric back into an enlarged picture.
The enlarger (Real-ESRGAN) redraws fine patterns: tweed, knitting, denim, herringbone turn into cracks, grids or plain areas. Found by itself: where the fine detail of RAW_LARGE, brought back to the small size, no longer agrees with SMALL (local correlation or strength), the small picture's own detail is used, smoothly enlarged and sharpened. Where it agrees (fur, eyes, edges) the sharp version stays. Places where LARGE differs from RAW_LARGE were repaired by hand and are never touched."""
import os, sys, numpy as np, cv2
def load(p): return cv2.imread(p,cv2.IMREAD_UNCHANGED).astype(np.float32)
small,raw,big=[load(p) for p in sys.argv[1:4]]; n=small.shape[0]; N=big.shape[0]; k=N/n; G=lambda a,s:cv2.GaussianBlur(a,(0,0),s); ss=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
def pre(a): b=a.copy(); b[...,:3]*=b[...,3:]/255; return b
al=small[...,3]/255; d=cv2.resize(pre(raw),(n,n),interpolation=cv2.INTER_AREA); s=pre(small); lum=lambda a:a[...,0]*.114+a[...,1]*.587+a[...,2]*.299
ins=(cv2.erode((al>.99).astype(np.uint8),np.ones((3,3),np.uint8))).astype(np.float32)
def band(a):                                                    # fine detail only, the outline of the figure does not count
    l=lum(a); w=G(ins,3.)+1e-3; return (l-G(l*ins,3.)/w)*ins
o,e=G(band(s),.5),G(band(d),.5); W=G(ins,5.)+1e-3; vo,ve,c=G(o*o,5.)/W,G(e*e,5.)/W,G(o*e,5.)/W; r=c/np.sqrt(vo*ve+1e-3); q=np.sqrt((ve+.05)/(vo+.05))
w=np.maximum(ss((.90-r)/.16),np.maximum(ss((q-1.35)/.35),ss((.72-q)/.2)))*ss((np.sqrt(vo)-.9)/1.1); w=ss((G(w*ins,3.)/ (G(ins,3.)+1e-3)-.18)/.45)*ins
m=cv2.morphologyEx((w>.5).astype(np.uint8),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9))); L,lab,st,_=cv2.connectedComponentsWithStats(m); keep=np.isin(lab,[i for i in range(1,L) if st[i,4]>=500]).astype(np.float32); w=w*np.clip(G(cv2.dilate(keep,np.ones((9,9))),2.)*1.6,0,1)
w=cv2.resize(w,(N,N),interpolation=cv2.INTER_LINEAR)
rep=(np.abs(pre(big)-pre(raw)).max(-1)>10).astype(np.uint8); rep=cv2.morphologyEx(rep,cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); rep=cv2.dilate(rep,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15))).astype(np.float32); w*=1-np.clip(G(rep,3.),0,1)
up=cv2.resize(pre(small),(N,N),interpolation=cv2.INTER_CUBIC); ua=up[...,3:]/255; oc=up[...,:3]/np.maximum(ua,1e-3); x=oc+1.1*(oc-G(oc,2.6*k/2.5))+.5*(oc-G(oc,6*k/2.5)); g=G(np.random.default_rng(5).normal(0,1,(N,N)).astype(np.float32),.9); x=x*(1+g[...,None]/g.std()*.022)
# keep the large picture's clean dark seams and edges: 12 % of it stays in
x=np.clip(x,0,255)*.88+big[...,:3]*.12; w*=(ua[...,0]>.985); out=big.copy(); out[...,:3]=big[...,:3]*(1-w[...,None])+x*w[...,None]
t=sys.argv[4]+'.tmp.png'
if not os.environ.get('MASKONLY'): cv2.imwrite(t,out.round().clip(0,255).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,6]); os.replace(t,sys.argv[4])
print(os.path.basename(sys.argv[4]),f'{(w>.5).sum()/(big[...,3]>200).sum()*100:.0f}% of the figure gets its own fabric back')
if len(sys.argv)>5:
    v=cv2.resize(big[...,:3]*(big[...,3:]/255)+90*(1-big[...,3:]/255),(900,900),interpolation=cv2.INTER_AREA); h=cv2.resize(w,(900,900)); v[...,2]=v[...,2]*(1-h*.55)+255*h*.55; v[...,1]*=1-h*.35; cv2.imwrite(sys.argv[5],v.clip(0,255).astype(np.uint8))
