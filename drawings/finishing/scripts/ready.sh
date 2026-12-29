#!/bin/bash
# ready.sh NAME ... : waits until the large pictures of all three new views of one of these characters are there; prints its name
cd /home/ubuntu/projects/2d-models-lab
while true; do for n in "$@"; do ok=1; for v in side three_quarter back; do f=cloud_in/big/$n-$v.png; [ -s $f ] && [ $f -nt new/$n/$v.png ] || ok=0; done; [ $ok = 1 ] && { echo "READY TO SHIP: $n"; exit 0; }; done; sleep 20; done
