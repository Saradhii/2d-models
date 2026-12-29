"""glass.py OUT.png PICTURE ... : show half see-through areas that are wider than a normal soft edge (red), figure in grey. Lists the biggest ones."""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as nd
T=[]
for f in sys.argv[2:]:
    im=np.asarray(Image.open(f).convert('RGBA')); a=im[...,3].astype(np.float32)/255; k=a.shape[1]/1200; g=(a>.08)&(a<.92)
    core=nd.binary_opening(g,iterations=max(1,round(1.1*k))); wide=nd.binary_dilation(core,iterations=round(1.1*k))&g; L,n=nd.label(wide); s=nd.sum(wide,L,range(1,n+1))/k**2; o=nd.find_objects(L)
    print(f.split('/')[-1],'glassy area',int(wide.sum()/k**2),'small px;',[(int(o[i][1].start/k),int(o[i][0].start/k),int(o[i][1].stop/k),int(o[i][0].stop/k),int(s[i])) for i in np.argsort(-s)[:7]])
    y=im[...,:3].mean(-1)*.6+70; q=np.dstack([y]*3)*a[...,None]+235*(1-a[...,None]); q[nd.binary_dilation(wide,iterations=round(k))]=(230,20,20); T.append(Image.fromarray(q.clip(0,255).astype(np.uint8)).resize((1000,1000),Image.LANCZOS).crop((150,50,850,980)))
w=Image.new('RGB',(700*len(T),930)); [w.paste(t,(700*i,0)) for i,t in enumerate(T)]; w.save(sys.argv[1])
