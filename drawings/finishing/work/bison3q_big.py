"""bison three-quarter: brown smudge beside the thumb becomes green knitting (small picture), clean light in the near eye (both sizes)"""
import cv2, numpy as np, os
L='/home/ubuntu/projects/2d-models-lab/'; p=L+'new/bison/three_quarter.png'; s0=L+'work/bison3q_before_patch.png'
if not os.path.exists(s0): os.system(f'cp {p} {s0}')
a=cv2.imread(s0,cv2.IMREAD_UNCHANGED); f=a[...,:3].astype(np.float32)/255; lab=cv2.cvtColor(f,cv2.COLOR_BGR2Lab); x0,y0,x1,y1=488,856,556,944
box=np.zeros(a.shape[:2],np.float32); box[y0:y1,x0:x1]=1; box=cv2.GaussianBlur(box,(0,0),2.5); G=lambda z,q:cv2.GaussianBlur(z,(0,0),q)
notgreen=np.clip((G(lab[...,1],1.5)+22)/10,0,1); skin=np.clip((G(lab[...,1],1.2)-8)/5,0,1)*np.clip((G(lab[...,0],1.2)-38)/8,0,1); skin=cv2.dilate(skin,np.ones((5,5))); m=box*notgreen*(1-G(skin,.8))
ref=lab[868:936,562:600]; L_=np.arange(0,101); 
for k in (1,2):
    c=np.polyfit(ref[...,0].ravel(),ref[...,k].ravel(),1); want=np.polyval(c,np.clip(lab[...,0],8,60)); lab[...,k]=lab[...,k]*(1-m)+want*m
rm=ref[...,0].mean(); rs=ref[...,0].std(); w=m>.5; lm=G(lab[...,0]*w,6)/(G(w.astype(np.float32),6)+1e-3); d=lab[...,0]-lm; lab[...,0]=lab[...,0]*(1-m)+np.clip(rm-3+d*min(2.2,rs/max(1,d[w].std())),4,70)*m; print('patch L',lm[w].mean(),'->',rm-3,'contrast x',rs/max(1,d[w].std()))
a[...,:3]=(cv2.cvtColor(lab,cv2.COLOR_Lab2BGR)*255).round().clip(0,255)
def eye(im,k):
    x,y,w=1740,840,140; X,Y,W=[int(round(v*k)) for v in (x,y,w)]; S=3 if k==1 else 8; c=cv2.resize(im[Y:Y+W,X:X+W,:3],None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC).astype(np.float32)
    def ell(cx,cy,rx,ry,t,soft):
        m=np.zeros(c.shape[:2],np.float32); cv2.ellipse(m,(int((cx*k-X)*S),int((cy*k-Y)*S)),(max(1,int(rx*k*S)),max(1,int(ry*k*S))),t,0,360,1,-1); return cv2.GaussianBlur(m,(0,0),soft*k*S)[...,None]
    def put(m,col):
        nonlocal c; c=c*(1-m)+np.array(col[::-1],np.float32)*m
    old=ell(1803,889,19,15,-25,2.5)*ell(1806,915,21,35.5,0,1.5); put(old,(66,30,18)); put(ell(1808,914,13,21,0,1.5),(9,7,8)); put(ell(1815,901,5.6,7,0,1.0),(240,238,238))
    im[Y:Y+W,X:X+W,:3]=cv2.resize(c,(W,W),interpolation=cv2.INTER_AREA).round().clip(0,255)
eye(a,.4); cv2.imwrite(p,a)
q=L+'work/big/five/bison-three_quarter_raw.png'; b=cv2.imread(q,cv2.IMREAD_UNCHANGED); eye(b,1); cv2.imwrite(L+'cloud_in/big/bison-three_quarter.tmp.png',b); os.replace(L+'cloud_in/big/bison-three_quarter.tmp.png',L+'cloud_in/big/bison-three_quarter.png')
