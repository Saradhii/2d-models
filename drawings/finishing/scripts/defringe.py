"""defringe.py PICTURE depth x0,y0,x1,y1 ... : takes pale or bluish leftovers of the old backdrop out from between the hairs of BROWN / warm fur near the outline (up to `depth` pixels inside, e.g. 45 at 3000 px): they become see-through, what is left takes the colour of the fur next to it. Only inside the boxes; never over eyes or horns; green cloth is left alone."""
import os, sys, numpy as np, cv2
f=sys.argv[1]; dep=int(sys.argv[2]); im=cv2.imread(f,-1).astype(np.float32); H,W=im.shape[:2]; k=W/3000
for g in sys.argv[3:]:
    x0,y0,x1,y1=map(int,g.split(',')); E=60; X0,X1,Y0,Y1=max(0,x0-E),min(W,x1+E),max(0,y0-E),min(H,y1+E); r=im[Y0:Y1,X0:X1]; b,gg,rr,a=[r[...,i] for i in range(4)]; l=(b+gg+rr)/3
    d=cv2.distanceTransform((cv2.GaussianBlur(a,(0,0),2)>100).astype(np.uint8),cv2.DIST_L2,5); near=np.clip((dep-d)/(dep*.35),0,1)
    warm=(rr-b)/np.maximum(l,20); pale=np.clip((l-88)/45,0,1)*np.clip((.62-warm)/.30,0,1); pale*=1-np.clip(cv2.GaussianBlur((((gg>rr+6)&(gg>b+6))).astype(np.float32),(0,0),4)*2.5,0,1); m=np.zeros(l.shape,np.float32); m[y0-Y0:y1-Y0,x0-X0:x1-X0]=1; m=cv2.GaussianBlur(m,(0,0),5)
    s=cv2.GaussianBlur(pale,(0,0),.8)*near*m; good=((warm>.62)&(a>240)).astype(np.float32); col=np.zeros(r.shape[:2]+(3,),np.float32); done=np.zeros(l.shape,np.float32)
    for q in (3,7,15,30): w=cv2.GaussianBlur(good,(0,0),q); v=cv2.GaussianBlur(r[...,:3]*good[...,None],(0,0),q)/np.maximum(w,1e-4)[...,None]; t=np.clip(w/.06,0,1)*(1-done); col+=v*t[...,None]; done+=t
    col/=np.maximum(done,1e-3)[...,None]; u=np.clip(s*1.7,0,1)[...,None]; lift=.75+.5*np.clip(l/200,0,1); r[...,:3]=r[...,:3]*(1-u)+col*lift[...,None]*u; r[...,3]=a*(1-np.clip(s*1.25-.15,0,.92)); print('cleaned',int((s>.3).sum()))
cv2.imwrite(f+'.tmp.png',im.round().clip(0,255).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,9])
os.replace(f+'.tmp.png',f)
