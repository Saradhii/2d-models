"""cloth_whole.py NAME ... : where the new fabric is (red) in the four views, and the new pictures"""
import sys, numpy as np
from PIL import Image
L='/home/ubuntu/projects/2d-models-lab/'; ns=sys.argv[1:]; s=500; W=Image.new('RGB',(4*s,len(ns)*s),(200,200,205))
for j,n in enumerate(ns):
    for i,v in enumerate(('front','three_quarter','side','back')):
        a=Image.open(L+f'cloud_in/big/{n}-{v}.png').convert('RGBA'); b=Image.open(L+f'work/cloth/main/{n}-{v}.png').convert('RGBA'); x=np.array(a.resize((750,750),Image.BOX)).astype(float); d=np.abs(np.array(a).astype(int)[...,:3]-np.array(b).astype(int)[...,:3]).max(-1)>3; d=np.array(Image.fromarray((d*255).astype(np.uint8)).resize((750,750),Image.BOX)).astype(float)/255; d=np.minimum(1,d*1.6)*(x[...,3]>0)
        k=x[...,3:]/255; y=x[...,:3]*k+np.array([200,200,205])*(1-k); y=y*(1-.6*d[...,None])+np.array([255,0,60])*.6*d[...,None]; W.paste(Image.fromarray(y.astype(np.uint8)).crop((90,40,660,730)).resize((s*570//690,s)),(i*s+40,j*s))
W.save(L+'work/heads.png')
