import sys
from PIL import Image
W=1300; a=[Image.open(p) for p in sys.argv[2:]]; a=[z.resize((W,round(z.height*W/z.width)),Image.LANCZOS) for z in a]; s=Image.new('RGB',(W,sum(z.height for z in a))); y=0
for z in a: s.paste(z,(0,y)); y+=z.height
s.save(sys.argv[1])
