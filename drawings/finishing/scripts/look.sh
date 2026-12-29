#!/bin/bash
# look.sh NAME : redo the look-over pictures from new/NAME/front.png after late fixes (work/NAME_check.png, work/NAME_face.png)
cd /home/ubuntu/projects/2d-models-lab; venv/bin/python - "$1" <<'P'
import sys, cv2, numpy as np
n=sys.argv[1]; a=cv2.imread(f'new/{n}/front.png',-1); al=a[...,3:]/255.; o=[(a[...,:3]*al+np.array(c)*(1-al)).astype(np.uint8) for c in ((232,229,229),(34,40,32))]
cv2.imwrite(f'work/{n}_check.png',np.hstack([q[60:1180,60:1140] for q in o])); y=np.where((a[...,3]>127).any(1))[0]; t=y.min(); h=y.max()-t; s=int(h*.5)
cv2.imwrite(f'work/{n}_face.png',np.hstack([cv2.resize(q[t:t+s,600-s//2:600+s//2],(950,950),interpolation=cv2.INTER_CUBIC) for q in o]))
P
