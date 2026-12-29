#!/bin/bash
# FLUX.2 klein 4B (Apache 2.0), its text reader Qwen3 4B, and its picture decoder.
set -euo pipefail
cd /home/ubuntu/projects/2d-models-lab/models
get() { [ -s "$2" ] || { curl -fsSL --retry 5 -C - -o "$2.part" "https://huggingface.co/$1" && mv "$2.part" "$2"; }; ls -la "$2"; sha256sum "$2"; }
get Comfy-Org/flux2-klein-4B/resolve/main/split_files/vae/flux2-vae.safetensors flux2-vae.safetensors
get unsloth/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf Qwen3-4B-Q4_K_M.gguf
get leejet/FLUX.2-klein-4B-GGUF/resolve/main/flux-2-klein-4b-Q8_0.gguf flux-2-klein-4b-Q8_0.gguf
echo MODELS_DONE
