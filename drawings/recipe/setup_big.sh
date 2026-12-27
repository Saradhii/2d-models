#!/bin/bash
# setup_big.sh : prepare only the enlarging step in $LAB (a few minutes, safe to run again; draw.sh is not needed for it)
set -euo pipefail
LAB=${LAB:-$HOME/lab}; mkdir -p "$LAB"/{models,out,work}; cd "$LAB"; nproc; grep -m1 'model name' /proc/cpuinfo || true; free -g | sed -n 2p
[ -x venv/bin/python ] || python3 -m venv venv
venv/bin/pip install -q numpy pillow scipy
venv/bin/python -c 'import torch' 2>/dev/null || venv/bin/pip install -q torch --index-url https://download.pytorch.org/whl/cpu || venv/bin/pip install -q torch
venv/bin/python -c 'import torch; print("torch", torch.__version__, "cores", torch.get_num_threads())'
H=4fa0d38905f75ac06eb49a7951b426670021be3018265fd191d2125df9d682f1; F=models/RealESRGAN_x4plus.pth   # Real-ESRGAN by Xintao Wang, BSD 3-Clause
for i in 1 2 3 4 5; do echo "$H  $F" | sha256sum -c --status 2>/dev/null && break
  curl -fsSL --retry 5 --retry-all-errors -o $F https://huggingface.co/lllyasviel/Annotators/resolve/main/RealESRGAN_x4plus.pth || sleep 20; done
echo "$H  $F" | sha256sum -c && echo SETUP_BIG_DONE
