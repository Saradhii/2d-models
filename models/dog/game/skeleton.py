"""The dog's bones, which bone moves which part, and the pose he has in each drawing.
Bones point the same way as the world when he stands still: x = his left, y = up, z = forward."""
import numpy as np
from shapes import sstep,TC,_tc,tailpos
def _J():
    J=[('Root',None,(0,0,22)),('Hips','Root',(0,-40,285)),('Spine','Hips',(0,0,360)),('Belly','Spine',(0,60,390)),('Chest','Spine',(0,0,500)),('Pack','Chest',(0,-95,600)),('Neck','Chest',(0,0,620)),('Head','Neck',(0,0,680)),('Jaw','Head',(0,120,705))]
    for n,s in(('Left',1),('Right',-1)):
        J+=[(n+'Eyelid','Head',(s*52-.5,181,850)),(n+'Ear','Head',(s*126,52,926)),(n+'EarTip',n+'Ear',(s*182,55,815)),(n+'Shoulder','Chest',(s*80,-8,625)),(n+'UpperArm',n+'Shoulder',(s*146,-12,622)),(n+'LowerArm',n+'UpperArm',(s*222,14,455)),(n+'Hand',n+'LowerArm',(s*236,32,335)),
            (n+'UpperLeg','Hips',(s*102,-40,270)),(n+'LowerLeg',n+'UpperLeg',(s*104,-36,155)),(n+'Foot',n+'LowerLeg',(s*110,-50,72)),(n+'Toes',n+'Foot',(s*114,40,44))]
    J+=[('Tail1','Hips',(0,-150,291)),('Tail2','Tail1',(0,-225,275)),('Tail3','Tail2',(0,-290,308)),('Tail4','Tail3',(0,-314,370))]
    return J
JOINTS=_J();JN=[j[0] for j in JOINTS];JI={n:i for i,n in enumerate(JN)};PAR={j[0]:j[1] for j in JOINTS};POS={j[0]:np.array([j[2][0],j[2][2],j[2][1]],float) for j in JOINTS}
def rotm(x=0,y=0,z=0):
    x,y,z=np.radians([x,y,z]);c,s=np.cos,np.sin;X=np.array([[1,0,0],[0,c(x),-s(x)],[0,s(x),c(x)]]);Y=np.array([[c(y),0,s(y)],[0,1,0],[-s(y),0,c(y)]]);Z=np.array([[c(z),-s(z),0],[s(z),c(z),0],[0,0,1]]);return Y@X@Z
def matrices(pose):
    """pose = {bone:(turn x, y, z in degrees, then optional move x, y, z in pixels)}; gives one 3x4 matrix per bone"""
    W={}
    for n in JN:
        v=tuple(pose.get(n,(0,0,0)))+(0,)*6;R=rotm(*v[:3]);t=POS[n]-(POS[PAR[n]] if PAR[n] else 0)+np.array(v[3:6],float)
        W[n]=(R,t) if PAR[n] is None else (W[PAR[n]][0]@R,W[PAR[n]][0]@t+W[PAR[n]][1])
    return np.stack([np.concatenate([W[n][0],(W[n][1]-W[n][0]@POS[n])[:,None]],1) for n in JN])
def skin(V,W,pose,N=None):
    M=np.tensordot(W,matrices(pose),1);v=V[:,[0,2,1]];o=((M[:,:,:3]@v[...,None])[...,0]+M[:,:,3])[:,[0,2,1]]
    if N is None: return o
    n=(M[:,:,:3]@N[:,[0,2,1]][...,None])[...,0][:,[0,2,1]];return o,n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
# ---- the three drawings do not show one single pose, so he is posed for each of them
POSES={'front':{'Root':(0,4.5,0),'Pack':(0,24,0,-98,0,0),'Tail1':(-50,0,0)},
 'back':{'Head':(0,0,0,0,9,0),'Tail1':(-12,0,0),'LeftLowerArm':(-34,0,0),'RightLowerArm':(-34,0,0)},
 'side':{'Head':(-12,0,0),'LeftUpperLeg':(-26,0,0),'LeftLowerLeg':(16,0,0),'LeftFoot':(8,0,0)}}
POSES['side2']={k.replace('Left','Right'):v for k,v in POSES['side'].items()}
def weights(n,p):
    """how much every bone moves each point of part n"""
    w=np.zeros((len(p),len(JN)));X,F,Z=p[:,0],p[:,1],p[:,2];s=1 if n.rstrip('0123456789').endswith('L') else -1;S='Left' if s>0 else 'Right'
    def put(b,v): w[:,JI[b]]+=v
    if n in('body','strapU','strapD') or n.startswith(('strap','buckle')):
        a=sstep(285,375,Z);b=sstep(385,520,Z);put('Hips',1-a);put('Spine',a*(1-b));put('Chest',a*b);be=.6*np.exp(-((X/150)**2+((Z-385)/95)**2))*sstep(20,150,F);w*=(1-be)[:,None];put('Belly',be)
        k=sstep(268,205,Z)*(.4+.6*sstep(0,50,np.abs(X)));lo=sstep(185,125,Z);ft=sstep(98,58,Z);to=sstep(14,52,F)*ft;l=sstep(-24,24,X);w*=(1-k)[:,None]
        for q,m in((l,'Left'),(1-l,'Right')): put(m+'UpperLeg',k*q*(1-lo));put(m+'LowerLeg',k*q*lo*(1-ft));put(m+'Foot',k*q*lo*(ft-to));put(m+'Toes',k*q*lo*to)
        if n.startswith('strap'): g=sstep(-62,-92,F);w*=(1-g)[:,None];put('Pack',g)
    elif n=='head':
        jaw=sstep(690,668,Z)*sstep(140,176,F)*sstep(104,82,np.abs(X));up=np.maximum(sstep(630,712,Z),sstep(140,165,F));put('Head',up*(1-jaw));put('Jaw',jaw*up);put('Neck',(1-up)*.7);put('Chest',(1-up)*.3)
    elif n=='tongue': put('Jaw',np.full(len(p),.75));put('Head',np.full(len(p),.25))
    elif n.startswith('ear'): k=sstep(905,775,Z);put(S+'EarTip',k*.8);put(S+'Ear',1-k*.8)
    elif n.startswith('arm'): a=sstep(505,405,Z);b=sstep(362,318,Z);put(S+'UpperArm',1-a);put(S+'LowerArm',a*(1-b));put(S+'Hand',a*b)
    elif n.startswith('clawh'): put(S+'Hand',1.)
    elif n.startswith('claw'): put(S+'Toes',1.)
    elif n=='tail':
        t=tailpos(p);k=[sstep(.18,.40,t),sstep(.42,.62,t),sstep(.62,.82,t)];put('Hips',1-sstep(.0,.10,t));w[:,JI['Tail1']]=sstep(0,.10,t)*(1-k[0]);w[:,JI['Tail2']]=k[0]*(1-k[1]);w[:,JI['Tail3']]=k[0]*k[1]*(1-k[2]);w[:,JI['Tail4']]=k[0]*k[1]*k[2]
    elif n.startswith(('bag','tab','tie')): put('Pack',1.)
    elif n.startswith('lid'): put(S+'Eyelid',1.)
    else: put('Head',1.)
    return w/w.sum(1,keepdims=True)
