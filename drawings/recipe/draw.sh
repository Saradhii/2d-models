#!/bin/bash
# [W=896 H=1152] draw.sh NAME [SEED] : draw one front view and put it in drawings/raw/NAME.png
set -euo pipefail
R=$(cd "$(dirname "$0")" && pwd); LAB=${LAB:-$HOME/lab}; n=$1; seed=${2:-11}; T=$(nproc); cd "$LAB"; cp -n "$R"/refs/*.png refs/ 2>/dev/null || true
ref=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))[sys.argv[2]])" "$R/style.json" "$n"); s=$(date +%s); echo "$n: style $ref, seed $seed, $T cores"
sdcpp/build/bin/sd-cli -M dgl --script work/draw.dgl --dgl-arg "prompt=$(cat "$R/prompts/$n.txt")" --dgl-arg "seed=$seed" --dgl-arg "width=${W:-896}" --dgl-arg "height=${H:-1152}" \
  --dgl-arg "reference_paths=[\"$LAB/refs/$ref.png\"]" --dgl-arg "latent_path=$LAB/out/$n.npy" -t "$T" > "work/$n.log" 2>&1 || { echo "DRAW FAILED"; tail -15 "work/$n.log"; exit 1; }
echo "drawn in $(( $(date +%s)-s ))s"; tr '\r' '\n' < "work/$n.log" | grep 's/it' | tail -1 || true
sdcpp/build/bin/sd-cli -M dgl --script work/decode.dgl --dgl-arg "latent_path=$LAB/out/$n.npy" --dgl-arg "output_path=$LAB/out/$n.png" -t "$T" > "work/${n}_decode.log" 2>&1 || { echo "DECODE FAILED"; tail -15 "work/${n}_decode.log"; exit 1; }
mkdir -p "$R/../raw"; cp "out/$n.png" "$R/../raw/$n.png"; echo "PICTURE_DONE $n after $(( $(date +%s)-s ))s"
