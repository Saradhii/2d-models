#!/bin/bash
# Builds the CPU image-model runner inside this folder only.
set -euo pipefail
L=/home/ubuntu/projects/2d-models-lab
cd "$L"
if [ ! -x venv/bin/pip ]; then
  python3 -m venv --without-pip venv
  curl -sSL https://bootstrap.pypa.io/get-pip.py -o work/get-pip.py
  venv/bin/python work/get-pip.py -q
fi
venv/bin/pip install -q "cmake<4" ninja pillow numpy scipy
[ -d sdcpp ] || git clone -q --depth 1 --recursive --shallow-submodules https://github.com/leejet/stable-diffusion.cpp sdcpp
git -C sdcpp log -1 --format='runner version %h %cd'
export PATH="$L/venv/bin:$PATH"
cmake -S sdcpp -B sdcpp/build -G Ninja -DCMAKE_BUILD_TYPE=Release -DSD_OPENSSL=OFF -DSD_WEBP=OFF -DSD_WEBM=OFF > work/cmake.log 2>&1 || { tail -30 work/cmake.log; exit 1; }
nice cmake --build sdcpp/build --config Release --target sd-cli > work/build.log 2>&1 || { tail -30 work/build.log; exit 1; }
ls -la sdcpp/build/bin
echo BUILD_DONE
