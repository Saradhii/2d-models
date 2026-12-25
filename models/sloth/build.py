"""Step 2. Build the whole sloth (body, eyes, clothes, fur, lights, camera) and save sloth.blend.
Run: python build.py   (needs the Blender Python module: pip install bpy scipy scikit-image pillow)"""
import sys,os,time,math;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
import numpy as np,bpy,mathutils
from scipy.spatial import cKDTree
from shapes import *
T0=time.time();rng=np.random.default_rng(7);U=.001
def lin(h):
    h=h.lstrip('#');c=np.array([int(h[i:i+2],16) for i in(0,2,4)],float)/255;return np.where(c>.04045,((c+.055)/1.055)**2.4,c/12.92)
def B(p):p=np.asarray(p,float);return np.stack([p[...,0],-p[...,1],p[...,2]],-1)*U
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
def obj(name,P,F,mat,uv=None,smooth=True,attrs={}):
    me=bpy.data.meshes.new(name);me.from_pydata(B(P).tolist(),[],[list(map(int,f)) for f in F]);me.materials.append(mat)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if uv is not None:
        l=me.uv_layers.new(name='uv');vi=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',vi);l.data.foreach_set('uv',np.asarray(uv,np.float32)[vi].ravel())
    for k,v in attrs.items(): me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',np.asarray(v,np.float32))
    o=bpy.data.objects.new(name,me);sc.collection.objects.link(o);return o
def grid(P,cu=False,cv=False):
    a,b=P.shape[:2];I=np.arange(a*b).reshape(a,b);i=np.arange(a if cv else a-1);j=np.arange(b if cu else b-1);i,j=np.meshgrid(i,j,indexing='ij');i2=(i+1)%a;j2=(j+1)%b
    return P.reshape(-1,3),np.stack([I[i,j],I[i,j2],I[i2,j2],I[i2,j]],-1).reshape(-1,4)
# ---------------------------------------------------------------- materials
def mat(name,col,rough=.6,**k):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes['Principled BSDF'];n.inputs['Base Color'].default_value=(*(lin(col) if isinstance(col,str) else col),1);n.inputs['Roughness'].default_value=rough
    for a,v in k.items(): n.inputs[a.replace('_',' ')].default_value=v
    return m,m.node_tree,n
def image_mat(name,path,rough,**k):
    m,t,n=mat(name,'FFFFFF',rough,**k);i=t.nodes.new('ShaderNodeTexImage');i.image=bpy.data.images.load(path);i.image.pack();i.extension='EXTEND';t.links.new(i.outputs[0],n.inputs['Base Color']);return m,t,n,i
def bump(t,n,scale,strength,dist=.001,kind='noise'):
    x=t.nodes.new('ShaderNodeTexNoise' if kind=='noise' else 'ShaderNodeTexVoronoi');x.inputs['Scale'].default_value=scale;c=t.nodes.new('ShaderNodeTexCoord');t.links.new(c.outputs['Object'],x.inputs['Vector'])
    b=t.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=strength;b.inputs['Distance'].default_value=dist;t.links.new(x.outputs[0],b.inputs['Height']);t.links.new(b.outputs[0],n.inputs['Normal'])
FACE,ft,fn,fi=image_mat('face',H+'/textures/face.png',.75,Subsurface_Weight=.10,Subsurface_Scale=.015,Specular_IOR_Level=.2);fn.inputs['Sheen Weight'].default_value=.0;bump(ft,fn,420,.12)
EYE,_,en,ei_=image_mat('eye',H+'/textures/eyes.png',.6,Specular_IOR_Level=0.)
_.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.16;_.links.new([n_ for n_ in _.nodes if n_.type=='TEX_IMAGE'][0].outputs[0],_.nodes['Principled BSDF'].inputs['Emission Color'])
SKIN,st,sn=mat('skin','CD8563',.5,Subsurface_Weight=.15,Subsurface_Scale=.02);bump(st,sn,160,.15)
UNDER,_,_=mat('under fur','5E4337',.9)
CLAW,ct,cn=mat('claw','5A4B42',.32);bump(ct,cn,60,.1)
NOSE,nt,nn=mat('nose','322E2D',.47);bump(nt,nn,330,.45,.0012)
DARK,_,_=mat('dark','040303',1.,Specular_IOR_Level=0.);LID,_,_=mat('lid','0E0908',.8,Specular_IOR_Level=.1);HOLE,_,_=mat('button hole','7A5E9C',.8)
CLOTH=dict(light='C3A6D7',dark='B293CC',trim='B093CF')
def cloth(name,a,b=None):
    m,t,n=mat(name,CLOTH[a],.85,Sheen_Weight=.35,Sheen_Roughness=.5);N=t.nodes;L=t.links
    if b:
        uv=N.new('ShaderNodeUVMap');uv.uv_map='uv';s=N.new('ShaderNodeSeparateXYZ');L.new(uv.outputs[0],s.inputs[0]);pp=N.new('ShaderNodeMath');pp.operation='PINGPONG';pp.inputs[1].default_value=.5;L.new(s.outputs[0],pp.inputs[0])
        r=N.new('ShaderNodeMapRange');r.inputs[1].default_value=.23;r.inputs[2].default_value=.27;L.new(pp.outputs[0],r.inputs[0]);mx=N.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[6].default_value=(*lin(CLOTH[a]),1);mx.inputs[7].default_value=(*lin(CLOTH[b]),1);L.new(r.outputs[0],mx.inputs[0]);L.new(mx.outputs[2],n.inputs['Base Color'])
    bump(t,n,520,.6,.002);return m
STR=cloth('pyjama','light','dark');TRIM=cloth('trim','trim')
def stitch(m):
    t=m.node_tree;N=t.nodes;L=t.links;n=N['Principled BSDF'];uv=N.new('ShaderNodeUVMap');uv.uv_map='uv';s=N.new('ShaderNodeSeparateXYZ');L.new(uv.outputs[0],s.inputs[0])
    def M(op,a,b=0.,c=None):
        x=N.new('ShaderNodeMath');x.operation=op
        for i,v in enumerate((a,b) if c is None else (a,b,c)):
            if hasattr(v,'node'): L.new(v,x.inputs[i])
            else: x.inputs[i].default_value=v
        return x.outputs[0]
    ln=M('COMPARE',s.outputs[1],-.52,.045);ds=M('LESS_THAN',M('FRACT',M('DIVIDE',s.outputs[0],6.5)),.68);k=M('MULTIPLY',ln,ds);mx=N.new('ShaderNodeMix');mx.data_type='RGBA';L.new(M('MULTIPLY',k,.55),mx.inputs[0]);mx.inputs[6].default_value=(*lin(CLOTH['trim']),1);mx.inputs[7].default_value=(*lin('7E62A6'),1);L.new(mx.outputs[2],n.inputs['Base Color'])
stitch(TRIM);BUT,bt,bn=mat('button','B892D8',.38,Coat_Weight=.2)
def fur_mat():
    m=bpy.data.materials.new('fur');m.use_nodes=True;t=m.node_tree;t.nodes.clear();o=t.nodes.new('ShaderNodeOutputMaterial');h=t.nodes.new('ShaderNodeBsdfHairPrincipled');h.model='CHIANG';h.parametrization='COLOR'
    a=t.nodes.new('ShaderNodeAttribute');a.attribute_name='col';t.links.new(a.outputs['Color'],h.inputs['Color']);h.inputs['Roughness'].default_value=.42;h.inputs['Radial Roughness'].default_value=.6;h.inputs['Random Roughness'].default_value=.2;t.links.new(h.outputs[0],o.inputs['Surface']);return m
FUR=fur_mat()
# ---------------------------------------------------------------- body parts
def frontuv(P): x,y=project(P,'front');return np.stack([x/1200,1-y/1200],-1)
HP,HF=mc(head,(-230,-210,570),(230,300,1000),3.5);obj('head',HP,HF,FACE,frontuv(HP))
back=HP[HF].mean(1)[:,1]<55;bpy.data.objects['head'].data.materials.append(UNDER);bpy.data.objects['head'].data.polygons.foreach_set('material_index',back.astype(int))
NP,NF=mc(neck,(-215,-180,470),(215,200,720),6);obj('neck',NP,NF,UNDER)
FURPARTS=[('head',HP,HF),('neck',NP,NF)]
SOLID={'head':head,'neck':neck}
for s in(-1,1):
    n='L' if s<0 else 'R';x0,x1=sorted((s*195,s*380));P,F=mc(lambda p:arm(p,s),(x0,-60,190),(x1,150,530),5);obj('arm'+n,P,F,UNDER);FURPARTS.append(('arm'+n,P,F));SOLID['arm'+n]=lambda p,s=s:arm(p,s)
    P,F=mc(lambda p:hand(p,s),(min(s*250,s*325),50,185),(max(s*250,s*325),140,275),2.5);obj('hand'+n,P,F,SKIN)
    x0,x1=sorted((s*60,s*215));P,F=mc(lambda p:foot(p,s),(x0,-90,GZ-6),(x1,160,95),3);obj('foot'+n,P,F,SKIN);FURPARTS.append(('foot'+n,P,F));SOLID['foot'+n]=lambda p,s=s:foot(p,s)
    for k,cl in enumerate(CLAWS(s)+TOES(s)):
        q=np.array(cl);P,F=mc(lambda p:poly(p,[(c[:3],c[3]) for c in cl],4),q[:,:3].min(0)-24,q[:,:3].max(0)+24,1.8);obj(f'claw{n}{k}',P,F,CLAW)
# nose
nc=np.array([8.5,262,761.]);nose=lambda p:smin(smin(ell(p,nc+(0,0,-4),(39.5,27,21)),ell(p,nc+(0,-2,9),(29,25,18.5)),14),ell(p,nc+(1,-2,-16),(20,18,12)),12)
nos=[ray(nose,582,362),ray(nose,627,362)]
def nose2(p):
    d=nose(p)
    for h in nos: d=-smin(-d,ell(p,h+(0,2,0),(9,9,7.9)),3)
    return d
P,F=mc(nose2,nc-(48,36,36),nc+(48,36,40),1.4);obj('nose',P,F,NOSE)
for i,h in enumerate(nos):
    P,F=mc(lambda p:ell(p,h+(0,-5,0),(9.2,3.4,8.1)),h-(12,16,12),h+(12,8,12),1.2);obj(f'nostril{i}',P,F,DARK)
# eyes: a ball sunk in the head, lid line where they meet
def tube(path,rad,m,name,flat=None):
    path=np.array(path,float);n=len(path);tg=np.roll(path,-1,0)-np.roll(path,1,0);tg/=np.linalg.norm(tg,axis=1,keepdims=True);up=np.array([0,1,0.]);a=np.cross(tg,up);a/=np.linalg.norm(a,axis=1,keepdims=True);b=np.cross(tg,a);ph=np.linspace(0,2*np.pi,12,endpoint=False)
    P=path[:,None]+np.array(rad).reshape(-1,1,1)*(np.cos(ph)[None,:,None]*a[:,None]+np.sin(ph)[None,:,None]*b[:,None]);obj(name,*grid(P,True,True),m)
from skimage.measure import points_in_poly
EYES=[(488.,331.,[(454.8,334.7),(459,321),(467.6,311.3),(483.6,303.8),(495.5,301.9),(509.4,306.4),(517.7,316.3),(521.9,328.3),(519.8,340.3),(512.2,350.9),(502.4,356.6),(481.6,360.1),(467.6,354.5),(457.9,345.3)],120.),
      (712.,330.,[(745.3,332),(741.9,319.9),(733.2,310),(721,302.7),(708,299.9),(692.8,303.7),(683.4,312.9),(679.8,327),(682.8,338.3),(691.5,348.9),(706.3,355.6),(722.4,358.1),(734.5,353.9),(742.6,345.4)],60.)]
def loopc(q,n=96):
    q=np.array(q,float);out=[]
    for i in range(len(q)):
        a_,b_,c_,d_=q[i-1],q[i],q[(i+1)%len(q)],q[(i+2)%len(q)]
        for t in np.arange(12)/12: out.append(.5*((2*b_)+(c_-a_)*t+(2*a_-5*b_+4*c_-d_)*t*t+(3*b_-a_-3*c_+d_)*t**3))
    o=np.array(out);l=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(np.vstack([o,o[:1]]),axis=0),axis=1))]);o=np.vstack([o,o[:1]]);u=np.linspace(0,l[-1],n,endpoint=False);return np.stack([np.interp(u,l,o[:,k]) for k in(0,1)],-1)
hx,hy=project(HP,'front');push=np.zeros(len(HP))
for i,(x,y,q,out_) in enumerate(EYES):
    L=loopc(q);ctr=np.array([x,y]);H1=rayv(head,L[:,0],L[:,1]);p=ray(head,x,y);vd=np.array([CX,D,CZ])-p;vd/=np.linalg.norm(vd);R=55.;sg=np.sign(x-600);side=np.array([-sg*16.,0,0])
    c=p+side+vd*(np.median((H1-p)@vd)+4.-np.mean(np.sqrt(np.maximum(R*R-np.sum(((L-ctr)*[1,-1]-side[[0,2]])**2,1),0))));f=lambda q_:np.linalg.norm(q_-c,axis=-1)-R
    P,F=mc(f,c-59,c+59,1.8);ex,ey=project(P,'front');F=F[points_in_poly(np.stack([ex,ey],-1),ctr+(L-ctr)*1.07)[F].all(1)&(((P-c)@vd)>0)[F].all(1)];obj(f'eye{i}',P,F,EYE,frontuv(P))
    E1=rayv(f,L[:,0],L[:,1]);lift=((E1-H1)@vd);rings=[];cols=[]
    for u in np.linspace(0,1,12):
        g_=1+.85*u;px=ctr+(L-ctr)*g_;Hh=rayv(head,px[:,0],px[:,1]);rings.append(Hh+vd*((lift+1.5)*(1-u)**2*(1+u*.9)+1.1*np.sin(np.pi*min(u*1.6,1))-(.7 if u==1 else 0))[:,None])
    rings.insert(0,E1-vd*3.);V=np.stack(rings);fc=grid(V,True);obj(f'eyelid{i}',*fc,FACE,frontuv(fc[0]))
    ang=np.arctan2(-(L[:,1]-y),L[:,0]-x);rt=.9+2.0*np.clip(np.cos(ang-np.radians(out_))+.25,0,1.25)/1.25;Lt=L+(L-ctr)/np.linalg.norm(L-ctr,axis=1,keepdims=True)*(rt*.75)[:,None];tube(rayv(f,Lt[:,0],Lt[:,1])+vd*.8,rt,LID,f'lid{i}')
    from skimage.measure import points_in_poly
    ins=points_in_poly(np.stack([hx,hy],-1),ctr+(L-ctr)*1.12)&(HP[:,1]>90);push[ins]=26.
HP2=HP.copy();HP2[:,1]-=push;bpy.data.objects['head'].data.vertices.foreach_set('co',B(HP2).astype(np.float32).ravel())
# ---------------------------------------------------------------- pyjamas
NS=26
# where each dark stripe starts and ends in the front drawing (pixels), measured at one height
DARK_TOP=[(379,393),(416,439),(469,498),(532,562),(590,629),(661,689),(718,745),(771,792),(812,827)];DARK_TROUSERS=[(385,398),(420,443),(468,498),(526,553),(579,621),(650,675),(702,728),(753,776),(794,811)]
def stripes(dark,x_of,angle_of):
    """returns angle -> stripe number, so the stripes fall where they are drawn; evenly spaced at the back"""
    i=np.argsort(x_of);A=[float(np.interp(v,x_of[i],angle_of[i])) for q in dark for v in q];U_=[k-4+o for k in range(len(dark)) for o in(.25,.75)]
    f=Pch(A+[A[0]+2*np.pi],U_+[U_[0]+NS]);return lambda a:np.where(a<A[0],f(a+2*np.pi)-NS,f(np.maximum(a,A[0])))
th=np.linspace(-np.pi,np.pi,241)[:-1]
v=np.linspace(0,1,90)[:,None];z=hem_z(th)*(1-v)+(collar_z(th)-3)*v;wr=lambda th,z:1.6*np.sin(th*3+z*.021)*np.clip((760-z)/300,0,1)
P=torso(np.broadcast_to(th,z.shape),z,wr(th,z));V,F=grid(P,True);uu=np.broadcast_to(th*NS/(2*np.pi)+.1,z.shape).ravel()
# a clean UV seam at the back: duplicate last column
ta=np.linspace(-1.45,1.45,400);q=torso(ta,np.full(400,CZ+(1140-848-CZ)*(1-235/D)));SU=stripes(DARK_TOP,project(q)[0],ta)
P2=np.concatenate([P,P[:,:1]],1);V,F=grid(P2);uu=np.broadcast_to(np.append(SU(th),SU(th[:1])+NS),P2.shape[:2]).ravel();o=obj('pyjama top',V,F,STR,np.stack([uu,uu*0],-1))
wd=o.modifiers.new('weld','WELD');wd.merge_threshold=1e-5;md=o.modifiers.new('thick','SOLIDIFY');md.thickness=.006;md.offset=-1
def band(center,up,out,h,t,m,name,closed=True,e=3.2):
    ph=np.linspace(0,2*np.pi,20,endpoint=False);c,s=np.cos(ph),np.sin(ph);r=(np.abs(c)**e+np.abs(s)**e)**(-1/e);c,s=c*r,s*r
    P=center[:,None]+h/2*c[None,:,None]*up[:,None]+t*s[None,:,None]*out[:,None];al=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(center,axis=0),axis=1))])
    obj(name,*grid(P,True,closed),m,np.stack([np.repeat(al[:,None],20,1),np.repeat((c*np.where(s>0,1,0)+np.where(s>0,0,9))[None],len(al),0)],-1).reshape(-1,2))
def frame(fn,th,z):
    e=.01;du=fn(th+e,z)-fn(th-e,z);dz=fn(th,z+2)-fn(th,z-2);n=np.cross(du,dz);n/=np.linalg.norm(n,axis=1,keepdims=True);n*=np.sign((n*(fn(th,z)-[0,10,0])*[1,1,0]).sum(1))[:,None];return n
th2=np.linspace(-np.pi,np.pi,361)[:-1]
c=torso(th2,hem_z(th2)-2,2.);n=frame(torso,th2,hem_z(th2)+0*th2);up=np.broadcast_to([0,0,1.],c.shape);band(c,up,n,27,4.6,TRIM,'hem')
zc=collar_z(th2);c=torso(th2,zc,1.);tg=np.roll(c,-1,0)-np.roll(c,1,0);n=frame(torso,th2,zc);up=np.cross(n,tg);up/=np.linalg.norm(up,axis=1,keepdims=True);up*=np.sign(up[:,2])[:,None];band(c,up,n,27,6.,TRIM,'collar')
# button strip
zz=np.linspace(hem_z(0.)-14,collar_z(0.)+9,70);tt=np.full(70,np.radians(-2.2));c=torso(tt,zz,3.5);n=frame(torso,tt,zz);sd=np.cross(n,np.gradient(c,axis=0));sd/=np.linalg.norm(sd,axis=1,keepdims=True);band(c,sd,n,10,2.8,TRIM,'placket',False,3.)
for i,(x,y) in enumerate(((607,660),(606,762),(605,878))):
    f=lambda p:np.zeros(len(p));zt=(CZ+((1140-y)-CZ)/1.095);p=torso(np.array([np.radians((x-600+CX)*.25)]),np.array([zt]),4.)[0];nn=frame(torso,np.array([.02]),np.array([zt]))[0]
    pr=np.array([(0,2.2),(6,2.4),(8.6,3.),(10,5.6),(11.6,6.4),(13,5.),(13.4,2.),(12.8,-2)]);a=np.cross([0,0,1.],nn);a/=np.linalg.norm(a);b=np.cross(nn,a);ph=np.linspace(0,2*np.pi,40,endpoint=False)
    P=p+pr[:,0,None,None]*(np.cos(ph)[None,:,None]*a+np.sin(ph)[None,:,None]*b)+pr[:,1,None,None]*nn;V,F=grid(P,True);obj(f'button{i}',V,F,BUT)
    for k in(-1,1):
        h=p+a*k*3.3+nn*2.3;V,F=mc(lambda q:np.linalg.norm(q-h,axis=-1)-1.9,h-4,h+4,.8);obj(f'hole{i}{k}',V,F,HOLE)
for s in(-1,1):
    n_='L' if s<0 else 'R';a0,a1=sleeve_axis(s);d=(a1-a0)/np.linalg.norm(a1-a0);e1=np.cross(d,[0,1,0.]);e1/=np.linalg.norm(e1);e2=np.array([0,1.,0]);L=np.linalg.norm(a1-a0);t=np.linspace(-.35,1,46);ph=np.linspace(0,2*np.pi,121)
    def ring(tv,ph,off=0.):
        r1=np.interp(tv,[-.35,0,.5,1],[36,70,72,69.5]);r2=np.interp(tv,[-.35,0,.5,1],[52,86,82,79]);r1,r2=r1+off,r2+off;return a0+d*L*tv+np.cos(ph)[:,None]*r1*e1+np.sin(ph)[:,None]*r2*e2
    P=np.stack([ring(x,ph) for x in t]);V,F=grid(P);uu=np.tile(ph/(2*np.pi)*9+.25,len(t));o=obj('sleeve'+n_,V,F,STR,np.stack([uu,uu*0],-1));md=o.modifiers.new('thick','SOLIDIFY');md.thickness=.006;md.offset=0
    ph2=ph[:-1];c=ring(.96,ph2,2.);out=np.cos(ph2)[:,None]*e1+np.sin(ph2)[:,None]*e2;band(c,np.broadcast_to(d,c.shape),out,24,5,TRIM,'cuff'+n_)
    # trouser cuff: follow the leg surface at the bottom
    zb=93.;C=np.array([s*129,3.,zb]);q=[]
    for a in ph2:
        u=np.array([np.cos(a),np.sin(a),0.]);r=60.
        for _ in range(60): r-=float(trousers((C+u*r)[None])[0])*.7
        q.append(C+u*r)
    q=np.array(q);out=(q-C)/np.linalg.norm(q-C,axis=1,keepdims=True);band(q+out*1.5,np.broadcast_to([0,0,1.],q.shape),out,25,4.8,TRIM,'leg cuff'+n_)
P,F=mc(trousers,(-255,-225,74),(255,215,345),4.5);wz=np.interp(P[:,2],[80,120,200,240],[222,226,236,240]);a=np.arcsin(np.clip(P[:,0]/wz,-1,1));a=np.where(P[:,1]>-4,a,np.where(P[:,0]>=0,np.pi-a,-np.pi-a));dz=np.interp(P[:,2],[80,120,200,240],[90,98,172,200]);a2=np.arctan2(P[:,0]/wz,(P[:,1]+4)/dz);w_=np.clip((np.abs(P[:,0]/wz)-.66)/.25,0,1);w_=w_*w_*(3-2*w_);a=a*(1-w_)+a2*w_;px_,py_=project(P);k_=(np.abs(py_-985)<5)&(P[:,1]>20);TU=stripes(DARK_TROUSERS,px_[k_],a[k_]);ff=np.array(F);keep=(P[ff][:,:,2].max(1)>82);ff=ff[keep]
seam=(np.abs(a[ff]).max(1)>2.6)&((a[ff].max(1)-a[ff].min(1))>3);uv=np.stack([TU(a),a*0],-1)
o=obj('trousers',P,ff,STR,uv);l=o.data.uv_layers['uv'].data;vi=np.empty(len(o.data.loops),int);o.data.loops.foreach_get('vertex_index',vi);u=uv[vi].copy();bad=np.repeat(seam,3)&(a[vi]<0);u[bad,0]+=NS;l.foreach_set('uv',u.astype(np.float32).ravel())
print('meshes',round(time.time()-T0,1),flush=True)
# ---------------------------------------------------------------- fur
from PIL import Image
FM=np.asarray(Image.open(H+'/textures/facemask.png'))[...,0].astype(float)/255
def facemask(p):
    x,y=project(p,'front');m=FM[np.clip(y*2,0,2399).astype(int),np.clip(x*2,0,2399).astype(int)];return m*np.clip((p[:,1]-48)/20,0,1)
def sample(P,F,n):
    q=P[F];cr=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);A=np.linalg.norm(cr,axis=1);i=rng.choice(len(F),n,p=A/A.sum());r=rng.random((n,2));r=np.where(r.sum(1,keepdims=True)>1,1-r,r);return q[i,0]+r[:,:1]*(q[i,1]-q[i,0])+r[:,1:]*(q[i,2]-q[i,0]),A.sum()/2
CROWN=np.array([0,-45,985.])
def inside_top(p): # hidden under the pyjama top
    z=p[:,2];t=np.arctan2(p[:,0]/W(np.clip(z,190,650)),(p[:,1]-15)/190);return z<collar_z(t)-16
def flow(name,p,n):
    if name=='head':
        d=p-CROWN;d=d/np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1);k=np.clip((930-p[:,2])/200,0,1)[:,None];d=d*(1-.55*k)+np.array([0,0,-1.])*.75*k
        fr=np.clip((p[:,1]+15)/70,0,1)[:,None];q=p-np.array([4.,205,822.]);q=q/np.maximum(np.linalg.norm(q,axis=1,keepdims=True),1);low=np.clip((900-p[:,2])/170,0,1)[:,None];q=q*(1-.55*low)+np.array([0,-.1,-.85])*low;d=d*(1-fr)+q*fr
    elif name=='neck': d=np.stack([p[:,0]*.0015,0*p[:,0]+.12,0*p[:,0]-1],1)
    elif name.startswith('arm'): s=-1 if name[-1]=='L' else 1;d=np.stack([0*p[:,0]+.25*s*np.sign((p[:,0]-s*285)*s),0*p[:,0]+.18,0*p[:,0]-1.],1)
    else: d=np.stack([(p[:,0]-np.sign(p[:,0])*134)*.006,(p[:,1]-20)*.004,0*p[:,0]-1.],1)
    return d
SPEC=dict(head=(230000,3000,54,.32),neck=(60000,900,50,.42),arm=(76000,1500,50,.40),foot=(15000,420,19,.42))
allP=[];allC=[];allR=[];NPT=8;st=np.linspace(0,1,NPT)
for name,P,F in FURPARTS:
    key=name[:-1] if name[-1] in 'LR' else name;N,NG,LEN,lift=SPEC[key];f=SOLID[name]
    def roots(k):
        p,_=sample(P,F,k)
        if key=='head': m=np.minimum.reduce([facemask(p+np.array(o_)) for o_ in((0,0,0),(5.,0,0),(-5.,0,0),(0,0,5.),(0,0,-9.))]);k_=(rng.random(len(p))>m*1.05)&(p[:,2]>585)
        elif key=='neck': k_=(p[:,2]>490)&(p[:,2]<690)&(head(p)>-4)
        elif key=='foot': k_=(p[:,1]<62+rng.normal(0,7,len(p)))&(p[:,2]>GZ+3)
        else: sg=-1 if name[-1]=='L' else 1;a0,a1=sleeve_axis(sg);dd=(a1-a0)/np.linalg.norm(a1-a0);k_=(p[:,2]>250+rng.normal(0,8,len(p)))&(((p-a1)@dd)>-14)
        k_&=~((inside_top(p))&(key in('head','neck')));return p[k_]
    g=roots(NG*2);g=g[:NG];nG=grad(f,g)
    def path(p,n,ln,jit,li,cu):
        d=flow(name,p,n);d=d+rng.normal(0,jit,p.shape);d-=(d*n).sum(1,keepdims=True)*n;d/=np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-6);Q=[p];cur=p;h=ln/(NPT-1);sd_=np.cross(d,n)
        for i in range(1,NPT):
            a=li*(1-.62*i/(NPT-1));w_=cu[:,:1]*np.sin(cu[:,1:]+i/NPT*3.6);v=(d+sd_*w_)*np.cos(a*1.3)[:,None]+n*np.sin(a*1.3)[:,None]
            v=v+np.array([0,0,-.10])*i/NPT;cur=cur+v*h[:,None];Q.append(cur)
        return np.stack(Q,1)
    near=np.zeros(len(g));lg=LEN*np.clip(rng.normal(1,.2,len(g)),.5,1.35);li=np.clip(rng.normal(lift,.13,len(g)),.12,1.1)
    if key=='head':
        dc=np.linalg.norm(g-np.array([0,-20,975.]),axis=1);tuft=np.exp(-(dc/62)**2);lg*=1+.15*tuft;li+=.14*tuft
        edge=np.clip(1-np.abs(facemask(g+nG*0)-0)*2,0,1);fm=facemask(g+np.array([0,0,-14.]))+facemask(g+np.array([14.,0,0]))+facemask(g-np.array([14.,0,0]));near=np.clip(fm,0,1);up_=np.clip((g[:,2]-690)/60,0,1);lg*=1-.36*near*up_;li*=1-.25*near*up_
    if key=='arm': lg*=np.clip((g[:,2]-215)/110,.36,1);li*=np.clip((g[:,2]-190)/110,.45,1)
    if key=='neck': lg*=rng.uniform(.65,1.25,len(g));li*=rng.uniform(.6,1.2,len(g))
    bk=np.clip((70-g[:,1])/70,0,1) if key=='head' else np.zeros(len(g));lg*=1+.22*bk;li*=1-.42*bk
    cu=np.stack([rng.normal(0,.42,len(g))*(1-.45*bk),rng.uniform(0,6.28,len(g))],1)
    G=path(g,nG,lg,.36 if key=='neck' else .16,li,cu);tg=rng.normal(0,1,len(g))
    p=roots(int(N*1.0));n=grad(f,p);_,ix=cKDTree(g).query(p+rng.normal(0,2.2,p.shape));own=path(p,n,lg[ix]*rng.uniform(.55,1.1,len(p)),.1,li[ix],cu[ix])
    cs={'head':.74,'neck':.74,'arm':.74,'foot':.5}[key];cl=(.05+cs*st**.9)[None,:,None]*np.clip(rng.normal(1,.22,(len(p),1,1)),.3,1.25);C=own*(1-cl)+(G[ix]+(p-g[ix])[:,None]*(1-st[None,:,None])**.8*.55)*cl
    C+=np.cumsum(rng.normal(0,.35,C.shape),1)*st[None,:,None]
    for j in range(1,NPT): # never sink into the body
        q=C[:,j];e=f(q);need=2.+5*np.sin(np.pi*min(st[j],.75));bad=e<need
        if bad.any(): C[bad,j]=q[bad]+grad(f,q[bad])*(need-e[bad])[:,None]
    if key in('head','neck'): # hair inside the neckline stays inside the pyjama top
        for j in range(NPT):
            q=C[:,j];t_=np.arctan2(q[:,0],q[:,1]-10);zc_=collar_z(t_);lim=torso(t_,np.clip(q[:,2],240,650),-13.);rl=np.hypot(lim[:,0],lim[:,1]-10);rq=np.hypot(q[:,0],q[:,1]-10);b=(q[:,2]<zc_+15)&(rq>rl);sc_=np.where(b,rl/np.maximum(rq,1),1);C[:,j,0]=q[:,0]*sc_;C[:,j,1]=10+(q[:,1]-10)*sc_
    root,mid,tip=(lin(x) for x in(('452A21','7F5A4B','B8917F') if key!='foot' else('4C2F25','86604F','B8927E')))
    root=root+(mid-root)*(.85*near[ix])[:,None,None] if key=='head' else root
    if key=='neck': mid,tip,root=mid*1.85,tip*1.6,root*1.8
    if key=='head': q_=(1.12+.24*bk[ix]+.32*np.clip((705-p[:,2])/40,0,1)*np.clip((p[:,1]-20)/40,0,1))[:,None,None];mid,tip,root=mid*q_,tip*q_,(root*q_)
    if key=='arm': mid,tip=mid*1.22,tip*1.15
    C[...,2]=np.maximum(C[...,2],GZ+1.5)
    bright=np.clip(.92+.13*tg[ix]+rng.normal(0,.09,len(p))+.45*(rng.random(len(p))<.03),.55,1.7)
    s_=st[None,:,None];co=np.where(s_<.5,root+(mid-root)*s_*2,mid+(tip-mid)*(s_-.5)*2);co=np.clip(co*bright[:,None,None],0,.95)
    allP.append(C);allC.append(co);allR.append(np.broadcast_to((.74*(1-.9*st**1.3))[None],C.shape[:2])*rng.uniform(.8,1.15,(len(p),1)))
P=np.concatenate(allP);Cc=np.concatenate(allC);Rr=np.concatenate(allR);hc=bpy.data.hair_curves.new('fur');hc.add_curves([NPT]*len(P));hc.points.foreach_set('position',(np.round(B(P)*32768)/32768).astype(np.float32).ravel())  # rounded to 0.03 px so the file stays small
at=hc.attributes.get('radius') or hc.attributes.new('radius','FLOAT','POINT');at.data.foreach_set('value',(np.round(Rr*U*2**20)/2**20).astype(np.float32).ravel())
at=hc.attributes.new('col','BYTE_COLOR','POINT');at.data.foreach_set('color',np.concatenate([Cc,np.ones((*Cc.shape[:2],1))],-1).astype(np.float32).ravel());hc.materials.append(FUR);o=bpy.data.objects.new('fur',hc);sc.collection.objects.link(o)
print('strands',len(P),round(time.time()-T0,1),flush=True)
# ---------------------------------------------------------------- camera and lights (same as the drawings)
piv=bpy.data.objects.new('pivot',None);sc.collection.objects.link(piv);
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));sc.collection.objects.link(cam);cam.parent=piv;cam.location=(CX*U,-2.6,.54);cam.rotation_euler=(math.pi/2,0,0);cam.data.sensor_width=36;cam.data.lens=36*2.6/1.2;sc.camera=cam
def area(n,loc,tgt,size,power,col):
    l=bpy.data.lights.new(n,'AREA');l.shape='DISK';l.size=size;l.energy=power;l.color=col;o=bpy.data.objects.new(n,l);sc.collection.objects.link(o);o.parent=piv;o.location=loc;o.rotation_euler=(mathutils.Vector(tgt)-mathutils.Vector(loc)).to_track_quat('-Z','Y').to_euler()
area('key',(-2.1,-1.45,1.65),(0,0,.6),.9,47.0,(1,.94,.87));area('fill',(1.9,-1.5,.8),(0,0,.5),1.8,4.59,(0.281, 0.473, 1));area('low',(-.8,-2.5,.25),(0,0,.4),1.2,15.8,(1, 0.7, 0.55));area('top',(-.3,-.3,2.6),(0,0,.9),.9,24.1,(0.9, 1, 0.88));area('rimL',(-1.5,1.2,1.3),(0,0,.7),.9,11.5,(1, 0.56, 0.4));area('rimR',(1.5,1.3,1.2),(0,0,.7),.9,4.4,(0.592, 0.611, 1))
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;b=w.node_tree.nodes['Background'];b.inputs[0].default_value=(.828,.899,1,1);b.inputs[1].default_value=.375
sc.render.engine='CYCLES';sc.cycles.samples=64;sc.cycles.use_denoising=True;sc.render.film_transparent=True;sc.render.resolution_x=sc.render.resolution_y=1200;sc.view_settings.view_transform='Standard'
bpy.ops.wm.save_as_mainfile(filepath=H+'/sloth.blend',compress=True);print('saved',round(time.time()-T0,1))
