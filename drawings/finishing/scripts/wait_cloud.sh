#!/bin/bash
# wait_cloud.sh [FILE ...] : copy new pictures from the cloud branch to cloud_in/ (large ones to cloud_in/big/).
# Without names it stops at the first arrival; with names (lion-back2.png big/lion-front.png) it stops when all of them are there.
cd /home/ubuntu/projects/2d-models-lab; mkdir -p cloud_in/big; B=claude/cloud-drawings; all=""
while true; do
  git -C repo fetch -q origin $B 2>/dev/null; new=""
  for f in $(git -C repo ls-tree --name-only origin/$B drawings/raw/ drawings/big/ 2>/dev/null | grep '\.png$'); do n=$(basename $f); case $f in drawings/big/*) n=big/$n;; esac
    [ -e cloud_in/$n ] || { git -C repo show origin/$B:$f > cloud_in/$n.part && mv cloud_in/$n.part cloud_in/$n && new="$new $n"; }; done
  all="$all$new"; miss=0; for w in "$@"; do [ -s cloud_in/$w ] || miss=1; done
  if [ $# -gt 0 ]; then [ $miss = 0 ] && { date; echo "ALL THERE:$* (new:$all)"; exit 0; }; elif [ -n "$new" ]; then date; echo "ARRIVED:$new"; exit 0; fi; sleep 45; done
