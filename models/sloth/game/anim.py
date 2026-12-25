"""The skeleton and the movements. All bones point the same way as the world when he stands still:
x = to his left, y = up, z = forward. So turning a bone round x always means nodding or swinging forward/back."""
import numpy as np
def JOINTS(eyes):
    J=[('Root',None,(0,0,31)),('Hips','Root',(0,-5,235)),('Spine','Hips',(0,0,330)),('Belly','Spine',(0,60,330)),('Chest','Spine',(0,5,440)),('Neck','Chest',(0,10,560)),('Head','Neck',(0,10,610))]
    for n,s,e in(('Left',1,eyes[1]),('Right',-1,eyes[0])):
        J+=[(n+'EyelidHinge','Head',tuple(e[:3])),(n+'Eyelid',n+'EyelidHinge',tuple(e[:3])),(n+'Shoulder','Chest',(s*70,5,545)),(n+'UpperArm',n+'Shoulder',(s*188,0,532)),(n+'LowerArm',n+'UpperArm',(s*302,26,400)),(n+'Hand',n+'LowerArm',(s*326,68,282)),
            (n+'UpperLeg','Hips',(s*112,-5,205)),(n+'LowerLeg',n+'UpperLeg',(s*122,2,125)),(n+'Foot',n+'LowerLeg',(s*128,-5,70)),(n+'Toes',n+'Foot',(s*146,72,44))]
    return J
def q_axis(a,deg): a=np.array(a,float);h=np.radians(np.asarray(deg,float))/2;return np.concatenate([np.sin(h)[...,None]*a,np.cos(h)[...,None]],-1)
def qm(a,b):
    x1,y1,z1,w1=np.moveaxis(a,-1,0);x2,y2,z2,w2=np.moveaxis(b,-1,0);return np.stack([w1*x2+x1*w2+y1*z2-z1*y2,w1*y2-x1*z2+y1*w2+z1*x2,w1*z2+x1*y2-y1*x2+z1*w2,w1*w2-x1*x2-y1*y2-z1*z2],-1)
def rot(x=0,y=0,z=0,n=1):
    x,y,z=(np.broadcast_to(np.asarray(v,float),(n,)) for v in(x,y,z));return qm(q_axis([0,1,0],y),qm(q_axis([1,0,0],x),q_axis([0,0,1],z)))
def mat(q):
    x,y,z,w=np.moveaxis(q,-1,0);return np.stack([np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],-1),np.stack([2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],-1),np.stack([2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1)],-2)
class Clip:
    def __init__(s,J,dur,fps=30):
        s.J=J;s.n=int(round(dur*fps))+1;s.t=np.linspace(0,dur,s.n);s.u=s.t/dur;s.R={};s.P={};s.S={};s.rest={j[0]:np.array([j[2][0],j[2][2],j[2][1]],float)*.001-np.array([0,.031,0]) for j in J};s.par={j[0]:j[1] for j in J}
    def r(s,b,x=0,y=0,z=0): s.R[b]=rot(x,y,z,s.n)
    def both(s,b,fn):
        """fn(side) gives (x,y,z) for his left (+1) and right (-1); y and z are mirrored for you"""
        for n,k in(('Left',1),('Right',-1)): x,y,z=fn(k);s.r(n+b,x,np.asarray(y)*k,np.asarray(z)*k)
    def world(s,pts):
        """where points fixed to a bone are in every frame: pts = {bone:[(x,y,z)...]} in standing position"""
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
        for n,k in(('Left',1),('Right',-1)): pts[n+'Foot']=[(k*.128,0,-.072),(k*.100,0,.05),(k*.165,0,.05)];pts[n+'Toes']=[(k*.14,0,.125),(k*.18,0,.12)]
        w=s.world(pts);y=np.min([q[:,1] for v in w.values() for q in v],0);p=s.P.get('Hips',np.zeros((s.n,3))).copy();p[:,1]+=-y+air;s.P['Hips']=p;return s.world(pts)
    def tracks(s):
        o={}
        for b,q in s.R.items(): o[(b,'rotation')]=(s.t,q)
        for b,p in s.P.items(): o[(b,'translation')]=(s.t,p+s.rest[b]-(s.rest[s.par[b]] if s.par[b] else 0))
        for b,v in s.S.items(): o[(b,'scale')]=(s.t,v)
        return o
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def bump(u,a,b,c,d): return ss(a,b,u)*(1-ss(c,d,u))
LID=80.
def clips(J,GZ):
    C={};info={};S,co,pi2=np.sin,np.cos,2*np.pi
    # ---- standing: slow breathing, sleepy sway
    c=Clip(J,4.);a=pi2*c.u;c.r('Spine',1.2*S(a),0,1.2*S(a));c.r('Chest',-1.6*S(a),1.5*S(a),-.6*S(a));c.r('Neck',.8*S(a-.5));c.r('Head',1.8*S(a-.8),2.5*S(a),2.6*S(a-.6));c.both('Shoulder',lambda k:(0,0,1.6*S(a)));c.both('UpperArm',lambda k:(2.2*S(a-.7+.4*k),0,2.*S(a-.4)));c.both('LowerArm',lambda k:(-2.5-2.5*S(a-1.+.4*k),0,0));c.both('Hand',lambda k:(-3*S(a-1.3),0,0))
    b=1+.028*S(a);c.S['Belly']=np.stack([b,1+.012*S(a),b],-1);b=1+.010*S(a);c.S['Chest']=np.stack([b,1+0*b,b],-1);c.r('Hips',0,0,.7*S(a));c.both('UpperLeg',lambda k:(0,0,-.7*k*S(a)));c.ground();C['Idle']=c.tracks()
    # ---- walking and running on the spot: move him forward at the speed given in the file
    def gait(dur,A,knee,lean,arm,elbow,roll,yaw,bob,sway,air):
        c=Clip(J,dur);a=pi2*c.u;F={}
        for n,k in(('Left',0.),('Right',np.pi)):
            f=a+k;th=-A*co(f)                                             # th>0: leg back. It goes back while on the floor (S>0) and swings forward in the air
            kn=knee*np.clip(-S(f),0,1)**1.2+3;c.r(n+'UpperLeg',th-.35*kn+(0 if A<30 else -4),0,0);c.r(n+'LowerLeg',kn)
            hold=np.clip(S(f)*2.2+.25,0,1);c.r(n+'Foot',-(th+.65*kn)*hold+(1-hold)*(6-.15*A*co(f)));c.r(n+'Toes',-14*np.clip(-co(f),0,1)**2*np.clip(1-S(f),0,1))
        c.r('Hips',lean*.4,-yaw*co(a),-roll*S(a));c.r('Spine',lean*.35,yaw*.8*co(a),roll*.7*S(a));c.r('Chest',lean*.25+1.5*S(2*a),yaw*.9*co(a),roll*.5*S(a));c.r('Neck',-lean*.4);c.r('Head',-lean*.5+2.2*S(2*a-.8),-yaw*.6*co(a),-roll*.55*S(a-.5))
        for n,k,s in(('Left',0.,1),('Right',np.pi,-1)):
            f=a+k;c.r(n+'UpperArm',arm*co(f)-lean*.3,0,s*(6+2*S(2*a)));c.r(n+'LowerArm',-elbow-.5*arm*np.clip(-co(f),0,1));c.r(n+'Hand',6*co(f-.6));c.r(n+'Shoulder',0,-s*.0+3*co(f),0)
        c.P['Hips']=np.stack([sway*.001*S(a),0*a,0*a],-1);w=c.ground(air*.001*np.abs(S(a+.35))**1.3 if air else 0);b=1+.035*S(2*a-1.2);c.S['Belly']=np.stack([2-b,b,2-b],-1)
        z=w['LeftFoot'][1][:,2];st=(S(a)>.35);v=-np.gradient(z,c.t)[st].mean();return c.tracks(),float(v)
    C['Walk'],v=gait(1.0,25,34,3,17,10,5.5,7,1,13,0);info['walkSpeed']=round(v,3)
    C['Run'],v=gait(.6,36,62,11,34,42,5,10,1,8,34);info['runSpeed']=round(v*1.25,3)
    # ---- jump: crouch, fly, land softly
    c=Clip(J,1.2);u=c.u;cr=bump(u,0,.17,.22,.32)+.9*bump(u,.66,.74,.80,1.);fl=bump(u,.24,.34,.60,.70);h=np.where((u>.27)&(u<.70),np.sin(np.pi*np.clip((u-.27)/.43,0,1)),0)
    c.both('UpperLeg',lambda k:(-34*cr-18*fl,0,5*fl));c.both('LowerLeg',lambda k:(62*cr+34*fl,0,0));c.both('Foot',lambda k:(-28*cr+14*fl,0,0));c.r('Hips',10*cr-2*fl);c.r('Spine',9*cr-5*fl);c.r('Chest',6*cr-5*fl);c.r('Head',-14*cr-6*fl);c.both('UpperArm',lambda k:(22*cr-28*fl,0,8*cr+34*fl));c.both('LowerArm',lambda k:(-14*cr-22*fl,0,0));c.ground(.24*h);b=1+.10*cr-.05*fl;c.S['Belly']=np.stack([b,2-b,b],-1);C['Jump']=c.tracks()
    # ---- wave with his right hand, head to one side
    c=Clip(J,2.6);u=c.u;up=bump(u,.02,.24,.80,.99);w=S(pi2*4*(u-.24)/.56)*bump(u,.20,.30,.72,.82);c.r('RightShoulder',0,0,-12*up);c.r('RightUpperArm',-14*up,0,-(54+4*w)*up);c.r('RightLowerArm',-14*up,0,-(82*up+17*w));c.r('RightHand',0,0,-13*w);c.r('LeftUpperArm',3*up,0,3*up);c.r('LeftLowerArm',-6*up);c.r('Hips',0,0,1.5*up);c.r('Spine',0,0,3.5*up);c.r('Chest',0,4*up,2.5*up);c.r('Head',-3*up,-4*up,8*up+1.5*w);c.r('Neck',0,0,3*up);c.both('UpperLeg',lambda k:(0,0,-1.5*k*up));c.ground();C['Wave']=c.tracks()
    # ---- falls asleep standing up, wakes, looks round
    c=Clip(J,6.);u=c.u;dz=ss(.02,.45,u)*(1-ss(.62,.69,u));nod=dz+.10*S(pi2*3*u)*dz;lk=bump(u,.70,.76,.80,.86)-bump(u,.82,.88,.92,.99);c.r('Head',15*nod-5*bump(u,.62,.68,.72,.8),16*lk,5*dz);c.r('Neck',6*nod);c.r('Chest',5*dz);c.r('Spine',3*dz,0,2.5*S(pi2*2*u)*dz);c.both('UpperArm',lambda k:(-4*dz,0,-2*dz));c.both('LowerArm',lambda k:(-4*dz,0,0));sh=np.clip(ss(.05,.40,u)*(1-ss(.62,.655,u)),0,1);sh=np.maximum(sh,bump(u,.71,.722,.728,.745));c.r('LeftEyelid',LID*sh);c.r('RightEyelid',LID*sh);b=1+.03*S(pi2*2*u);c.S['Belly']=np.stack([b,b,b],-1);C['Sleepy']=c.tracks()
    # ---- blink: only moves the eyelids, so play it on top of any other movement
    c=Clip(J,.30,60);s=bump(c.u,0,.36,.46,1.);c.r('LeftEyelid',LID*s);c.r('RightEyelid',LID*s);C['Blink']=c.tracks()
    return C,info
