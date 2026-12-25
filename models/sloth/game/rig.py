"""Step 3. Add the light fur pieces, the skeleton and the animations, and write sloth.glb (the file the game loads).
Reads work/mesh.npz and textures/, writes sloth.glb"""
import os,sys,json,struct,io,time;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H+'/..');sys.path.insert(0,H)
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt as edt,gaussian_filter as gf
from scipy.spatial import cKDTree
import body as Bd
from body import sstep,WORK,Hd,neck,arm,furfoot,GZ,tdir
from shapes import smin,grad,collar_z,sleeve_axis,torso
import anim
t0=time.time();rng=np.random.default_rng(11);M=np.load(WORK+'/mesh.npz',allow_pickle=True);Z=np.load(WORK+'/body.npz',allow_pickle=True);Hd.w=Z['hw'];Hd.b=Z['hb'];Hd.make();names=[str(n) for n in M['names']]
hexc=lambda h:np.array([int(h.lstrip('#')[i:i+2],16) for i in(0,2,4)],float)/255
lin=lambda c:np.where(c>.04045,((np.maximum(c,0)+.055)/1.055)**2.4,c/12.92)
# ---------------------------------------------------------------- where fur grows and which way it lies
CROWN=np.array([0,-48,985.])
def flow(kind,p):
    if kind=='head':
        d=p-CROWN;d=d/np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1);k=np.clip((930-p[:,2])/170,0,1)[:,None];d=d*(1-.55*k)+np.array([0,0,-1.])*.95*k
        fr=sstep(20,120,p[:,1])[:,None];q=p-np.array([4.,205,822.]);q=q/np.maximum(np.linalg.norm(q,axis=1,keepdims=True),1);low=np.clip((900-p[:,2])/150,0,1)[:,None];q=q*(1-.6*low)+np.array([0,-.25,-.85])*low;return d*(1-fr)+q*fr
    if kind=='beard':                                                      # front of the head: away from the face, and down over the neck
        q=p-np.array([4.,150,800.]);q=q/np.maximum(np.linalg.norm(q,axis=1,keepdims=True),1);low=sstep(790,650,p[:,2])[:,None];return q*(1-.62*low)+np.stack([p[:,0]*.0012,0*p[:,0]-.10,0*p[:,0]-1.],1)*low
    if kind=='neck': return np.stack([p[:,0]*.0015,0*p[:,0]+.25,0*p[:,0]-1],1)
    if kind=='arm': s=np.sign(p[:,0]);return np.stack([.32*np.sign((p[:,0]*s-300))*s,0*s+.32,0*s-1.],1)
    return np.stack([(p[:,0]-np.sign(p[:,0])*134)*.006,(p[:,1]-20)*.006,0*p[:,0]-1.],1)
def scatter(P,T,f,keep,gap):
    q=P[T];A=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1);n=int(A.sum()/2/gap**2*14);i=rng.choice(len(T),n,p=A/A.sum());r=rng.random((n,2));r=np.where(r.sum(1,keepdims=True)>1,1-r,r);p=q[i,0]+r[:,:1]*(q[i,1]-q[i,0])+r[:,1:]*(q[i,2]-q[i,0]);p=p[keep(p)];t=cKDTree(p);dead=np.zeros(len(p),bool);out=[]
    for j in range(len(p)):
        if dead[j]: continue
        out.append(j);dead[t.query_ball_point(p[j],gap)]=True
    return p[out]
# Each tuft is a small pointed blade. It carries the paint of the skin below it, so it always matches the drawing.
CV,CN,CU,CC,CT,CW,CK=[],[],[],[],[],[],[];IDX=M['idx'];RES=IDX.shape[0];MT=M['T'];CEN=M['V'][MT].mean(1);UM=M['UV'];nV=[0]
def tufts(kind,names_,p,f,ln,wd,hts,tipup=0.,dark=.86,tip=1.0):
    ids=[names.index(n) for n in names_];tr=np.where(np.isin(M['PI'][MT[:,0]],ids))[0];_,k=cKDTree(CEN[tr]).query(p,k=6);best=None
    # the triangle under every root, and how 3D steps turn into steps on the picture
    A=M['V'][MT[tr[k]]];e1,e2,w=A[:,:,1]-A[:,:,0],A[:,:,2]-A[:,:,0],p[:,None]-A[:,:,0];d11,d12,d22=(e1*e1).sum(-1),(e1*e2).sum(-1),(e2*e2).sum(-1);w1,w2=(w*e1).sum(-1),(w*e2).sum(-1);dt=np.maximum(d11*d22-d12**2,1e-9);u=(d22*w1-d12*w2)/dt;v=(d11*w2-d12*w1)/dt;bad=np.maximum(np.maximum(-u,-v),np.maximum(u+v-1,0));j=np.argmin(bad,1);I=np.arange(len(p));t_=tr[k[I,j]];u,v=np.clip(u[I,j],0,1),np.clip(v[I,j],0,1);E1,E2=e1[I,j],e2[I,j];D11,D12,D22,DT=d11[I,j],d12[I,j],d22[I,j],dt[I,j]
    Ut=UM[MT[t_]];g1,g2=Ut[:,1]-Ut[:,0],Ut[:,2]-Ut[:,0];uv0=Ut[:,0]+u[:,None]*g1+v[:,None]*g2
    def step(d): a=(d*E1).sum(1);b=(d*E2).sum(1);s=(D22*a-D12*b)/DT;r=(D11*b-D12*a)/DT;return s[:,None]*g1+r[:,None]*g2
    n=len(p);R=4;t=np.linspace(0,1,R);cur=p.copy();L=ln*rng.uniform(.75,1.2,n)
    if kind in('head','neck','beard'): L=np.minimum(L,np.maximum((p[:,2]-collar_z(tdir(p))-(9 if kind=='head' else 14))*1.02,9))   # tuck into the collar, never over it
    jit=rng.normal(0,.10,(n,3));up=rng.random(n)**2.5*tipup;rows=[];nr=[];base=[];side=None;bend=rng.normal(0,.10,n)
    for i in range(R):
        g=grad(f,cur,2.);e=f(cur);rows.append(cur+g*(hts[i]+up*t[i]**1.5-e)[:,None]);base.append(cur-g*e[:,None]);nr.append(g);d=flow(kind,cur)+jit;d-=(d*g).sum(1,keepdims=True)*g;d/=np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-6);s_=np.cross(d,g);s_/=np.maximum(np.linalg.norm(s_,axis=1,keepdims=True),1e-6);d=d+s_*(bend*(i+1))[:,None]
        if side is None: side=s_
        cur=rows[-1]+d*(L/(R-1))[:,None]
    w=wd*rng.uniform(.75,1.25,n);prof=[.14,.95,.74];st=np.stack([step(b_-p) for b_ in base],1);sw=step(side);scale=np.zeros(n)
    for q in(.7,.5,.3,.15):                                            # keep the paint inside the right piece of the picture
        ok=np.ones(n,bool)
        for i in(1,2,3):
            c=np.clip(((uv0+st[:,i]*q)*RES).astype(int),0,RES-1);k_=IDX[c[:,1],c[:,0]];ok&=(k_>=0)&(np.linalg.norm(CEN[k_]-(p+(base[i]-p)*q),axis=1)<34)
        scale=np.where((scale==0)&ok,q,scale)
    good=(scale>=.69)&((kind not in('head','beard'))|(Bd.furry(p)>.93));_,k_=cKDTree(p[good]).query(p[~good]);src=np.where(good)[0][k_];uv0[~good]=uv0[src];st[~good]=st[src];sw[~good]=sw[src];scale[~good]=.7   # on a seam: borrow the paint of a neighbour
    br=np.clip(rng.normal(.95,.045,n),.82,1.);tn=dark+(tip-dark)*t**.8;b0=nV[0];o=[]
    for i in range(R-1):
        for s in(-1,1):
            wi=w*prof[i]/2;CV.append(rows[i]+side*(s*wi)[:,None]-nr[i]*1.2);nn=nr[i]+side*s*.38;CN.append(nn/np.linalg.norm(nn,axis=1,keepdims=True));CU.append(uv0+st[:,i]*scale[:,None]+sw*(s*wi*scale)[:,None]);CC.append(np.repeat((br*tn[i])[:,None],3,1))
    CV.append(rows[-1]);CN.append(nr[-1]);CU.append(uv0+st[:,-1]*scale[:,None]);CC.append(np.repeat((br*tn[-1])[:,None],3,1))
    for _ in range(2*(R-1)+1): CK.append(p);CW.append(np.full(n,{'head':0,'beard':0,'neck':1,'arm':2,'foot':3}[kind]))
    J_=lambda q:b0+q*n+I
    for i in range(R-2): a,b,c,d_=J_(2*i),J_(2*i+1),J_(2*i+2),J_(2*i+3);CT.append(np.stack([a,b,d_],1));CT.append(np.stack([a,d_,c],1))
    CT.append(np.stack([J_(2*R-4),J_(2*R-3),J_(2*R-2)],1));nV[0]+=n*(2*(R-1)+1)
def hood(p): return ((Bd.furry(p)>.45)|((Bd.face_sd(p)<5)&(rng.random(len(p))<.5)))&(p[:,2]>collar_z(tdir(p))+14)&(p[:,2]>562)
HV,HT=M['V'],MT[M['PI'][MT[:,0]]==names.index('head')]
p=scatter(HV,HT,Hd,hood,11.8);tuft=np.linalg.norm((p-[0,-30,985])*[1,1,.6],axis=1)<46;k=p[:,1]<70
tufts('head',['head'],p[k&~tuft],Hd,66,12,(.6,2.6,3.6,4.),8);tufts('beard',['head'],p[~k&~tuft],lambda q:smin(Hd(q),neck(q),10),46,12.5,(.6,3.2,4.5,5.5),8);tufts('head',['head'],p[tuft],Hd,42,9.5,(.6,5,8,10),24)
sub=lambda n:MT[M['PI'][MT[:,0]]==names.index(n)]
p=scatter(HV,sub('neck'),neck,lambda p:(p[:,2]>collar_z(tdir(p))-8)&np.where(p[:,1]>20,(p[:,2]<665)&(Hd(p)>-9),(p[:,2]<650)&(Hd(p)<-13)),14.);tufts('neck',['neck'],p,neck,44,15,(.6,4,6.5,6),9)
for s,n in((-1,'R'),(1,'L')):
    f=lambda q,s=s:arm(q,s);a0,a1=sleeve_axis(s);dd=(a1-a0)/np.linalg.norm(a1-a0);p=scatter(HV,sub('arm'+n),f,lambda q:((q-a1)@dd>0)&(q[:,2]>228),14.);tufts('arm',['arm'+n],p,f,54,14,(.6,3.6,5.5,6.),11)
    f=lambda q,s=s:furfoot(q,s);p=scatter(HV,sub('foot'+n),f,lambda q:(q[:,1]<54+rng.normal(0,6,len(q)))&(q[:,2]>GZ+14)&(q[:,2]<92),11.);tufts('foot',['foot'+n],p,f,22,11,(.6,2.2,2.5,1.5),4)
FV=np.concatenate(CV);FN=np.concatenate(CN);FU=np.concatenate(CU);FC=np.concatenate(CC);FT=np.concatenate(CT);FK=np.concatenate(CK);FW=np.concatenate(CW);FV[:,2]=np.maximum(FV[:,2],GZ+1);print('tufts',len(FT)//5,'triangles',len(FT),round(time.time()-t0,1),flush=True)
# ---------------------------------------------------------------- skeleton (his own left is picture right)
E_=Z['eyes'];J=anim.JOINTS(E_);JN=[j[0] for j in J];JI={n:i for i,n in enumerate(JN)}
def wtorso(p):
    w=np.zeros((len(p),len(J)));z=p[:,2];a=sstep(235,330,z);b=sstep(330,450,z);w[:,JI['Hips']]=1-a;w[:,JI['Spine']]=a*(1-b);w[:,JI['Chest']]=a*b
    be=.65*np.exp(-((p[:,0]/150)**2+((z-330)/95)**2))*sstep(20,150,p[:,1]);w*=(1-be)[:,None];w[:,JI['Belly']]=be
    for s,n in((-1,'Right'),(1,'Left')):                                   # the sleeves are their own pieces and follow the arms
        h=.45*sstep(90,190,p[:,0]*s)*sstep(450,560,z);w*=(1-h)[:,None];w[:,JI[n+'Shoulder']]+=h
    return w
def smooth(V,T,w,n):
    u,i=np.unique(np.round(V,2),axis=0,return_inverse=True);i=i.ravel();W_=np.zeros((len(u),w.shape[1]));W_[i]=w;e=i[np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]])];e=np.concatenate([e,e[:,::-1]]);c=np.bincount(e[:,0],minlength=len(u))[:,None]
    for _ in range(n): a=np.stack([np.bincount(e[:,0],W_[e[:,1],q],minlength=len(u)) for q in range(W_.shape[1])],1);W_=.5*W_+.5*a/np.maximum(c,1)
    return W_[i]
TOPV=Z['top_V'];TOPW=smooth(TOPV,Z['top_T'],wtorso(TOPV),14);TOPK=cKDTree(TOPV)
def wsleeve(p,s,n): w=np.zeros((len(p),len(J)));k=sstep(-.45,.10,Bd.sleeve(p,s)[1]);w[:,JI[n+'UpperArm']]=k;w[:,JI[n+'Shoulder']]=1-k;return w
def wtop(p): d,i=TOPK.query(p,k=4);a=1/(d+.5);a/=a.sum(1,keepdims=True);return (TOPW[i]*a[...,None]).sum(1)   # trims stick to the cloth under them
def wone(p,n): w=np.zeros((len(p),len(J)));w[:,JI[n]]=1;return w
def wleg(p):
    w=np.zeros((len(p),len(J)));z=p[:,2];k=sstep(250,150,z);lo=sstep(150,92,z);l=sstep(-38,38,p[:,0]);cr=.35+.65*sstep(5,70,np.abs(p[:,0]));k=k*cr
    for s,n in((1-l,'Right'),(l,'Left')): w[:,JI[n+'UpperLeg']]=k*s*(1-lo);w[:,JI[n+'LowerLeg']]=k*s*lo
    w[:,JI['Hips']]=1-k;return w
def wfoot(p,n):
    w=np.zeros((len(p),len(J)));t=sstep(60,95,p[:,1]);a=sstep(62,104,p[:,2])*(1-t);u=sstep(100,150,p[:,2]);w[:,JI[n+'Toes']]=t;w[:,JI[n+'LowerLeg']]=a*(1-u);w[:,JI[n+'UpperLeg']]=a*u;w[:,JI[n+'Foot']]=1-t-a;return w
def warm_(p,n):
    w=np.zeros((len(p),len(J)));z=p[:,2];a=sstep(440,360,z);b=sstep(300,250,z);w[:,JI[n+'UpperArm']]=1-a;w[:,JI[n+'LowerArm']]=a*(1-b);w[:,JI[n+'Hand']]=a*b;return w
def wneck(p):
    w=np.zeros((len(p),len(J)));a=sstep(505,565,p[:,2]);b=sstep(565,640,p[:,2]);w[:,JI['Chest']]=1-a;w[:,JI['Neck']]=a*(1-b);w[:,JI['Head']]=a*b;return w
def weights(n,p):
    side='Right' if n.rstrip('0123456789').endswith('R') else 'Left'
    if n in('top','hem','collar','placket'): return wtop(p)
    if n.startswith(('sleeve','cuff')): return wsleeve(p,-1 if side=='Right' else 1,side)
    if n.startswith('button'): return np.repeat(wtop(p.mean(0,keepdims=True)),len(p),0)
    if n=='trousers' or n.startswith('legcuff'): return wleg(p)
    if n.startswith('arm'): return warm_(p,side)
    if n.startswith('hand'): return wone(p,side+'Hand')
    if n.startswith('claw'): return wone(p,side+('Hand' if n[-1] in '012' else 'Toes'))
    if n.startswith('foot'): return wfoot(p,side)
    if n=='neck': return wneck(p)
    if n.startswith('lid'): return wone(p,side+'Eyelid')
    return wone(p,'Head')
V=M['V'];BW=np.zeros((len(V),len(J)))
for i,n in enumerate(names): k=M['PI']==i;BW[k]=weights(n,V[k])
FWt=np.zeros((len(FV),len(J)))
for c,fn in((0,lambda p:wone(p,'Head')),(1,wneck)): k=FW==c;FWt[k]=fn(FK[k])
for sd,n in((-1,'Right'),(1,'Left')):
    k=(FW==2)&(FK[:,0]*sd>0);FWt[k]=warm_(FK[k],n);k=(FW==3)&(FK[:,0]*sd>0);FWt[k]=wfoot(FK[k],n)
def top4(w): i=np.argsort(-w,1)[:,:4];v=np.take_along_axis(w,i,1);v/=v.sum(1,keepdims=True);i=np.where(v>0,i,0);return i.astype(np.uint8),v.astype(np.float32)
# ---------------------------------------------------------------- write the GLB
U=.001;G=lambda p:np.stack([p[...,0]*U,(p[...,2]-GZ)*U,p[...,1]*U],-1);GN=lambda n:np.stack([n[...,0],n[...,2],n[...,1]],-1)
blob=bytearray();views=[];acc=[]
def view(b,target=None):
    while len(blob)%4: blob.append(0)
    v={'buffer':0,'byteOffset':len(blob),'byteLength':len(b)}
    if target: v['target']=target
    blob.extend(b);views.append(v);return len(views)-1
def accessor(a,typ,target=None,mm=False,norm=False):
    a=np.ascontiguousarray(a);ct={'f':5126,'B':5121,'H':5123,'I':5125}[a.dtype.char if a.dtype.char!='L' else 'I'];d={'bufferView':view(a.tobytes(),target),'componentType':ct,'count':len(a),'type':typ}
    if norm: d['normalized']=True
    if mm: q=a.reshape(len(a),-1);d['min']=[float(x) for x in q.min(0)];d['max']=[float(x) for x in q.max(0)]
    acc.append(d);return len(acc)-1
def attrs(v,n,uv,w,c):
    j,k=top4(w);n=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9);d={'POSITION':accessor(G(v).astype(np.float32),'VEC3',34962,True),'NORMAL':accessor(GN(n).astype(np.float32),'VEC3',34962),'TEXCOORD_0':accessor(uv.astype(np.float32),'VEC2',34962),'JOINTS_0':accessor(j,'VEC4',34962),'WEIGHTS_0':accessor(k,'VEC4',34962)}
    d['COLOR_0']=accessor(np.concatenate([(np.clip(c,0,1)*65535),np.full((len(c),1),65535)],1).astype(np.uint16),'VEC4',34962,norm=True)
    return d
T=M['T'][:,::-1];pt=M['PI'][T[:,0]];kind=np.array([1 if n.startswith(('nose','claw','button')) else 2 if n.startswith('eye') else 0 for n in names])[pt];A0=None
shade=np.ones(len(V))                                                     # skin under the fur is a little darker, so the tufts stand out
for i,n in enumerate(names):
    k=M['PI']==i
    if n=='head': shade[k]=1-.15*Bd.furry(V[k])
    elif n.startswith(('neck','arm')): shade[k]=.85
    elif n.startswith('foot'): shade[k]=1-.12*(1-sstep(48,70,V[k][:,1]))
A0=attrs(V,M['N'],M['UV'],BW,np.repeat(shade[:,None],3,1)**2.2)
prim=[{'attributes':A0,'indices':accessor(T[kind==k].ravel().astype(np.uint16 if len(V)<65536 else np.uint32),'SCALAR',34963),'material':k} for k in(0,1,2)]
prim2=[{'attributes':attrs(FV,FN,FU,FWt,np.clip(FC,0,1)**2.2),'indices':accessor(FT[:,::-1].ravel().astype(np.uint32),'SCALAR',34963),'material':3}]
def img(im,fmt,**k): b=io.BytesIO();im.save(b,fmt,**k);return {'bufferView':view(b.getvalue()),'mimeType':'image/'+fmt.lower()}
images=[img(Image.open(H+'/textures/sloth_color.png').convert('RGB'),'JPEG',quality=90,subsampling=0),img(Image.open(H+'/textures/sloth_normal.png').convert('RGB'),'JPEG',quality=92,subsampling=0)]
pos={j[0]:np.array(j[2],float) for j in J};nodes=[];AIM={'LeftEyelidHinge':E_[1][4],'RightEyelidHinge':E_[0][4]}
for n,pa,q in J:
    r=G(np.array(q,float))-(G(pos[pa]) if pa else 0);nd={'name':n,'translation':[float(x) for x in r]};ch=[JI[m] for m,pb,_ in J if pb==n]
    if ch: nd['children']=ch
    if n in AIM: a=np.radians(AIM[n])/2;nd['rotation']=[0.,float(np.sin(a)),0.,float(np.cos(a))]
    nodes.append(nd)
nj=len(nodes);ib=np.zeros((nj,4,4),np.float32)
for i,n in enumerate(JN):
    A=np.eye(4);A[:3,3]=G(pos[n]);h=n.replace('Eyelid','EyelidHinge') if n.endswith('Eyelid') else n
    if h in AIM: a=np.radians(AIM[h]);A[:3,:3]=[[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]]
    ib[i]=np.linalg.inv(A).T
nodes+=[{'name':'SlothBody','mesh':0,'skin':0},{'name':'SlothFur','mesh':1,'skin':0},{'name':'Sloth','children':[0,nj,nj+1]}]
clips,info=anim.clips(J,GZ);anims=[]
for name,tr in clips.items():
    sm=[];cn=[];tc={}
    for (node,path),(t,v) in tr.items():
        kt=(len(t),float(t[-1]));tc.setdefault(kt,None)
        if tc[kt] is None: tc[kt]=accessor(np.asarray(t,np.float32),'SCALAR',mm=True)
        sm.append({'input':tc[kt],'output':accessor(np.asarray(v,np.float32),'VEC4' if path=='rotation' else 'VEC3'),'interpolation':'LINEAR'});cn.append({'sampler':len(sm)-1,'target':{'node':JI[node],'path':path}})
    anims.append({'name':name,'samplers':sm,'channels':cn})
mt=lambda n,r,**k:{'name':n,'pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':r},**k}
gl={'asset':{'version':'2.0','generator':'2d-models sloth build'},'scene':0,'scenes':[{'nodes':[nj+2]}],'nodes':nodes,'meshes':[{'name':'SlothBody','primitives':prim},{'name':'SlothFur','primitives':prim2}],
 'materials':[mt('Body',.88,normalTexture={'index':1},doubleSided=True),mt('Shiny',.36,normalTexture={'index':1}),mt('Eyes',.42,extensions={'KHR_materials_specular':{'specularFactor':.18}}),{'name':'Fur','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'baseColorFactor':[1.,1.,1.,1.],'metallicFactor':0,'roughnessFactor':.9}}],
 'textures':[{'source':0,'sampler':0},{'source':1,'sampler':0}],'images':images,'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}],'skins':[{'name':'SlothSkeleton','joints':list(range(nj)),'skeleton':0,'inverseBindMatrices':accessor(ib.reshape(nj,16),'MAT4')}],'animations':anims,'accessors':acc,'bufferViews':views}
gl['asset']['extras']=info;gl['extensionsUsed']=['KHR_materials_specular']
while len(blob)%4: blob.append(0)
gl['buffers']=[{'byteLength':len(blob)}];js=json.dumps(gl,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
with open(H+'/sloth.glb','wb') as f: f.write(struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(blob))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(blob),0x004E4942)+bytes(blob))
print('sloth.glb',round(os.path.getsize(H+'/sloth.glb')/1e6,2),'MB, triangles',len(T)+len(FT),'bones',nj,'clips',list(clips),info,round(time.time()-t0,1),'s')
