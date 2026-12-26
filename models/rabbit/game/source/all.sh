#!/bin/bash
# everything for the rabbit, from drawings to file
cd "$(dirname "$0")"; set -e
[ "$1" = shape ] && ./run.sh characters/rabbit/build.py | tail -1
[ "$1" != export ] && ./run.sh characters/rabbit/colour.py
./run.sh characters/rabbit/export.py; nice node work/shots.mjs /out/rabbit/rabbit.glb views
for v in front side back; do echo $v; venv/bin/python repo/tools/compare.py rabbit $v look/w_$v.png --as-is --out look/check_$v.png | head -4 || true; done; ./run.sh work/sheet.py; echo ALL DONE
