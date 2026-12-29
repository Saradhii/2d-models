"""seal_edge.py PICTURE x0,y0,x1,y1[,size] ... : closes slits, double rims and small nicks along the outline inside the boxes (up to `size` = 15 pixels wide), with the colour of the surface next to them and one smooth edge. The outline is found by itself. Works at any size, changes the file."""
import os, sys, numpy as np, cv2
f=sys.argv[1]; im=cv2.imread(f,-1).astype(np.float32); K=lambda r:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); H,W=im.shape[:2]
for g in sys.argv[2:]:
    b=[int(z) for z in g.split(',')]; x0,y0,x1,y1=b[:4]; s=b[4] if len(b)>4 else 15; E=50; X0,X1,Y0,Y1=max(0,x0-E),min(W,x1+E),max(0,y0-E),min(H,y1+E); r=im[Y0:Y1,X0:X1]; a=r[...,3]/255
    c=cv2.morphologyEx((a>.3).astype(np.uint8),cv2.MORPH_CLOSE,K(s//2+1)); n,lab,st,_=cv2.connectedComponentsWithStats(1-c)
    for i in range(1,n):
        if st[i,4]<s*s*4: c[lab==i]=1                                                     # enclosed holes
    n,lab,st,_=cv2.connectedComponentsWithStats(c); big=max(2500,.02*st[1:,4].max()) if n>1 else 0; c=np.isin(lab,[i for i in range(1,n) if st[i,4]>=big]).astype(np.float32); soft=np.clip((cv2.GaussianBlur(c,(0,0),2.2)-.32)/.40,0,1)
    m=np.zeros(a.shape,np.float32); m[y0-Y0:y1-Y0,x0-X0:x1-X0]=1; m=cv2.GaussianBlur(cv2.erode(m,K(6)),(0,0),3)
    full=cv2.erode((a>.99).astype(np.uint8),K(5)).astype(np.float32); col=np.zeros(r.shape[:2]+(3,),np.float32); done=np.zeros(a.shape,np.float32)
    for q in (2,4,8,16): k=cv2.GaussianBlur(full,(0,0),q); v=cv2.GaussianBlur(r[...,:3]*full[...,None],(0,0),q)/np.maximum(k,1e-4)[...,None]; t=np.clip(k/.05,0,1)*(1-done); col+=v*t[...,None]; done+=t
    col/=np.maximum(done,1e-3)[...,None]; rim=cv2.GaussianBlur((1-full)*(soft>0),(0,0),1.2)*m; new=a*(1-m)+soft*m; print('changed',int((np.abs(new-a)>.2).sum()),'pixels')
    w=np.maximum(rim,((a<.02)&(new>0)).astype(np.float32))[...,None]; r[...,:3]=r[...,:3]*(1-w)+col*w; r[...,3]=new*255
cv2.imwrite(f+'.tmp.png',im.round().clip(0,255).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,9])
os.replace(f+'.tmp.png',f)
