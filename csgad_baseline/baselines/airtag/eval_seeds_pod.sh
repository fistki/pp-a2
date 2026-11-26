#!/usr/bin/env bash
# E2: eval AIRTAG (5 seeds) on the CURRENT fair streams (v7 A/SC/FL + pay_struct PAY),
# self-consistent with checkpoint-130000. Run from /path/to/work/csgad_baseline.
# seed42 uses ocsvm/seed42_pod (self-consistent re-fit); 43-46 use ocsvm/seedNN.
set -u
cd /path/to/work
B=csgad_baseline/baselines/airtag/artifacts/bert_joonho2_ckpt130k/checkpoint-130000
R=csgad_baseline/results

eval_seed () {  # $1=seed  $2=ocsvm_dir_name
  local s="$1" od="$2"
  python3 csgad_baseline/eval_airtag_full_inject.py \
    --bert_ckpt "$B" --ocsvm_dir "csgad_baseline/baselines/airtag/artifacts/ocsvm/$od" \
    --scenarios data/synthesized_attacks_v7.json \
    --fairstreams "$R/fair_streams" --device cuda \
    --out "$R/e2_airtag_seed${s}_v7.json" \
    --out-aggregate "$R/e2_airtag_seed${s}_v7_aggregate.json" > "/path/to/work/e2_eval_seed${s}_v7.log" 2>&1
  echo "seed$s v7 eval exit=$?"
  python3 csgad_baseline/eval_airtag_full_inject.py \
    --bert_ckpt "$B" --ocsvm_dir "csgad_baseline/baselines/airtag/artifacts/ocsvm/$od" \
    --scenarios data/synthesized_attacks_pay_struct.json \
    --fairstreams "$R/fair_streams_pay_struct" --device cuda \
    --out "$R/e2_airtag_seed${s}_pay.json" \
    --out-aggregate "$R/e2_airtag_seed${s}_pay_aggregate.json" > "/path/to/work/e2_eval_seed${s}_pay.log" 2>&1
  echo "seed$s pay eval exit=$?"
}

S="${1:-42 43 44 45 46}"
for s in $S; do
  if [ "$s" = "42" ]; then od="seed42_pod"; else od="seed$s"; fi
  CUDA_VISIBLE_DEVICES=0 eval_seed "$s" "$od"
done
echo "ALL_EVALS_DONE $(date +%H:%M:%S)"
