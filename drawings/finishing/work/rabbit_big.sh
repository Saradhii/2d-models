#!/bin/bash
# rabbit: last steps on the large front
cd /home/ubuntu/projects/2d-models-lab; B=cloud_in/big; P=venv/bin/python
cp work/big/five/rabbit-front_raw.png $B/rabbit-front.tmp.png; mv $B/rabbit-front.tmp.png $B/rabbit-front.png
$P scripts/keep_cloth.py rabbit-front poly .12 "1235,1560 1290,1610 1380,1640 1500,1645 1620,1635 1720,1595 1775,1545 1780,1580 1740,1700 1690,1820 1675,1900 1668,2100 1662,2330 1290,2330 1330,2050 1348,1900 1335,1790 1290,1690"
$P scripts/keep_cloth.py rabbit-front plain 0.1 "1661,1008 1694,1008 1694,1040 1661,1040" "1722,1006 1764,1006 1764,1040 1722,1040" "1652,1055 1672,1055 1672,1110 1652,1110"
