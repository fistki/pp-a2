#!/bin/zsh
# After all 5 train seeds have completed, run eval_deepcase_full.py for each
# and then aggregate via aggregate_5seed.py.
#
# Expects run dirs to be discoverable by glob in
# csgad_baseline/baselines/deepcase_adapter/artifacts/
#  - seed 42: run_seed42  (copied from old path)
#  - seeds 43-46: run_<timestamp>  (most recent per seed)
#
# Usage: ./eval_all_seeds.sh
#
# After this script: results/deepcase_full_v3_5seed_aggregate.json
set -euo pipefail
cd "$(dirname "$0")/../../.."
VENV=/path/to/repo/venv/bin/python
ART=csgad_baseline/baselines/deepcase_adapter/artifacts

# seed 42: pinned to run_seed42 (copied from initial run path)
declare -A RUN_DIR
RUN_DIR[42]="$ART/run_seed42"

# Each of seeds 43-46: pick the most recent run_<ts> dir produced after seed 42
# This relies on chronological run dir naming.
for s in 43 44 45 46; do
  # Find a run dir whose train_metrics.json reports config.seed == $s
  matches=()
  for d in $ART/run_*/; do
    [[ "$(basename $d)" == "run_seed42" ]] && continue
    cfg=$($VENV -c "import json; print(json.load(open('$d/train_metrics.json'))['config'].get('seed','?'))" 2>/dev/null || echo "?")
    if [[ "$cfg" == "$s" ]]; then
      matches+=("$d")
    fi
  done
  if [[ ${#matches} -eq 0 ]]; then
    echo "ERROR: no run dir for seed=$s under $ART"; exit 1
  fi
  # pick most recent
  RUN_DIR[$s]="${matches[-1]%/}"
done

echo "Resolved run directories:"
for s in 42 43 44 45 46; do echo "  seed=$s -> ${RUN_DIR[$s]}"; done

# Run per-seed eval (with raw dump so sanity script can verify shuffled-AUROC)
for s in 42 43 44 45 46; do
  echo "============================================================"
  echo "  EVAL seed=$s  $(date '+%H:%M:%S')"
  echo "============================================================"
  $VENV csgad_baseline/baselines/deepcase_adapter/eval_deepcase_full.py \
    --run-dir "${RUN_DIR[$s]}" \
    --out csgad_baseline/results/deepcase_full_v3_seed${s}.json \
    --dump-raw 2>&1 | tail -25
done

echo "============================================================"
echo "  AGGREGATE 5-seed  $(date '+%H:%M:%S')"
echo "============================================================"
$VENV csgad_baseline/baselines/deepcase_adapter/aggregate_5seed.py

echo "All done at $(date '+%H:%M:%S')"
