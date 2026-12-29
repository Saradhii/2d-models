#!/bin/bash
# cloth_main.sh NAME-VIEW COLOUR [share] [boxes|not:boxes|polygons] : keep_cloth.py for a picture that is on main already: starts from main's version, leaves the places alone that were repaired by hand; before/after in work/cloth/NAME-VIEW.jpg
set -euo pipefail
L=/home/ubuntu/projects/2d-models-lab; q=$1; n=${q%-*}; v=${q##*-}; m=$L/repo/reference/characters/$n/$v.png; b=$L/work/cloth/main/$q.png; mkdir -p $L/work/cloth/main; [ -s $b ] || cp $m $b; cp $b $L/cloud_in/big/$q.tmp.png; mv $L/cloud_in/big/$q.tmp.png $L/cloud_in/big/$q.png
RAW=$L/raw_big/$q.png SHARP=${SHARP:-.55} GRAIN=${GRAIN:-.018} $L/venv/bin/python $L/scripts/keep_cloth.py "$@"
