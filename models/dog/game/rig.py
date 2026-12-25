"""Step 4. Skeleton, movements and textures into dog.glb (the file the game loads)."""
import os,json,struct,io,time;H=os.path.dirname(os.path.abspath(__file__))
import numpy as np
from PIL import Image
import anim,skeleton as sk
from skeleton import JOINTS,JN,JI
from shapes import GZ
from paint import WORK
t0=time.time();M=np.load(WORK+'/mesh.npz');K=np.load(WORK+'/cards.npz');Fz=np.load(WORK+'/tufts.npz');U=.001;G=lambda p:np.stack([p[...,0]*U,(p[...,2]-GZ)*U,p[...,1]*U],-1);GN=lambda n:n[...,[0,2,1]]
def top4(w): i=np.argsort(-w,1)[:,:4];v=np.take_along_axis(w,i,1);v=v/v.sum(1,keepdims=True);q=np.floor(v*255+.5).astype(int);q[:,0]+=255-q.sum(1);i=np.where(q>0,i,0);return i.astype(np.uint8),q.astype(np.uint8)
blob=bytearray();views=[];acc=[]
def view(b,target=None):
    while len(blob)%4: blob.append(0)
    v={'buffer':0,'byteOffset':len(blob),'byteLength':len(b)}
    if target: v['target']=target
    blob.extend(b);views.append(v);return len(views)-1
def accessor(a,typ,target=None,mm=False,norm=False):
    a=np.ascontiguousarray(a);d={'bufferView':view(a.tobytes(),target),'componentType':{'f':5126,'B':5121,'H':5123,'I':5125}[a.dtype.char if a.dtype.char!='L' else 'I'],'count':len(a),'type':typ}
    if norm: d['normalized']=True
    if mm: q=a.reshape(len(a),-1);d['min']=[float(x) for x in q.min(0)];d['max']=[float(x) for x in q.max(0)]
    acc.append(d);return len(acc)-1
def attrs(v,n,uv,w): j,k=top4(w);n=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9);return {'POSITION':accessor(G(v).astype(np.float32),'VEC3',34962,True),'NORMAL':accessor(GN(n).astype(np.float32),'VEC3',34962),'TEXCOORD_0':accessor((np.clip(uv,0,1)*65535+.5).astype(np.uint16),'VEC2',34962,norm=True),'JOINTS_0':accessor(j,'VEC4',34962),'WEIGHTS_0':accessor(k,'VEC4',34962,norm=True)}
ind=lambda T,n:accessor(T[:,::-1].ravel().astype(np.uint16 if n<65536 else np.uint32),'SCALAR',34963)
j2=lambda a,b:np.concatenate([M[a],Fz[b]]);BT=np.concatenate([M['T'],Fz['T']+len(M['V'])]);prim=[{'attributes':attrs(j2('V','V'),j2('N','N'),j2('UV','U'),j2('W','W')),'indices':ind(BT,len(M['V'])+len(Fz['V'])),'material':0}];prim2=[{'attributes':attrs(K['V'],K['N'],K['U'],K['W']),'indices':ind(K['T'],len(K['V'])),'material':1}]
def img(im,fmt,**k): b=io.BytesIO();im.save(b,fmt,**k);return {'bufferView':view(b.getvalue()),'mimeType':'image/'+fmt.lower()}
images=[img(Image.open(H+f'/textures/dog_{n}.png').convert('RGB'),'JPEG',quality=q,subsampling=0,optimize=True) for n,q in(('color',90),('side',86))]+[img(Image.open(H+'/textures/dog_hair.png'),'PNG',optimize=True)]
pos={j[0]:np.array(j[2],float) for j in JOINTS};nodes=[]
for n,pa,q in JOINTS:
    nd={'name':n,'translation':[float(x) for x in G(np.array(q,float))-(G(pos[pa]) if pa else 0)]};ch=[JI[m] for m,pb,_ in JOINTS if pb==n]
    if ch: nd['children']=ch
    nodes.append(nd)
nj=len(nodes);ib=np.zeros((nj,4,4),np.float32)
for i,n in enumerate(JN): A=np.eye(4);A[:3,3]=-G(pos[n]);ib[i]=A.T
nodes+=[{'name':'DogBody','mesh':0,'skin':0},{'name':'DogHair','mesh':1,'skin':0},{'name':'Dog','children':[0,nj,nj+1]}]
clips,info=anim.clips();anims=[]
for name,tr in clips.items():
    sm=[];cn=[];tc={}
    for (node,path),(t,v) in tr.items():
        kt=(len(t),float(t[-1]))
        if kt not in tc: tc[kt]=accessor(np.asarray(t,np.float32),'SCALAR',mm=True)
        sm.append({'input':tc[kt],'output':accessor(np.asarray(v,np.float32),'VEC4' if path=='rotation' else 'VEC3'),'interpolation':'LINEAR'});cn.append({'sampler':len(sm)-1,'target':{'node':JI[node],'path':path}})
    anims.append({'name':name,'samplers':sm,'channels':cn})
L=json.load(open(WORK+'/light.json'));c=np.array(L['coef']);info['light']={'sky':[round(float(x),4) for x in c[0]+c[1]],'ground':[round(float(x),4) for x in c[0]-c[1]],'sun':[round(float(x),4) for x in c[2]],'sunFrom':[round(float(x),4) for x in L['key']]};info['sideTexture']=1
mt=lambda n,i,**k:{'name':n,'pbrMetallicRoughness':{'baseColorTexture':{'index':i},'metallicFactor':0,'roughnessFactor':1},**k}
gl={'asset':{'version':'2.0','generator':'2d-models dog build','extras':info},'scene':0,'scenes':[{'nodes':[nj+2]}],'nodes':nodes,'meshes':[{'name':'DogBody','primitives':prim},{'name':'DogHair','primitives':prim2}],'materials':[mt('Dog',0),mt('Hair',2,alphaMode='MASK',alphaCutoff=.42)],
 'textures':[{'source':0,'sampler':0},{'source':1,'sampler':0},{'source':2,'sampler':0}],'images':images,'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}],'skins':[{'name':'DogSkeleton','joints':list(range(nj)),'skeleton':0,'inverseBindMatrices':accessor(ib.reshape(nj,16),'MAT4')}],'animations':anims,'accessors':acc,'bufferViews':views}
while len(blob)%4: blob.append(0)
gl['buffers']=[{'byteLength':len(blob)}];js=json.dumps(gl,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
with open(H+'/dog.glb','wb') as f: f.write(struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(blob))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(blob),0x004E4942)+bytes(blob))
print('dog.glb',round(os.path.getsize(H+'/dog.glb')/1e6,2),'MB, triangles',len(BT)+len(K['T']),'bones',nj,'clips',list(clips),{k:v for k,v in info.items() if 'Speed' in k},round(time.time()-t0,1),'s')
