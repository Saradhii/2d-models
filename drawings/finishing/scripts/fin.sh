#!/bin/bash
# fin.sh NAME-VIEW : finish_view.sh with the repaired eyes (work/NAME-VIEW_eyes.png) if there are any, else with the drawing; then close-up and comparison sheets
cd /home/ubuntu/projects/2d-models-lab; q=$1; n=${q%-*}; v=${q##*-}; s=work/${q}_eyes.png; [ -s $s ] || s=${2:-cloud_in/$q.png}
scripts/finish_view.sh $n $v $s | grep -E 'hole|closed|moved' | cut -c1-260; venv/bin/python scripts/closeup.py new/$n/$v.png work/${q}_cu.png
