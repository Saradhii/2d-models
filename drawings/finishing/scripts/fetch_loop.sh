#!/bin/bash
# fetch_loop.sh : keeps copying new pictures from the cloud branch (raw and big) until it is stopped; work/fetch.log says when each arrived
while true; do timeout 600 /home/ubuntu/projects/2d-models-lab/scripts/wait_cloud.sh; sleep 5; done
