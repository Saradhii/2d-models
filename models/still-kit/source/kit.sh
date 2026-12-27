#!/bin/bash
# kit.sh <character> <script in kit/> [args]
cd "$(dirname "$0")"; c=$1; s=$2; shift 2; PYTHONPATH=characters/$c:kit:pipeline:characters/rabbit CHARACTER=$c nice venv/bin/python kit/$s.py "$@"
