#!/bin/bash
# enlarge.sh NAME[/VIEW] ... : make finished pictures 3000 x 3000 (VIEW is front if not given; taken from drawings/small/NAME-VIEW.png, else from reference/characters), hand each one over as drawings/big/NAME-VIEW.png
set -euo pipefail
R=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$R/../.." && pwd); LAB=${LAB:-$HOME/lab}; mkdir -p "$REPO/drawings/big"; export OMP_NUM_THREADS=$(nproc)
for q in "$@"; do n=${q%%/*}; v=${q#*/}; [ "$v" = "$q" ] && v=front; o=drawings/big/$n-$v.png
  [ -s "$REPO/$o" ] && { echo "already there: $o"; continue; }
  i="$REPO/drawings/small/$n-$v.png"; [ -s "$i" ] || i="$REPO/reference/characters/$n/$v.png"
  "$LAB/venv/bin/python" "$R/enlarge.py" "$LAB/models/RealESRGAN_x4plus.pth" "$i" "$LAB/out/big.png"
  cp "$LAB/out/big.png" "$REPO/$o"; "$R/hand_over.sh" "$n-$v" "$o"; done; echo "ALL_ENLARGED $*"
