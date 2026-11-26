#!/bin/zsh
# Train DeepCASE ContextBuilder with multiple train seeds, in series.
#
# Usage:
#   ./run_multi_seed.sh [seed1 seed2 ...]      # default: 43 44 45 46 (assumes 42 already done)
#
# Seed 42 is expected to have been trained separately and used as the pilot;
# this script trains the remaining seeds sequentially so they don't contend
# for MPS. Each run takes ~25–30 min on an M4 Pro.
set -euo pipefail

cd "$(dirname "$0")/../../.."
VENV_PY=/path/to/repo/venv/bin/python

SEEDS=("${@:-43 44 45 46}")

for s in $SEEDS; do
  echo "============================================================"
  echo "  TRAIN seed=$s  $(date '+%H:%M:%S')"
  echo "============================================================"
  $VENV_PY csgad_baseline/baselines/deepcase_adapter/train.py \
    --epochs 10 --batch-size 512 --lr 1e-3 --seed $s \
    2>&1 | tee csgad_baseline/baselines/deepcase_adapter/artifacts/train_seed${s}.log
done

echo "All seeds done at $(date '+%H:%M:%S')"
