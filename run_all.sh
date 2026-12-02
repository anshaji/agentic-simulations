#!/usr/bin/env bash
# Reproduce every result in results/ from the public KLPS files.
# Usage: bash run_all.sh [--with-agents]
#   Without --with-agents: rebuilds the panel, baselines, theory model, ML and the real
#   deworming effects (no API calls), and rescores any agent outputs found in data/raw/.
#   With --with-agents: also calls the Claude API (needs ANTHROPIC_API_KEY; about $60 in total).
# KLPS data location: set KLPS_DIR (default ~/Desktop/KLPS/KLPS-public-datasets).
set -euo pipefail
cd "$(dirname "$0")"
PY=".venv/bin/python -I"
$PY src/build_panel.py
$PY src/baselines.py > /dev/null
$PY src/theory_and_ml.py > /dev/null
$PY src/deworm_taskB.py --real > /dev/null
for M in claude-opus-5-5 claude-sonnet-5-5; do
  if [[ "${1:-}" == "--with-agents" ]]; then
    $PY src/agents_taskA.py --model "$M" --n 1000 --kinds demo,full,theory --workers 12
    $PY src/deworm_taskB.py --model "$M" --n 600 --workers 12
  fi
  if [[ -f "data/raw/taskA_$M.jsonl" ]]; then $PY src/score_taskA.py "$M" > /dev/null; fi
  if [[ -f "data/raw/taskB_$M.jsonl" ]]; then $PY src/deworm_taskB.py --score --model "$M" > /dev/null; fi
done
echo "Done. See results/."
