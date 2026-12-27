#!/bin/bash
# enlarge_help.sh K N : a further enlarging machine beside enlarge_watch.sh. Takes the waiting drawings/small/*.png from the end of the alphabet, only every N-th one (K = 0 .. N-1) so that helpers do not do the same picture;
# looks for new ones every minute; ends when drawings/small/STOP exists. Needs setup_big.sh first. Do not run it while a drawing is running on the same machine.
set -uo pipefail
K=${1:-0}; N=${2:-1}; R=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$R/../.." && pwd); cd "$REPO"; tries=""
while true; do
  git fetch -q origin claude/cloud-drawings && git rebase -q FETCH_HEAD || true
  next=""; i=0
  for b in $(ls drawings/small | grep '\.png$' | sed 's/\.png$//' | sort -r); do
    [ -s "drawings/big/$b.png" ] && continue; h=$(( $(cksum <<< "$b" | cut -d' ' -f1) % N )); [ "$h" = "$K" ] || continue
    [ "$(grep -o "<$b>" <<< "$tries" | wc -l)" -ge 2 ] && continue; next=$b; break; done
  if [ -z "$next" ]; then [ -e drawings/small/STOP ] && { echo ALL_HELPED; exit 0; }; sleep 60; continue; fi
  tries="$tries<$next>"; echo "$(date +%H:%M) start $next"; "$R/enlarge.sh" "${next%-*}/${next##*-}" || echo "FAILED $next"
done
