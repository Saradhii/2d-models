#!/bin/bash
# views.sh NAME ... : draw side, three-quarter and back view of every character, one after another, and hand over each picture as soon as it is drawn (safe to run again: finished pictures are skipped)
set -uo pipefail
R=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$R/../.." && pwd); cd "$REPO"; bad=""
for n in "$@"; do for v in side three_quarter back; do p=$n-$v
  git fetch -q origin claude/cloud-drawings && git rebase -q FETCH_HEAD || true
  [ -f "drawings/raw/$p.png" ] && git ls-files --error-unmatch "drawings/raw/$p.png" >/dev/null 2>&1 && { echo "already there: $p"; "$R/hand_over.sh" "$p" || true; continue; }
  echo "$(date +%H:%M) start $p"; { "$R/draw.sh" "$p" || "$R/draw.sh" "$p"; } && "$R/hand_over.sh" "$p" || { echo "FAILED $p"; bad="$bad $p"; }
done; done
echo "ALL_VIEWS_DONE failed:${bad:- none}"
