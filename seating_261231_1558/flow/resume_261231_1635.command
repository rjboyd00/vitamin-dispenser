#!/bin/zsh
set -e
cd "$(dirname "$0")"
../../drum_trials_261229_1637/.venv/bin/python -B services_261231_1635.py start
echo "Open http://127.0.0.1:8769/status for progress. Replays are on this Mac only."
