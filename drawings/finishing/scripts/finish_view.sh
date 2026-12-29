#!/bin/bash
# finish_view.sh NAME VIEW SOURCE.png [MIDDLE X] : cut out side / back / three_quarter at the height of the finished front, feet on the same line
# the middle is the middle of the whole outline (like the first five), or the given x in drawing pixels
set -euo pipefail
cd /home/ubuntu/projects/2d-models-lab; n=$1; v=$2; src=$3
pgrep -x sd-cli > /dev/null && { echo "STOP: a drawing is running here, the cutout needs 7.6 GB of memory"; exit 1; }
h=$(venv/bin/python -c "
import numpy as np; from PIL import Image
im=Image.open('new/$n/front.png'); y=np.where((np.asarray(im)[...,3]>127).any(1))[0]; print((y.max()+1-y.min())*1200/im.height/10.52)")
flock work/cutout.lock venv/bin/python scripts/cutout.py "$src" work/$n-$v.cut.png "$h" ${4:-} 2>&1 | grep -v -i warn
venv/bin/python scripts/specks.py work/$n-$v.cut.png
venv/bin/python scripts/solid_eyes.py "$src" work/$n-$v.cut.png work/$n-${v}_eyes.json
venv/bin/python - "$n" "$v" "${4:-}" "$src" <<'PY'
import sys, numpy as np
from PIL import Image
n,v,mid=sys.argv[1:4]; im=Image.open(f"work/{n}-{v}.cut.png"); a=np.asarray(im)[...,3]>127; x=np.where(a.any(0))[0]; y=np.where(a.any(1))[0]
dx=0 if mid else round(600-(x.min()+x.max()+1)/2); o=Image.new("RGBA",im.size); o.paste(im,(dx,1140-(y.max()+1))); o.save(f"new/{n}/{v}.png"); import json; t=json.load(open(f"work/{n}-{v}.cut.png.json")); t["x"]=int(t["x"]+dx); t["y"]=int(t["y"]+1140-(y.max()+1)); t["src"]=sys.argv[4]; json.dump(t,open(f"work/{n}-{v}.place.json","w")); print(v,"moved sideways by",dx,"height",y.max()+1-y.min(),"width",x.max()+1-x.min())
PY
venv/bin/python scripts/close_gaps.py "$n-$v"
venv/bin/python - "$n" "$v" <<'PY'
import sys
from PIL import Image
n,v=sys.argv[1:3]; o=Image.open(f"new/{n}/{v}.png")
s=Image.new("RGB",(2400,1200))
for i,c in enumerate([(229,229,232),(30,40,35)]): b=Image.new("RGBA",o.size,c+(255,)); b.alpha_composite(o); s.paste(b.convert("RGB"),(1200*i,0))
s.save(f"work/{n}-{v}_check.png")
PY
