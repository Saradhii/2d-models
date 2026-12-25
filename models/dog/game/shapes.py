"""The dog's body shapes, measured from the three drawings.
Units are drawing pixels: X = picture right (his left), F = towards the viewer, Z = up. The floor is at Z = GZ."""
import numpy as np
from scipy.interpolate import PchipInterpolator as Pch
D=2600.;DS=2655.;CZ=540.;GZ=22.                                                 # camera distance (front and back, side) and height of the drawings, floor
CX={'front':600.,'back':598.,'side':630.}                                 # picture x of the dog's middle
sstep=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def project(p,v):
    """3D point -> pixel of the drawing (front, back, side = his right side, side2 = his left side)"""
    X,F,Z=p[...,0],p[...,1],p[...,2]
    if v=='front': k=D/(D-F);x=CX[v]+X*k
    elif v=='back': k=D/(D+F);x=CX[v]-X*k
    elif v=='side': k=D/(DS+X);x=CX['side']+F*k
    else: k=D/(DS-X);x=CX['side']+F*k
    return x,1140-(CZ+(Z-CZ)*k)
VDIR={'front':(0,1,0),'back':(0,-1,0),'side':(-1,0,0),'side2':(1,0,0)}
CAM={'front':(0,D,CZ),'back':(0,-D,CZ),'side':(-DS,0,CZ),'side2':(DS,0,CZ)}
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
def ell(p,c,r): q=p-np.array(c,float);r=np.array(r,float);a=np.linalg.norm(q/r,axis=-1);b=np.linalg.norm(q/r**2,axis=-1);return a*(a-1)/np.maximum(b,1e-9)
def cap(p,a,b,ra,rb): a,b=np.array(a,float),np.array(b,float);v=b-a;t=np.clip(((p-a)@v)/(v@v),0,1);return np.linalg.norm(p-a-t[...,None]*v,axis=-1)-(ra+(rb-ra)*t)
def grad(f,p,e=1.): g=np.stack([(f(p+np.eye(3)[i]*e)-f(p-np.eye(3)[i]*e)) for i in range(3)],-1);return g/np.maximum(np.linalg.norm(g,axis=-1,keepdims=True),1e-9)
class Loft:
    """a body part drawn as one rounded slice per height: rows of (height, x from, x to, back, front)"""
    def __init__(s,rows,n=2.2):
        r=np.array(sorted(rows),float);s.z=r[:,0];s.f=[Pch(r[:,0],r[:,i]) for i in range(1,5)];s.n=n
    def slice(s,z): z=np.clip(z,s.z[0],s.z[-1]);return [f(z) for f in s.f]
    def __call__(s,p):
        a,b,c,d=s.slice(p[...,2]);u=np.abs(p[...,0]-(a+b)/2);v=np.abs(p[...,1]-(c+d)/2);k=np.maximum(((u/np.maximum((b-a)/2,1))**s.n+(v/np.maximum((d-c)/2,1))**s.n)**(1/s.n),1e-6)
        return np.maximum((1-1/k)*np.hypot(u,v),np.maximum(s.z[0]-p[...,2],p[...,2]-s.z[-1]))
sym=lambda rows:[(z,-w,w,b,f) for z,w,b,f in rows]
# ------------------------------------------------------------------ body and legs
TORSO=Loft(sym([(725,86,-52,92),(700,112,-66,112),(670,140,-80,130),(645,156,-90,146),(620,166,-96,162),(580,174,-99,190),(540,175,-100,201),(490,174,-102,207),(440,172,-110,211),(400,172,-140,208),(365,173,-168,198),(330,176,-180,176),(290,180,-182,140),(255,172,-176,92),(230,146,-160,62),(212,96,-130,36),(200,40,-90,0)]),2.05)
LEGR=[(330,60,120,-110,20),(296,36,158,-156,44),(262,20,176,-172,60),(230,14,184,-168,64),(190,13,188,-150,62),(160,14,190,-134,56),(130,15,191,-126,44),(106,17,193,-124,32),(92,22,195,-124,44),(78,28,197,-123,66),(62,33,199,-121,80),(46,35,200,-119,88),(34,37,198,-117,89),(26,40,194,-114,87),(16,46,188,-108,82)]
def leg(s): return Loft([(z,a,b,c,d) if s>0 else (z,-b,-a,c,d) for z,a,b,c,d in LEGR],2.35)
LEG={1:leg(1),-1:leg(-1)}
def body(p):
    d=TORSO(p);l=np.minimum(LEG[1](p),LEG[-1](p));return np.maximum(smin(d,l,48),GZ-p[...,2])
# ------------------------------------------------------------------ head: skull with the neck fur, muzzle, beard, open mouth
SKULL=Loft(sym([(1012,30,46,92),(1006,54,34,112),(994,82,18,142),(972,108,0,188),(945,122,-18,222),(920,129,-34,240),(890,132,-52,238),(860,133,-64,230),(830,134,-72,222),(800,138,-77,206),(770,147,-80,186),(740,157,-76,168),(710,164,-72,156),(680,165,-70,150),(655,160,-70,146),(630,146,-66,138),(612,120,-50,120),(600,80,-20,90)]),2.2)
MUZZLE=Loft(sym([(838,16,196,250),(828,34,150,278),(816,66,118,296),(806,94,100,302),(795,114,88,305),(775,128,74,309),(750,136,66,310),(725,138,64,304),(704,135,66,289),(688,127,74,272),(674,106,92,250),(664,72,112,226)]),2.2)
BEARD=Loft(sym([(700,66,130,268),(680,76,134,269),(660,76,140,266),(640,70,148,256),(615,56,156,244),(590,38,164,228),(570,20,170,210),(556,8,178,196)]),2.1)
def solidhead(p): return smin(smin(SKULL(p),MUZZLE(p),18),BEARD(p),14)
# ------------------------------------------------------------------ ears, arms, tail
EARR=[(958,112,122,34,74),(948,110,140,18,92),(930,112,158,6,108),(905,116,176,-6,122),(880,118,195,-14,130),(850,122,216,-18,132),(825,124,226,-17,130),(800,126,226,-10,128),(775,130,217,-2,124),(755,134,207,8,117),(735,138,201,18,106),(718,142,199,30,92),(706,148,192,40,78),(698,158,180,50,66)]
def ear(s): return Loft([(z,a,b,c,d) if s>0 else (z,-b,-a,c,d) for z,a,b,c,d in EARR],2.1)
EAR={1:ear(1),-1:ear(-1)}
ARMR=[(652,110,146,-46,16),(640,106,168,-68,38),(622,104,186,-80,56),(595,112,212,-88,74),(560,128,238,-91,90),(520,140,262,-86,100),(480,152,282,-72,106),(440,160,296,-52,109),(400,163,303,-40,109),(365,164,303,-33,107),(335,168,296,-26,103),(310,178,284,-14,96),(290,190,268,0,84),(274,204,250,16,66),(266,216,238,28,52)]
def arm(s): return Loft([(z,a,b,c,d) if s>0 else (z,-b,-a,c,d) for z,a,b,c,d in ARMR],2.15)
ARM={1:arm(1),-1:arm(-1)}
TAILP=np.array([(-140,292),(-176,288),(-215,276),(-252,280),(-286,304),(-308,342),(-314,384),(-310,416),(-306,436)],float);TAILR=np.array([(50,50),(54,56),(62,66),(72,70),(80,70),(82,64),(72,56),(48,42),(22,22)],float)
_t=np.linspace(0,1,len(TAILP));_tc=np.linspace(0,1,60);TC=np.stack([Pch(_t,TAILP[:,i])(_tc) for i in(0,1)],-1);TR=np.stack([Pch(_t,TAILR[:,i])(_tc) for i in(0,1)],-1)
def tailpos(p):
    """how far along the tail (0..1)"""
    d=np.linalg.norm(p[...,None,1:]-TC,axis=-1);w=np.exp(-(d-d.min(-1,keepdims=True))/6.);return (w*_tc).sum(-1)/w.sum(-1)
def tail(p):
    t=tailpos(p)*59;i=np.clip(t.astype(int),0,58);f=(t-i)[...,None];c=TC[i]*(1-f)+TC[i+1]*f;r=TR[i]*(1-f)+TR[i+1]*f;v=np.linalg.norm(p[...,1:]-c,axis=-1);u=np.abs(p[...,0]);k=np.maximum(np.hypot(u/r[...,0],v/r[...,1]),1e-6);return (1-1/k)*np.hypot(u,v)
# ------------------------------------------------------------------ backpack
BAG=Loft(sym([(728,86,-158,-96),(722,102,-182,-93),(710,112,-200,-91),(694,122,-214,-90),(672,127,-226,-89),(650,130,-234,-88),(630,131,-238,-88),(606,131,-238,-88),(597,130,-228,-88),(560,130,-234,-88),(543,132,-236,-88),(538,142,-237,-88),(480,144,-241,-90),(440,143,-240,-91),(412,136,-230,-93),(392,122,-216,-96),(374,98,-198,-104),(360,66,-176,-116)]),3.4)
def bag(p): return BAG(p)
NOSE=lambda p:smin(ell(p,(0,315,784),(42.5,23,26)),ell(p,(0,315,764),(27,22,20)),14)
TONGUE=lambda p:smin(ell(p,(0,240,690),(31,34,21)),ell(p,(0,226,704),(30,40,14)),8)
