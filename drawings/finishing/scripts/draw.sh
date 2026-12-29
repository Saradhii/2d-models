#!/bin/bash
# draw.sh NAME PROMPT_FILE SEED WIDTH HEIGHT ["ref1.png","ref2.png"]
set -euo pipefail
cd /home/ubuntu/projects/2d-models-lab
s=$(date +%s)
nice sdcpp/build/bin/sd-cli -M dgl --script scripts/${SCRIPT:-draw_attnoff}.dgl --preview on --preview-path "out/$1_step%03d.png" \
  --dgl-arg "prompt=$(cat "$2")" --dgl-arg "seed=$3" --dgl-arg "width=$4" --dgl-arg "height=$5" --dgl-arg "reference_paths=${6:-[]}" \
  --dgl-arg "latent_path=out/$1.npy" -t 2 > "out/$1.log" 2>&1 || { echo "DRAW FAILED"; tail -15 "out/$1.log"; exit 1; }
echo "drawn in $(( $(date +%s)-s ))s"
nice sdcpp/build/bin/sd-cli -M dgl --script work/f0.dgl --dgl-arg latent_path="out/$1.npy" --dgl-arg output_path="out/$1.png" -t 2 > "out/$1_finish.log" 2>&1 || { echo "FINISH FAILED"; tail -15 "out/$1_finish.log"; exit 1; }
echo "finished out/$1.png after $(( $(date +%s)-s ))s"
