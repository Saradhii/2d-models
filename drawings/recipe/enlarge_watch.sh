#!/bin/bash
# enlarge_watch.sh : enlarge every new drawings/small/NAME-VIEW.png as soon as it is on the branch; ends when drawings/small/STOP exists
set -uo pipefail
R=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$R/../.." && pwd); cd "$REPO"; tries=""
while true; do
  git fetch -q origin claude/cloud-drawings && git rebase -q FETCH_HEAD || true
  for f in drawings/small/*.png; do b=$(basename "$f" .png); [ -s "drawings/big/$b.png" ] && continue
    [ "$(grep -o "<$b>" <<< "$tries" | wc -l)" -ge 3 ] && continue; tries="$tries<$b>"; echo "$(date +%H:%M) start $b"; "$R/enlarge.sh" "${b%-*}/${b##*-}" || echo "FAILED $b"; done
  [ -e drawings/small/STOP ] && { echo ALL_WATCHED; exit 0; }; sleep 40; done
