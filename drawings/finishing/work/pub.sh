#!/bin/bash
# pub.sh NAME "Title" "Text" : take the four views from cloud_in/big into the repo, run the checker, ship only if it finds nothing (FORCE=1 = ship anyway, after looking at the complaint)
set -uo pipefail
cd /home/ubuntu/projects/2d-models-lab; venv/bin/python scripts/publish.py --take $1 >/dev/null 2>&1 || { echo "publish failed"; exit 1; }
o=$(cd repo; ../venv/bin/python tools/check_drawings.py reference/characters/$1 2>&1); if ! grep -q '^Ready' <<<"$o"; then grep -E '^FIX' <<<"$o"; [ "${FORCE:-}" = 1 ] || { echo "NOT shipped"; exit 1; }; fi
scripts/ship.sh "$2" "$3" 2>&1 | grep -v -E '^hint|^  |^remote|^WARNING' | tail -1
