"""solid_rim.py IN OUT x0,y0,x1,y1 ... [LOW=.25] [HIGH=.6] : inside the boxes a glassy half see-through rim becomes solid; its colour is carried out from the solid part. Works at any size. Not for fine hair tips."""
import sys, numpy as np, cv2
from PIL import Image
from scipy import ndimage as nd
B=[list(map(int,t.split(','))) for t in sys.argv[3:] if ',' in t]; v=[float(t) for t in sys.argv[3:] if ',' not in t]; lo,hi=v+[.25,.6][len(v):]
im=np.asarray(Image.open(sys.argv[1]).convert('RGBA')).astype(np.float32).copy(); k=im.shape[1]/1200
for x0,y0,x1,y1 in B:
    r=im[y0:y1,x0:x1]; a=r[...,3]/255; H,W=a.shape; Y,X=np.mgrid[0:H,0:W]; f=np.clip(np.minimum(np.minimum(X,W-1-X),np.minimum(Y,H-1-Y))/(4*k),0,1); s=np.clip((a-lo)/(hi-lo),0,1)
    core=nd.binary_erosion(a>.985,iterations=max(1,round(1.2*k)),border_value=1); i=nd.distance_transform_edt(~core,return_distances=False,return_indices=True); c=np.dstack([cv2.GaussianBlur(r[i[0],i[1],q],(0,0),.6*k) for q in range(3)])
    w=(f*np.clip((1-a)*6,0,1))[...,None]; r[...,:3]=r[...,:3]*(1-w)+c*w; r[...,3]=(a*(1-f)+s*f)*255
Image.fromarray(im.round().clip(0,255).astype(np.uint8)).save(sys.argv[2],optimize=True)
