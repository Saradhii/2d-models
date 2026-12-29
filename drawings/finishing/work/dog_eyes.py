import numpy as np, cv2
L='/home/ubuntu/projects/2d-models-lab/'; a=cv2.imread(L+'work/dog-three_quarter_before.png',cv2.IMREAD_UNCHANGED); S=8; x0,y0,w=690,225,150
c=cv2.resize(a[y0:y0+w,x0:x0+w,:3],None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC).astype(np.float32)
def ell(cx,cy,rx,ry,t=0,soft=.4):
    m=np.zeros(c.shape[:2],np.float32); cv2.ellipse(m,(int((cx-x0+.5)*S),int((cy-y0+.5)*S)),(int(rx*S),int(ry*S)),t,0,360,1,-1); return cv2.GaussianBlur(m,(0,0),soft*S)[...,None]
def put(m,col):
    global c; c=c*(1-m)+np.array(col[::-1],np.float32)*m
# near eye: one clean round light instead of the smudged one
put(ell(744.3,268.5,6.6,10.6,-4,.6),(14,9,9)); put(ell(741.6,264.6,2.5,3.1,0,.35),(240,238,238))
# far eye: whole iris and pupil, small light inside
ball=ell(812.5,262.5,7.4,17.5,-8,.4)
put(ell(815.2,264.6,4.9,11.6,-5,.45)*ball,(84,46,30)); put(ell(815.3,263.6,3.7,8.2,-5,.45)*ball,(14,9,9)); put(ell(813.6,260.0,1.3,2.0,0,.3),(240,238,238))
d=cv2.resize(c,(w,w),interpolation=cv2.INTER_AREA); m=np.zeros((w,w),np.float32); m[20:75,38:70]=1; m[18:62,112:134]=1; m=cv2.GaussianBlur(m,(0,0),.8)[...,None]; a[y0:y0+w,x0:x0+w,:3]=(a[y0:y0+w,x0:x0+w,:3]*(1-m)+d*m).round().clip(0,255); cv2.imwrite(L+'work/dog_try.png',a)
