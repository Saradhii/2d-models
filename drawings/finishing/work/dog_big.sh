#!/bin/bash
# dog: last steps on the large back
cd /home/ubuntu/projects/2d-models-lab; B=cloud_in/big; P=venv/bin/python
cp work/big/five/dog-back_raw.png $B/dog-back.tmp.png; mv $B/dog-back.tmp.png $B/dog-back.png
$P scripts/clear_gaps.py $B/dog-back.png min=165 1035,1825,1115,2030 1870,1825,1985,2100
