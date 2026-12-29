import os; os.chdir('/home/ubuntu/projects/2d-models-lab')
# face_big.py NAME : full-size zooms of a character's faces (side and three-quarter: right half of the head on dark and light) -> work/big/face.png
import sys
from PIL import Image
n=sys.argv[1]; S=Image.new('RGB',(2000,2000))
for r,v in enumerate(('side','three_quarter')):
    im=Image.open(f'cloud_in/big/{n}-{v}.png').convert('RGBA'); b=im.getbbox(); a=im.getchannel('A').crop((0,b[1],3000,b[1]+int((b[3]-b[1])*.42))); hb=a.point(lambda q:255 if q>128 else 0).getbbox(); x1=hb[2]+30; y0=b[1]+int((b[3]-b[1])*(float(sys.argv[2]) if len(sys.argv)>2 else .08))
    c=im.crop((x1-1000,y0,x1,y0+1000))
    for k,col in enumerate(((30,32,40,255),(236,232,224,255))):
        bg=Image.new('RGBA',c.size,col); bg.alpha_composite(c); S.paste(bg.convert('RGB'),(k*1000,r*1000))
S.save('work/big/face.png')
