#!/bin/bash
# setup.sh : build the drawing program and fetch the model files into $LAB (about 15 minutes, safe to run again)
set -euo pipefail
R=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$R/../.." && pwd); LAB=${LAB:-$HOME/lab}; mkdir -p "$LAB"/{models,out,refs,work}; cd "$LAB"
nproc; grep -m1 'model name' /proc/cpuinfo || true; free -g | sed -n 2p; df -h "$LAB" | tail -1
get() { # path on huggingface, file name, sha256
  for i in 1 2 3 4 5 6; do echo "$3  models/$2" | sha256sum -c --status 2>/dev/null && { echo "model ok: $2"; return 0; }
    curl -fsSL --retry 5 --retry-all-errors --retry-delay 20 -C - -o "models/$2" "https://huggingface.co/$1" || { echo "download try $i failed: $2"; sleep 30; }; done
  echo "MODEL FAILED: $2"; return 1; }
( get Comfy-Org/flux2-klein-4B/resolve/main/split_files/vae/flux2-vae.safetensors flux2-vae.safetensors 868fe7b343cc8f3a19dbcfcafbc3d5f888802be3f89bd81b65b3621a066ce8f3
  get unsloth/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf Qwen3-4B-Q4_K_M.gguf f6f851777709861056efcdad3af01da38b31223a3ba26e61a4f8bf3a2195813a
  get leejet/FLUX.2-klein-4B-GGUF/resolve/main/flux-2-klein-4b-Q8_0.gguf flux-2-klein-4b-Q8_0.gguf 0bba6951258ec8f92d51114a8fa13e66828297bfff58a738f52729b3ef66fa28 ) > work/models.log 2>&1 & dl=$!
[ -x venv/bin/python ] || python3 -m venv venv
venv/bin/pip install -q "cmake<4" ninja pillow numpy; export PATH="$LAB/venv/bin:$PATH"
C=0a45f1ec4c4dde81ac8fe1b231bed42756498649
[ -d sdcpp/.git ] || { git init -q sdcpp; git -C sdcpp remote add origin https://github.com/leejet/stable-diffusion.cpp; }
[ "$(git -C sdcpp rev-parse HEAD 2>/dev/null || true)" = $C ] || { git -C sdcpp fetch -q --depth 1 origin $C; git -C sdcpp checkout -q FETCH_HEAD; }
git -C sdcpp submodule update -q --init --depth 1 ggml
[ -x sdcpp/build/bin/sd-cli ] || { cmake -S sdcpp -B sdcpp/build -G Ninja -DCMAKE_BUILD_TYPE=Release -DSD_OPENSSL=OFF -DSD_WEBP=OFF -DSD_WEBM=OFF -DSD_SERVER_BUILD_FRONTEND=OFF -DGGML_LLAMAFILE=ON > work/cmake.log 2>&1 || { tail -30 work/cmake.log; exit 1; }
  cmake --build sdcpp/build --target sd-cli > work/build.log 2>&1 || { tail -30 work/build.log; exit 1; }; }
python - "$REPO" "$LAB" <<'PY'
import sys, zipfile, io, hashlib
from PIL import Image
repo, lab = sys.argv[1:]; z = zipfile.ZipFile(repo + "/models-pack.zip")
for n, p, h in (("rabbit", "1-rabbit", "2fc204617e950a1b94235278f6764d924095a9b5d85519ebde1a10073f052f9c"), ("sloth", "5-sloth", "6254585e25f099e18c97a7dfe05c62fa733d498b4207cb63b29c0d566fe6f717")):
    b = z.read(f"models-pack/{p}/{n}-front.png"); assert hashlib.sha256(b).hexdigest() == h
    Image.open(io.BytesIO(b)).convert("RGB").resize((400, 512), Image.LANCZOS).save(f"{lab}/refs/{n}.png")
print("style pictures ok")
PY
wait $dl || { cat work/models.log; exit 1; }; cat work/models.log
for f in draw decode; do sed "s#@LAB@#$LAB#g" "$R/$f.dgl" > "work/$f.dgl"; done; echo SETUP_DONE
