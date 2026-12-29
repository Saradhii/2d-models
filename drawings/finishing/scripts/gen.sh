#!/bin/bash
# gen.sh OUT.png PROMPT_FILE SEED WIDTH HEIGHT [reference.png ...]
set -euo pipefail
L=/home/ubuntu/projects/2d-models-lab
out=$1; prompt=$2; seed=$3; w=$4; h=$5; shift 5
refs=(); for r in "$@"; do refs+=(-r "$r"); done
s=$(date +%s)
nice "$L/sdcpp/build/bin/sd-cli" \
  --diffusion-model "$L/models/flux-2-klein-4b-Q8_0.gguf" \
  --vae "$L/models/flux2-vae.safetensors" \
  --llm "$L/models/Qwen3-4B-Q4_K_M.gguf" \
  -p "$(cat "$prompt")" --cfg-scale 1.0 --steps "${STEPS:-4}" --sampling-method euler \
  -W "$w" -H "$h" -s "$seed" -t 2 --diffusion-fa ${EXTRA:-} "${refs[@]}" --preview proj --preview-interval 1 --preview-path "${out%.png}_step%03d.png" -o "$out" > "${out%.png}.log" 2>&1 || { echo "FAILED $out"; tail -15 "${out%.png}.log"; exit 1; }
echo "done $out in $(( $(date +%s) - s ))s"
