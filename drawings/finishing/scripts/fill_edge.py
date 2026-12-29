"""fill_edge.py PICTURE "x,y x,y ..." ["x,y ..."] : fills nicks at the outline of a large picture. Inside each polygon everything see-through becomes solid with the colour next to it; edge of the polygon smooth. Changes the file."""
import sys, numpy as np, cv2
from PIL import Image
f=sys.argv[1]; im=np.array(Image.open(f).convert('RGBA')).astype(np.float32)
for g in sys.argv[2:]:
    P=np.array([[float(z) for z in w.split(',')] for w in g.split()]); x0,y0=np.floor(P.min(0)).astype(int)-40; x1,y1=np.ceil(P.max(0)).astype(int)+40; x0,y0=max(x0,0),max(y0,0); r=im[y0:y1,x0:x1]; h,w=r.shape[:2]
    m=np.zeros((h*8,w*8),np.uint8); cv2.fillPoly(m,[((P-[x0,y0])*8).round().astype(np.int32)],255); m=cv2.GaussianBlur(cv2.resize(m,(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)/255,(0,0),.7)[...,None]
    a=r[...,3:]/255; full=cv2.erode((a[...,0]>.99).astype(np.uint8),np.ones((5,5),np.uint8)).astype(np.float32); col=np.zeros((h,w,3),np.float32); done=np.zeros((h,w),np.float32)
    for q in (2,4,8,16): k=cv2.GaussianBlur(full,(0,0),q); v=cv2.GaussianBlur(r[...,:3]*full[...,None],(0,0),q)/np.maximum(k,1e-4)[...,None]; t=np.clip(k/.05,0,1)*(1-done); col+=v*t[...,None]; done+=t
    col/=np.maximum(done,1e-3)[...,None]; near=cv2.dilate((a[...,0]<.97).astype(np.uint8),np.ones((5,5),np.uint8)).astype(np.float32); near=cv2.GaussianBlur(near,(0,0),1)[...,None]*m
    r[...,:3]=np.where(a<.004,col,r[...,:3]); near=np.maximum(near,(1-a)*(m>.004)); r[...,:3]=r[...,:3]*(1-near)+col*near; r[...,3:]=np.maximum(a,m)*255
Image.fromarray(im.round().clip(0,255).astype(np.uint8)).save(f)
