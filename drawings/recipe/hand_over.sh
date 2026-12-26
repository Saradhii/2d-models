#!/bin/bash
# hand_over.sh NAME : commit drawings/raw/NAME.png and push it to claude/cloud-drawings (other machines push there too)
set -euo pipefail
cd "$(dirname "$0")/../.."; n=$1; B=claude/cloud-drawings
git add "drawings/raw/$n.png"; git diff --cached --quiet || git commit -q -m "Raw cloud drawing: $n" -m "Co-Authored-By: Claude Code <noreply@anthropic.com>"
for i in 1 2 3 4 5 6; do git fetch -q origin $B && git rebase -q FETCH_HEAD && git push -q origin HEAD:$B && { echo "HANDED_OVER $n"; exit 0; }; sleep $((i * 7)); done; echo "PUSH FAILED $n"; exit 1
