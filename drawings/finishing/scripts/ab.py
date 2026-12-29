"""ab.py A.png B.png x0,y0,x1,y1 ... : the same places of two large pictures, each on dark and light, A left pair, B right pair -> work/big/ab.png"""
import sys
from PIL import Image
L='/home/ubuntu/projects/2d-models-lab/'; A=[Image.open(q).convert('RGBA') for q in sys.argv[1:3]]; R=[tuple(map(int,z.split(','))) for z in sys.argv[3:]]; S=500
o=Image.new('RGB',(4*S,S*len(R)))
for j,c in enumerate(R):
    for i in range(4):
        m=A[i//2]; g=Image.new('RGBA',m.size,[(30,34,42,255),(236,232,224,255)][i%2]); g.alpha_composite(m); o.paste(g.convert('RGB').crop(c).resize((S,round(S*(c[3]-c[1])/(c[2]-c[0]))),Image.LANCZOS),(i*S,j*S))
o.save(L+'work/big/ab.png')
