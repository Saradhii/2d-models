"""Carry the edge colours outwards under the transparent part, so enlarging does not mix in black.
   bleed.py IN OUT_RGB OUT_ALPHA"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as nd
im=np.array(Image.open(sys.argv[1]).convert('RGBA')); a=im[...,3]
solid=a>=250
i=nd.distance_transform_edt(~solid,return_distances=False,return_indices=True)
rgb=im[...,:3][i[0],i[1]].copy()
half=(a>0)&~solid
rgb[solid]=im[...,:3][solid]
# half-clear pixels keep their own colour (pale hair tips); beyond them the nearest one is carried on
rgb[half]=im[...,:3][half]
any_=a>=40
j=nd.distance_transform_edt(~any_,return_distances=False,return_indices=True)
out=rgb[j[0],j[1]]
Image.fromarray(out).save(sys.argv[2]); Image.fromarray(a).save(sys.argv[3])
