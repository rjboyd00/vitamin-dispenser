#!/bin/zsh
set -e
cd "$(dirname "$0")"
../../drum_trials_261229_1637/.venv/bin/python -B services_261231_1635.py stop batch
echo "The batch has stopped. Saved blocks are intact. Use the resume command to continue."
