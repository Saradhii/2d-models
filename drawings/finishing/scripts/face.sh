#!/bin/bash
# face.sh NAME X Y SIZE SEED : redraw a square around the face with prompts/set2/NAME_face.txt (about 25 minutes)
set -e; cd /home/ubuntu/projects/2d-models-lab
venv/bin/python -c "
from PIL import Image
Image.open('out/$1.png').convert('RGB').crop(($2,$3,$2+$4,$3+$4)).resize((576,576),Image.LANCZOS).save('refs/$1_face.png')"
date; scripts/draw.sh "$1_face" "prompts/set2/$1_face.txt" "$5" 576 576 "[\"refs/$1_face.png\"]"; date
