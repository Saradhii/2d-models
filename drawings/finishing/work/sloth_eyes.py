import numpy as np, cv2
L='/home/ubuntu/projects/2d-models-lab/'; p=L+'new/sloth/three_quarter.png'; a=cv2.imread(p,cv2.IMREAD_UNCHANGED); S=8
x0,y0,w=570,270,240; c=cv2.resize(a[y0:y0+w,x0:x0+w,:3],None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC).astype(np.float32)
def ell(cx,cy,rx,ry,t=0,soft=.35):
    m=np.zeros(c.shape[:2],np.float32); cv2.ellipse(m,(int((cx-x0+.5)*S),int((cy-y0+.5)*S)),(int(rx*S),int(ry*S)),t,0,360,1,-1); return cv2.GaussianBlur(m,(0,0),soft*S)[...,None]
def put(m,col):
    global c; c=c*(1-m)+np.array(col[::-1],np.float32)*m
# near eye: old light away (iris behind, pupil in front), new one upper left
old=ell(633,312,9.6,9.0,40); put(old*ell(627,324,19.5,25,0),(62,34,17)); put(old*ell(627.3,323.5,14.6,18.2,0,.6),(7,6,7)); put(old*ell(641,304,7,4.5,45,1.2),(16,10,9))
put(ell(631,314,11.5,10.5,30,.8)*ell(627.3,323.5,14.8,18.4,0,.6),(7,6,7))
put(ell(620.5,315.5,4.6,5.8,20,.45),(236,232,233))
# far eye: no blue in the iris, light a little inside the eye
Lab=cv2.cvtColor(c/255,cv2.COLOR_BGR2Lab); m=ell(777,307,9.5,14,-12,1.2)[...,0]*np.clip((6-Lab[...,2])/8,0,1); Lab[...,1]+=(9-Lab[...,1])*m; Lab[...,2]+=(14-Lab[...,2])*m; c=np.clip(cv2.cvtColor(Lab,cv2.COLOR_Lab2BGR),0,1)*255
put(ell(764,308.5,4.4,6.2,0,.4)*ell(774,308,13.6,18,0,.4),(18,13,13)); put(ell(767.2,306.5,2.7,4.2,0,.4),(236,232,233))
d=cv2.resize(c,(w,w),interpolation=cv2.INTER_AREA); ch=np.zeros((w,w),np.float32); ch[25:90,28:86]=1; ch[15:62,188:219]=1; ch=cv2.GaussianBlur(ch,(0,0),1)[...,None]; a[y0:y0+w,x0:x0+w,:3]=(a[y0:y0+w,x0:x0+w,:3]*(1-ch)+d*ch).round().clip(0,255); cv2.imwrite(L+'work/sloth_try.png',a)
