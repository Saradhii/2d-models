#!/bin/bash
# to_big.sh NAME-VIEW ... : send finished small views to the enlarging machine (an older large version of the same view is taken away first)
set -euo pipefail
L=/home/ubuntu/projects/2d-models-lab; cd $L/work/cloud_wt; B=claude/cloud-drawings; git fetch -q origin $B 2>/dev/null; git merge -q --ff-only FETCH_HEAD || git rebase -q FETCH_HEAD
for q in "$@"; do n=${q%-*}; v=${q##*-}; cp $L/new/$n/$v.png drawings/small/$q.png; rm -f $L/cloud_in/big/$q.png
  git add drawings/small/$q.png; git diff --cached --quiet -- drawings/small/$q.png || { [ -e drawings/big/$q.png ] && git rm -q -f drawings/big/$q.png; true; }; done
git diff --cached --quiet && { echo "nothing new"; exit 0; }
git commit -q -m "Finished views ready for enlarging: $*" -m "Co-Authored-By: Claude Code <noreply@anthropic.com>"
for i in 1 2 3 4 5; do git push -q origin HEAD:$B 2>/dev/null && { echo "SENT $*"; exit 0; }; sleep $((i*3)); git fetch -q origin $B 2>/dev/null; git rebase -q FETCH_HEAD; done; echo "PUSH FAILED"; exit 1
