"""clear_gaps.py PICTURE [min=105] x0,y0,x1,y1 ... : white or pale grey leftovers of the old backdrop in small gaps (between hand and body, between legs) become see-through. Only inside tight boxes without white fur, teeth or white cloth. Works at any size."""
import os, sys, numpy as np, cv2
f=sys.argv[1]; im=cv2.imread(f,-1).astype(np.float32); k=im.shape[1]/3000
A=sys.argv[2:]; lo=105
if A[0].startswith('min='): lo=int(A.pop(0)[4:])
for g in A:
    x0,y0,x1,y1=map(int,g.split(',')); r=im[y0:y1,x0:x1]; c=r[...,:3]; l=c.mean(-1); sat=c.max(-1)-c.min(-1); s=np.clip((l-lo)/40,0,1)*np.clip((62-sat)/26,0,1); s=cv2.dilate(s,np.ones((3,3),np.uint8),iterations=max(1,round(2*k))); s=cv2.GaussianBlur(s,(0,0),.9); hb,wb=s.shape; e=np.minimum(np.minimum(np.arange(wb),np.arange(wb)[::-1])[None,:],np.minimum(np.arange(hb),np.arange(hb)[::-1])[:,None]); s*=np.clip(e/10,0,1); r[...,3]*=1-np.clip(s*1.2,0,1)
    good=((s<.05)&(r[...,3]>200)).astype(np.float32); w=cv2.GaussianBlur(good,(0,0),4); col=cv2.GaussianBlur(c*good[...,None],(0,0),4)/np.maximum(w,1e-3)[...,None]; u=(np.clip(s*2,0,1)*(w>.01))[...,None]; r[...,:3]=c*(1-u)+col*u; print('cleared',int((s>.5).sum()))
cv2.imwrite(f+'.tmp.png',im.round().clip(0,255).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,9]); os.replace(f+'.tmp.png',f)
