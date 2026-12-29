#!/bin/bash
# bison: last steps on the large front, side and back, from the untouched copies
cd /home/ubuntu/projects/2d-models-lab; B=cloud_in/big; P=venv/bin/python
for v in front side back; do cp work/big/five/bison-${v}_raw.png $B/bison-$v.png; $P scripts/keep_cloth.py bison-$v green; done
$P scripts/defringe.py $B/bison-side.png 60 560,340,1045,1262 1045,340,1365,700 1490,340,2300,480 1570,480,2300,640 1960,640,2200,830 1990,1490,2200,1720 330,1850,815,2440 815,2290,900,2440
$P scripts/defringe.py $B/bison-back.png 60 1150,340,1880,640 740,900,1000,1170 2000,900,2300,1170
$P scripts/defringe.py $B/bison-front.png 60 1090,340,1890,600
$P scripts/defringe.py $B/bison-front.png 60 900,1000,1090,1340 2000,1000,2190,1340
$P scripts/clear_gaps.py $B/bison-back.png 2108,2160,2158,2262 832,2160,876,2272 846,2096,862,2112
