#!/bin/bash
# fox three-quarter: last steps on the large picture
cd /home/ubuntu/projects/2d-models-lab; B=cloud_in/big; P=venv/bin/python; q=fox-three_quarter
cp work/big/five/${q}_raw.png $B/$q.tmp.png; mv $B/$q.tmp.png $B/$q.png; export SHARP=.6 GRAIN=.018
$P scripts/keep_cloth.py $q rust .1 1200,1200,2100,2200
$P scripts/keep_cloth.py $q 8-32-12-125-90-255 .1 "1700,1370 1850,1350 1880,1500 1935,1700 1945,2080 1940,2150 1800,2150 1800,1700 1760,1480 1690,1420"
$P scripts/clear_gaps.py $B/$q.png min=70 1985,2010,2012,2115
$P scripts/big_fix.py $q erase "1257,1812 1276,1808 1278,1840 1274,1847 1262,1846" erase "2001,2022 2009,2022 2009,2034 2001,2034" erase "1932,1408 1950,1412 1962,1440 1950,1440 1934,1424"
$P scripts/seal_edge.py $B/$q.png 900,1505,1215,1770,17 1215,1740,1262,1858,13 1780,370,1830,420,11 1560,390,1602,440,11 1825,1190,1915,1285,13 2030,868,2095,975,11 2130,1085,2190,1160,13
$P scripts/keep_cloth.py $q 0-180-0-70-30-160 .1 "1535,2150 1922,2125 1922,2350 1890,2430 1890,2565 1670,2565 1665,2345 1590,2480 1590,2625 1365,2625 1365,2460 1410,2430 1415,2275 1500,2275 1520,2200"
$P scripts/big_fix.py $q erase "1658,2338 1674,2338 1680,2372 1652,2372"
$P scripts/rims.py $B/$q.png
