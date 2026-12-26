#!/bin/bash
# run one of my own scripts with the right search path, gently
cd "$(dirname "$0")"; PYTHONPATH=pipeline:characters/rabbit:work nice venv/bin/python "$@"
