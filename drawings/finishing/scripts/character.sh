#!/bin/bash
# character.sh NAME [SEED] : draw one front view from the cast list (about 1 hour)
cd /home/ubuntu/projects/2d-models-lab
n=$1; seed=${2:-11}; ref=$(venv/bin/python -c "import json;print(json.load(open('prompts/set2/cast.json'))['$n']['ref'])")
date; scripts/draw.sh "$n" "prompts/set2/$n.txt" "$seed" 896 1152 "[\"refs/style/$ref.png\"]"; r=$?; date; exit $r
