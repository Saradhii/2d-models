"""Sloth body shapes. Units are reference pixels: X = picture right, F = towards the viewer, Z = up (ground 0)."""
import numpy as np
from scipy.interpolate import PchipInterpolator as Pch
from skimage.measure import marching_cubes
D=2600.;CZ=540.                       # camera distance / height read from the drawings
CX=4.                                 # the front drawing's body middle is 4 px left of the picture middle
SX=570.                               # side-view x that equals F=0
def ell(p,c,r):
    q=(p-np.array(c,float));r=np.array(r,float);k0=np.linalg.norm(q/r,axis=-1);k1=np.linalg.norm(q/r**2,axis=-1);return k0*(k0-1)/np.maximum(k1,1e-9)
def smin(a,b,k):
    h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
def cap(p,a,b,ra,rb):
    a,b=np.array(a,float),np.array(b,float);v=b-a;t=np.clip(((p-a)@v)/(v@v),0,1);return np.linalg.norm(p-a-t[...,None]*v,axis=-1)-(ra+(rb-ra)*t)
def poly(p,pts,k=18):
    d=None
    for (a,ra),(b,rb) in zip(pts[:-1],pts[1:]):
        e=cap(p,a,b,ra,rb);d=e if d is None else smin(d,e,k)
    return d
def mc(f,lo,hi,h):
    ax=[np.arange(l,u+h,h) for l,u in zip(lo,hi)];G=np.stack(np.meshgrid(*ax,indexing='ij'),-1)
    v=np.stack([f(G[i]) for i in range(len(ax[0]))]);V,T,_,_=marching_cubes(v,0,spacing=(h,)*3);return V+np.array(lo),T[:,::-1]
# ---- head
def head(p):
    d=ell(p,(0,0,778),(206,184,190))
    d=smin(d,ell(p,(0,74,846),(136,146,112)),45)
    d=smin(d,ell(p,(0,106,688),(189,130,95)),40)
    d=smin(d,ell(p,(0,205,764),(60,60,44)),38)
    return smin(d,ell(p,(0,203,727),(78,52,34)),26)
def neck(p): return smin(ell(p,(0,10,600),(196,168,120)),ell(p,(0,66,585),(150,92,95)),40)
# ---- pyjama top, a loft: half width, back and front for each height
_y=lambda *a:1140-np.array(a,float)
W=Pch(_y(960,930,900,850,800,750,700,650,600,560,520,490),[249,252,252,250,243,229,215,206,204,207,214,214])
FR=Pch(_y(960,918,900,850,800,750,700,650,605,560,520,490),np.array([800,806,808,811,810,804,794,779,764,745,722,705])-SX)
BK=Pch(_y(960,920,900,850,800,750,700,650,600,540,520,490),np.array([345,341,340,342,352,367,385,399,407,411,411,411])-SX)
def torso(th,z,off=0.,n=2.25):
    """th=0 is the front middle, + is picture right"""
    s,c=np.sin(th),np.cos(th);w=W(z);f=FR(z);b=BK(z);m=(f+b)/2;d=(f-b)/2;r=(np.abs(s)**n+np.abs(c)**n)**(-1/n)
    x=(w+off)*s*r;F=m+(d+off)*c*r;return np.stack([x,F,z+0*x],-1)
def collar_z(th):
    a=np.abs(np.degrees((th+np.pi)%(2*np.pi)-np.pi));return Pch([0,12,30,50,70,90,120,180],_y(626,617,598,570,545,533,534,534))(a)
def hem_z(th): return 228.+0*th
# ---- trousers
def trousers(p):
    b=ell(p,(0,-8,236),(238,200,114))
    out=b
    for s in(-1,1): out=smin(out,cap(p*np.array([1,.94,1.]),(s*130,2,190),(s*127,4,84),96,87),42)
    return np.maximum(out,80-p[...,2])
def sleeve_axis(s): return np.array([s*175.,0,545.]),np.array([s*270.,3,441.])
ARM=lambda s:[((s*250,2,470),45),((s*292,24,376),42),((s*305,56,292),36),((s*304,80,250),27)]
def arm(p,s): return poly(p,ARM(s),45)
def hand(p,s):
    d=ell(p,(s*(290+HX),92,226+HZ),(28,27,27))
    for a,b,r in HANDF(s): d=smin(d,cap(p,a,b,r,r*.9),8)
    return d
HZ=11.;HX=9.
def HANDF(s): return [((s*(284+HX),100,250+HZ),(s*(272+HX),113,254+HZ),12),((s*(288+HX),106,222+HZ),(s*(280+HX),119,212+HZ),12),((s*(300+HX),94,214+HZ),(s*(296+HX),106,200+HZ),12)]
def CLAWS(s): return [[(x+s*HX,f,z+HZ,r) for x,f,z,r in c] for c in _CL(s)]
def _CL(s): return [[(s*277,112,262,12),(s*270,121,249,12),(s*264,127,236,9),(s*260,130,225,4.5)],[(s*286,117,217,12),(s*279,126,208,12),(s*273,131,199,9),(s*267,133,191,4.5)],[(s*303,104,204,12.5),(s*295,113,194,12.5),(s*285,119,185,9.5),(s*276,121,179,4.5)]]
GZ=31.                                # height of the floor once the drawn perspective is undone
def foot(p,s): 
    d=ell(p,(s*128,18,GZ+24),(65,96,28));return np.maximum(smin(d,ell(p,(s*148,80,GZ+21),(56,50,24)),20),GZ-p[...,2])
def TOES(s): return [[(s*(x),108+f,GZ+q+4,q),(s*(x+1),126+f,GZ+q+2,q),(s*(x+2),142+f,GZ+q*.75,q*.72),(s*(x+2),152+f,GZ+q*.45,q*.4)] for x,f,q in((136,2,12),(158,4,15),(180,-4,14),(198,-18,11))]
def ray(f,x,y,t0=1500.):
    """3D point where the front-view pixel (x,y) meets surface f"""
    c=np.array([CX,D,CZ]);d=np.array([x-600.,-D,(1140-y)-CZ]);d/=np.linalg.norm(d);t=t0
    for _ in range(300):
        e=float(f((c+t*d)[None])[0]);t+=e*.7
        if abs(e)<.02: break
    return c+t*d
def rayv(f,x,y,t0=1500.):
    c=np.array([CX,D,CZ]);x,y=np.asarray(x,float),np.asarray(y,float);d=np.stack([x-600.,0*x-D,(1140-y)-CZ],-1);d/=np.linalg.norm(d,axis=1,keepdims=True);t=np.full(len(x),t0)
    for _ in range(120):
        e=f(c+t[:,None]*d);t=np.minimum(t+e*.8,2900)
        if np.abs(e).max()<.03: break
    return c+t[:,None]*d
def grad(f,p,e=1.):
    g=np.stack([(f(p+np.eye(3)[i]*e)-f(p-np.eye(3)[i]*e)) for i in range(3)],-1);return g/np.maximum(np.linalg.norm(g,axis=-1,keepdims=True),1e-9)
def project(p,view='front'):
    """3D -> reference picture pixel"""
    X,F,Z=p[...,0],p[...,1],p[...,2]
    if view=='front': k=D/(D-F);return 600+(X-CX)*k,1140-(CZ+(Z-CZ)*k)
    if view=='back': k=D/(D+F);return 600-X*k,1140-(CZ+(Z-CZ)*k)
    k=D/(D+X);return SX+F*k,1140-(CZ+(Z-CZ)*k)
