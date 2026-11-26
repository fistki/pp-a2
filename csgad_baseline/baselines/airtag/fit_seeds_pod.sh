#!/usr/bin/env bash
# E2: fit AIRTAG OCSVM for seeds 43-46 on the pod, 2-GPU parallel, self-consistent
# with checkpoint-130000 (same BERT for all seeds). Run from /path/to/work/csgad_baseline.
set -u
cd /path/to/work/csgad_baseline
B=/path/to/work/csgad_baseline/baselines/airtag/artifacts/bert_joonho2_ckpt130k/checkpoint-130000
OB=/path/to/work/csgad_baseline/baselines/airtag/artifacts/ocsvm

run () {  # $1=gpu  $2=seed
  CUDA_VISIBLE_DEVICES="$1" python3 -m baselines.airtag.fit_ocsvm \
    --bert_ckpt "$B" --seed "$2" --device cuda \
    --out_dir "$OB/seed$2" > "/path/to/work/e2_fit_seed$2.log" 2>&1
  echo "seed$2 fit exit=$? gpu=$1 $(date +%H:%M:%S)"
}

( run 1 43; run 1 45 ) &
( run 0 44; run 0 46 ) &
wait
echo "ALL_43_46_FITS_DONE $(date +%H:%M:%S)"
for s in 43 44 45 46; do
  echo "seed$s joblibs: $(ls $OB/seed$s/*.joblib 2>/dev/null | wc -l)"
done
