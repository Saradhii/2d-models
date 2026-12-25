"""The dog's movements. All bones point the same way as the world when he stands still:
x = to his left, y = up, z = forward. So turning a bone round x always means nodding or swinging forward/back."""
import numpy as np
from skeleton import JOINTS,POSES
GZ=22.
def q_axis(a,deg): a=np.array(a,float);h=np.radians(np.asarray(deg,float))/2;return np.concatenate([np.sin(h)[...,None]*a,np.cos(h)[...,None]],-1)
def qm(a,b):
    x1,y1,z1,w1=np.moveaxis(a,-1,0);x2,y2,z2,w2=np.moveaxis(b,-1,0);return np.stack([w1*x2+x1*w2+y1*z2-z1*y2,w1*y2-x1*z2+y1*w2+z1*x2,w1*z2+x1*y2-y1*x2+z1*w2,w1*w2-x1*x2-y1*y2-z1*z2],-1)
def rot(x=0,y=0,z=0,n=1): x,y,z=(np.broadcast_to(np.asarray(v,float),(n,)) for v in(x,y,z));return qm(q_axis([0,1,0],y),qm(q_axis([1,0,0],x),q_axis([0,0,1],z)))
def mat(q):
    x,y,z,w=np.moveaxis(q,-1,0);return np.stack([np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],-1),np.stack([2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],-1),np.stack([2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1)],-2)
class Clip:
    def __init__(s,dur,fps=30):
        s.n=int(round(dur*fps))+1;s.t=np.linspace(0,dur,s.n);s.u=s.t/dur if dur else s.t;s.R={};s.P={};s.S={};s.rest={j[0]:np.array([j[2][0],j[2][2]-GZ,j[2][1]],float)*.001 for j in JOINTS};s.par={j[0]:j[1] for j in JOINTS}
    def r(s,b,x=0,y=0,z=0): s.R[b]=rot(x,y,z,s.n)
    def both(s,b,fn):
        """fn(side) gives (x,y,z) for his left (+1) and right (-1); y and z are mirrored for you"""
        for n,k in(('Left',1),('Right',-1)): x,y,z=fn(k);s.r(n+b,x,np.asarray(y)*k,np.asarray(z)*k)
    def world(s,pts):
        W={}
        def g(b):
            if b in W: return W[b]
            R=mat(s.R.get(b,np.broadcast_to([0,0,0,1.],(s.n,4))));l=s.rest[b]-(s.rest[s.par[b]] if s.par[b] else 0);p=l+s.P.get(b,0*np.ones((s.n,3)))
            if s.par[b]: A,o=g(s.par[b]);W[b]=(A@R,(A@p[...,None])[...,0]+o)
            else: W[b]=(R,p)
            return W[b]
        return {b:[(g(b)[0]@(np.array(q)-s.rest[b]))+g(b)[1] for q in v] for b,v in pts.items()}
    def ground(s,air=0):
        """move the hips up or down so the lowest foot always touches the floor"""
        pts={}
        for n,k in(('Left',1),('Right',-1)): pts[n+'Foot']=[(k*.11,0,-.112),(k*.05,0,.0),(k*.18,0,.0)];pts[n+'Toes']=[(k*.09,0,.088),(k*.17,0,.075)]
        w=s.world(pts);y=np.min([q[:,1] for v in w.values() for q in v],0);p=s.P.get('Hips',np.zeros((s.n,3))).copy();p[:,1]+=-y+air;s.P['Hips']=p;return s.world(pts)
    def tail(s,wag,lift=0,lag=.55,a=None):
        """wag = side to side in degrees at the tip, lift = up (+) or down (-)"""
        k=np.arange(s.n)
        for i,(b,g) in enumerate((('Tail1',.42),('Tail2',.30),('Tail3',.22),('Tail4',.18))): w=wag(a-lag*i)*g if callable(wag) else wag;s.r(b,np.asarray(lift)*(.5,.25,.15,.1)[i],w,w*.35)
    def tracks(s):
        o={}
        for b,q in s.R.items(): o[(b,'rotation')]=(s.t,q)
        for b,p in s.P.items(): o[(b,'translation')]=(s.t,p+s.rest[b]-(s.rest[s.par[b]] if s.par[b] else 0))
        for b,v in s.S.items(): o[(b,'scale')]=(s.t,v)
        return o
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def bump(u,a,b,c,d): return ss(a,b,u)*(1-ss(c,d,u))
LID=88.
def clips():
    C={};info={};S,co,pi2=np.sin,np.cos,2*np.pi
    def pant(c,f,k): c.r('Jaw',k*(1+S(pi2*f*c.u))*.5)
    # ---- standing: breathing, tail swinging gently, ears hanging loose
    c=Clip(4.);a=pi2*c.u;c.r('Spine',1.*S(a),0,1.*S(a));c.r('Chest',-1.4*S(a),1.2*S(a),-.5*S(a));c.r('Neck',.6*S(a-.5));c.r('Head',1.4*S(a-.8),2.2*S(a),2.2*S(a-.6));c.both('Shoulder',lambda k:(0,0,1.4*S(a)));c.both('UpperArm',lambda k:(1.8*S(a-.7+.4*k),0,1.2+1.6*S(a-.4)));c.both('LowerArm',lambda k:(-2-2*S(a-1.+.4*k),0,0));c.both('Hand',lambda k:(-3*S(a-1.3),0,0))
    b=1+.022*S(a);c.S['Belly']=np.stack([b,1+.010*S(a),b],-1);b=1+.008*S(a);c.S['Chest']=np.stack([b,1+0*b,b],-1);c.r('Hips',0,0,.5*S(a));c.both('UpperLeg',lambda k:(0,0,-.5*k*S(a)));c.tail(lambda q:18*S(4*q),2*S(a),.35,a);c.both('Ear',lambda k:(1.5*S(a-1.6),0,2.2*S(a-1.4)));c.both('EarTip',lambda k:(2*S(a-2.1),0,2.8*S(a-2.)));c.r('Pack',.8*S(a-.4),0,-.5*S(a));pant(c,8,2.6);c.ground();C['Idle']=c.tracks()
    # ---- walking and running on the spot: move him forward at the speed given in the file
    def gait(dur,A,knee,lean,arm,elbow,roll,yaw,sway,air,wag,ear,pack,open_):
        c=Clip(dur);a=pi2*c.u
        for n,k in(('Left',0.),('Right',np.pi)):
            f=a+k;th=-A*co(f);kn=knee*np.clip(-S(f),0,1)**1.2+3;c.r(n+'UpperLeg',th-.35*kn+(0 if A<30 else -4),0,0);c.r(n+'LowerLeg',kn)   # th>0: leg back. It goes back while on the floor
            hold=np.clip(S(f)*2.2+.25,0,1);c.r(n+'Foot',-(th+.65*kn)*hold+(1-hold)*(6-.15*A*co(f)));c.r(n+'Toes',-14*np.clip(-co(f),0,1)**2*np.clip(1-S(f),0,1))
        c.r('Hips',lean*.4,-yaw*co(a),-roll*S(a));c.r('Spine',lean*.35,yaw*.8*co(a),roll*.7*S(a));c.r('Chest',lean*.25+1.5*S(2*a),yaw*.9*co(a),roll*.5*S(a));c.r('Neck',-lean*.4);c.r('Head',-lean*.5+2.2*S(2*a-.8),-yaw*.6*co(a),-roll*.55*S(a-.5))
        for n,k,s in(('Left',0.,1),('Right',np.pi,-1)): f=a+k;c.r(n+'UpperArm',arm*co(f)-lean*.3,0,s*(6+2*S(2*a)));c.r(n+'LowerArm',-elbow-.5*arm*np.clip(-co(f),0,1));c.r(n+'Hand',6*co(f-.6));c.r(n+'Shoulder',0,3*co(f),0)
        c.tail(lambda q:wag*S(q-.4),4+3*S(2*a-.6),.5,a);c.both('Ear',lambda k:(ear*.5*S(2*a-1.2),0,ear*(.7+S(2*a-1.5))));c.both('EarTip',lambda k:(ear*.6*S(2*a-2.),0,ear*1.1*S(2*a-2.2)));c.r('Pack',pack*S(2*a-1.),0,-roll*.35*S(a-.5));c.P['Pack']=np.stack([0*a,.0022*pack*S(2*a-1.3),0*a],-1);c.r('Jaw',open_*(1+S(2*a))*.5)
        c.P['Hips']=np.stack([sway*.001*S(a),0*a,0*a],-1);w=c.ground(air*.001*np.abs(S(a+.35))**1.3 if air else 0);b=1+.026*S(2*a-1.2);c.S['Belly']=np.stack([2-b,b,2-b],-1)
        z=w['LeftFoot'][1][:,2];st=(S(a)>.35);v=-np.gradient(z,c.t)[st].mean();return c.tracks(),float(v)
    C['Walk'],v=gait(.95,24,34,3,17,10,4.5,6,12,0,26,3.5,1.6,2.5);info['walkSpeed']=round(v,3)
    C['Run'],v=gait(.56,35,60,11,34,42,4.5,9,8,36,20,9,4.2,5);info['runSpeed']=round(v*1.25,3)
    # ---- jump: crouch, fly, land softly
    c=Clip(1.2);u=c.u;cr=bump(u,0,.17,.22,.32)+.9*bump(u,.66,.74,.80,1.);fl=bump(u,.24,.34,.60,.70);h=np.where((u>.27)&(u<.70),np.sin(np.pi*np.clip((u-.27)/.43,0,1)),0)
    c.both('UpperLeg',lambda k:(-34*cr-18*fl,0,5*fl));c.both('LowerLeg',lambda k:(62*cr+34*fl,0,0));c.both('Foot',lambda k:(-28*cr+14*fl,0,0));c.r('Hips',10*cr-2*fl);c.r('Spine',9*cr-5*fl);c.r('Chest',6*cr-5*fl);c.r('Head',-14*cr-6*fl);c.both('UpperArm',lambda k:(22*cr-28*fl,0,8*cr+34*fl));c.both('LowerArm',lambda k:(-14*cr-22*fl,0,0))
    fall=bump(u,.42,.55,.66,.76);rise=bump(u,.26,.33,.38,.48);c.both('Ear',lambda k:(4*cr,0,-6*rise+34*fall));c.both('EarTip',lambda k:(0,0,-8*rise+26*fall));c.tail(0*u,-14*rise+20*fall-8*cr);c.P['Pack']=np.stack([0*u,-.006*rise+.012*fall-.006*cr,0*u],-1);c.r('Jaw',6*fl);c.ground(.25*h);b=1+.08*cr-.04*fl;c.S['Belly']=np.stack([b,2-b,b],-1);C['Jump']=c.tracks()
    # ---- wave with his right hand, head to one side
    c=Clip(2.6);u=c.u;up=bump(u,.02,.24,.80,.99);w=S(pi2*4*(u-.24)/.56)*bump(u,.20,.30,.72,.82);c.r('RightShoulder',0,0,-12*up);c.r('RightUpperArm',-14*up,0,-(54+4*w)*up);c.r('RightLowerArm',-14*up,0,-(76*up+17*w));c.r('RightHand',0,0,-12*w);c.r('LeftUpperArm',3*up,0,3*up);c.r('LeftLowerArm',-6*up);c.r('Hips',0,0,1.5*up);c.r('Spine',0,0,3.5*up);c.r('Chest',0,4*up,2.5*up);c.r('Head',-3*up,-4*up,8*up+1.5*w);c.r('Neck',0,0,3*up);c.both('UpperLeg',lambda k:(0,0,-1.5*k*up));c.both('Ear',lambda k:(0,0,3*w));c.tail(lambda q:26*S(6*q)*up,4*up,.3,pi2*u);c.r('Jaw',5*up);c.ground();C['Wave']=c.tracks()
    # ---- very happy: whole back half wags, little hops, ears flying
    c=Clip(2.4);u=c.u;a=pi2*u;on=bump(u,.0,.14,.86,1.);w=S(6*a)*on;hop=np.clip(S(3*a),0,1)**1.5*on;sq=np.clip(-S(3*a),0,1)*on;c.tail(lambda q:44*S(6*q)*on,10*on,.22,a);c.r('Hips',0,7*w,2.5*w);c.r('Spine',0,-4*w,-1.5*w);c.r('Chest',-3*on,-4*w,-1.5*w);c.r('Head',-9*on+3*S(3*a)*on,2*w,5*S(3*a)*on);c.both('UpperArm',lambda k:(-20*on-8*hop,0,(12+10*hop)*on));c.both('LowerArm',lambda k:(-46*on,0,0));c.both('UpperLeg',lambda k:(-14*sq,-3*k*w,0));c.both('LowerLeg',lambda k:(28*sq,0,0));c.both('Foot',lambda k:(-14*sq,0,0));c.both('Ear',lambda k:(0,0,12*S(3*a-1.5)*on+5*on));c.both('EarTip',lambda k:(0,0,14*S(3*a-2.2)*on));c.r('Pack',3*S(3*a-.8)*on);c.r('Jaw',7*on);c.ground(.035*hop);C['Happy']=c.tracks()
    # ---- nods off standing up, wakes, looks round
    c=Clip(6.);u=c.u;dz=ss(.02,.45,u)*(1-ss(.62,.69,u));nod=dz+.10*S(pi2*3*u)*dz;lk=bump(u,.70,.76,.80,.86)-bump(u,.82,.88,.92,.99);c.r('Head',15*nod-5*bump(u,.62,.68,.72,.8),16*lk,5*dz);c.r('Neck',6*nod);c.r('Chest',5*dz);c.r('Spine',3*dz,0,2.5*S(pi2*2*u)*dz);c.both('UpperArm',lambda k:(-4*dz,0,-1*dz));c.both('LowerArm',lambda k:(-4*dz,0,0));c.r('Jaw',-6*dz);c.tail(0*u,-30*dz+8*bump(u,.64,.70,.9,1.));c.both('Ear',lambda k:(0,0,-3*dz+9*bump(u,.62,.65,.67,.74)));sh=np.clip(ss(.05,.40,u)*(1-ss(.62,.655,u)),0,1);sh=np.maximum(sh,bump(u,.71,.722,.728,.745));c.r('LeftEyelid',LID*sh);c.r('RightEyelid',LID*sh);b=1+.024*S(pi2*2*u);c.S['Belly']=np.stack([b,b,b],-1);C['Sleepy']=c.tracks()
    # ---- blink: only moves the eyelids, so play it on top of any other movement
    c=Clip(.30,60);s=bump(c.u,0,.36,.46,1.);c.r('LeftEyelid',LID*s);c.r('RightEyelid',LID*s);C['Blink']=c.tracks()
    # ---- the poses of the three drawings, for comparing
    for v in('front','side','back'):
        c=Clip(.1,10)
        for b,p in POSES[v].items():
            c.r(b,*p[:3])
            if len(p)>3: c.P[b]=np.repeat(np.array([p[3:6]],float)*.001,c.n,0)
        C['Drawing'+v.capitalize()]=c.tracks()
    return C,info
