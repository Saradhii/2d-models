#!/bin/bash
# big_all.sh NAME [noedge] : the usual last steps on the enlarged side, three_quarter and back view (keeps the untouched ones as work/big/NAME-VIEW_keep.png and always starts from them); then lists double outlines
L=/home/ubuntu/projects/2d-models-lab; P=$L/venv/bin/python; n=$1
for v in side three_quarter back; do q=$n-$v; [ -s $L/cloud_in/big/$q.png ] || { echo "MISSING $q"; exit 1; }; done
$P $L/scripts/check_big.py $n-side $n-three_quarter $n-back
for v in side three_quarter back; do q=$n-$v; k=$L/work/big/${q}_keep.png; [ -s $k ] && [ $k -nt $L/cloud_in/big/$q.png ] || { [ -s $k.used ] && [ $k.used -nt $k ] && cp $k $L/cloud_in/big/$q.png || cp $L/cloud_in/big/$q.png $k; }; cp $k $L/cloud_in/big/$q.png
  $P $L/scripts/big_fix.py $q holes 10 | cut -c1-160; [ "${2:-}" = noedge ] || $P $L/scripts/big_edge.py $q; $P $L/scripts/big_fix.py $q inner 100; touch $k.used; done
$P $L/scripts/rims.py $L/cloud_in/big/$n-side.png $L/cloud_in/big/$n-three_quarter.png $L/cloud_in/big/$n-back.png; $P $L/scripts/face_big.py $n
