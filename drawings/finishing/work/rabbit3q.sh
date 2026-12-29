L=/home/ubuntu/projects/2d-models-lab; P=$L/venv/bin/python; B=$L/cloud_in/big; export SHARP=.6 GRAIN=.016
$P $L/scripts/match_tint.py rabbit three_quarter yellow 484,230,900,592 640,592,768,935 800,540,900,662 796,800,900,935 300,692,452,900 300,400,416,692 384,800,470,900
$P - <<'P'
import cv2,numpy as np,os
L='/home/ubuntu/projects/2d-models-lab/'; f=lambda p:cv2.imread(p,cv2.IMREAD_UNCHANGED).astype(np.float32); lab=lambda a:cv2.cvtColor(a[...,:3]/255,cv2.COLOR_BGR2Lab)
o,n=f(L+'work/rabbit3q_patchy.png'),f(L+'new/rabbit/three_quarter.png'); d=(lab(n)-lab(o)); d[o[...,3]<128]=0; d=cv2.resize(cv2.GaussianBlur(d,(0,0),.8),(3000,3000),interpolation=cv2.INTER_LINEAR); r=f(L+'work/big/five/rabbit-three_quarter_raw.png'); z=lab(r); z[...,1:]+=d[...,1:]; r[...,:3]=cv2.cvtColor(z,cv2.COLOR_Lab2BGR)*255; p=L+'cloud_in/big/rabbit-three_quarter.png'; cv2.imwrite(p+'.tmp.png',r.round().clip(0,255).astype(np.uint8)); os.replace(p+'.tmp.png',p)
P
$P $L/scripts/keep_cloth.py rabbit-three_quarter 98-128-50-255-12-210+6-34-6-90-115-255 .1 "1480,1490 1580,1560 1700,1590 1840,1580 1905,1500 1935,1600 1950,1770 1995,1994 2010,2270 1715,2300 1716,1860 1660,1736 1580,1613"
$P $L/scripts/big_fix.py rabbit-three_quarter erase "2006,1598 2027,1604 2040,1662 2025,1684 2014,1652 2006,1626"
$P $L/scripts/seal_edge.py $B/rabbit-three_quarter.png 700,1640,1130,2350 1880,560,2260,1660 1900,1640,2220,2450 700,700,1330,1640 1180,560,1900,760 1100,2300,2100,2880 | tail -1; $P $L/scripts/rims.py $B/rabbit-three_quarter.png
