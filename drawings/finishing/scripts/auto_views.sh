#!/bin/bash
# auto_views.sh : cut out every new cloud view as soon as it is there, make close-up and comparison sheet (work/NAME-VIEW_cu.png, work/NAME-views_raw.png)
cd /home/ubuntu/projects/2d-models-lab; touch work/auto_done.txt
while true; do for f in cloud_in/*-side.png cloud_in/*-three_quarter.png cloud_in/*-back.png; do b=$(basename $f .png); case $b in lion-*) continue;; esac
  grep -qx "$b" work/auto_done.txt && continue; v=${b##*-}; n=${b%-*}; echo "== $b"
  mkdir -p new/$n; scripts/finish_view.sh $n $v $f 2>&1 | tail -6; venv/bin/python scripts/closeup.py new/$n/$v.png work/${b}_cu.png; venv/bin/python scripts/side_by_side.py $n; echo $b >> work/auto_done.txt
done; sleep 20; done
