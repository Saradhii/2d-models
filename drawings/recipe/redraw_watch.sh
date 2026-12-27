#!/bin/bash
# redraw_watch.sh : draws every picture named in drawings/redraw/queue.txt (one name per line) that is not in drawings/raw/ yet, one after another; looks for new names every minute; ends when drawings/redraw/STOP exists on the branch
set -uo pipefail
R=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$R/../.." && pwd); cd "$REPO"; declare -A tries
while true; do
  git fetch -q origin claude/cloud-drawings && git rebase -q FETCH_HEAD || true
  next=""
  while read -r p; do [ -n "$p" ] || continue; [ -f "drawings/raw/$p.png" ] && continue; [ "${tries[$p]:-0}" -ge 2 ] && continue; next=$p; break; done < drawings/redraw/queue.txt
  if [ -z "$next" ]; then [ -f drawings/redraw/STOP ] && { echo ALL_REDRAWS_DONE; exit 0; }; sleep 60; continue; fi
  tries[$next]=$(( ${tries[$next]:-0} + 1 )); echo "$(date +%H:%M) start $next"
  "$R/draw.sh" "$next" && "$R/hand_over.sh" "$next" && echo "$(date +%H:%M) done $next" || echo "FAILED $next"
done
