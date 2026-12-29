"""big_paint.py NAME-VIEW "x,y x,y ..." fromX,fromY[,r] ... : inside each polygon (pixels of the large picture) the colour becomes the average colour around fromX,fromY, soft edge, transparency stays; for grey or double lines on plain parts"""
import sys, numpy as np, cv2
p=f"/home/ubuntu/projects/2d-models-lab/cloud_in/big/{sys.argv[1]}.png"; im=cv2.imread(p,-1).astype(np.float32); A=sys.argv[2:]
for g,c in zip(A[::2],A[1::2]):
    P=np.array([[float(z) for z in w.split(",")] for w in g.split()]); m=np.zeros(im.shape[:2],np.uint8); cv2.fillPoly(m,[P.round().astype(np.int32)],255); m=cv2.GaussianBlur(m,(0,0),1.2).astype(np.float32)[...,None]/255
    q=[int(z) for z in c.split(",")]; r=q[2] if len(q)>2 else 4; s=im[q[1]-r:q[1]+r+1,q[0]-r:q[0]+r+1]; col=s[...,:3].reshape(-1,3).mean(0); im[...,:3]=im[...,:3]*(1-m)+col*m; print("painted",int((m>.5).sum()),col.round())
cv2.imwrite(p+".tmp.png",im.round().clip(0,255).astype(np.uint8)); __import__("os").replace(p+".tmp.png",p)
