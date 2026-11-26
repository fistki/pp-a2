#!/bin/sh
# Recompute every result of the paper that can be recomputed from the released data. CPU only, no GPU.
# usage: sh ambit/reproduce.sh            (after tools/fetch_data.sh; see ambit/README.md for the running time)
# Each step writes its log to ambit/logs/<step>.log and its result under ambit/results/.
# See ambit/README.md for which table or figure each step feeds.
set -u
cd "$(dirname "$0")" || exit 1
PY=${PYTHON:-python3}
mkdir -p logs
fail=0
run() { name=$1; shift; printf '%-18s ' "$name"; if "$@" > "logs/$name.log" 2>&1; then echo ok; else echo "FAILED (see ambit/logs/$name.log)"; fail=1; fi; }

run prepare          $PY prepare.py

# Section IV, characterisation of the trace
run novel_rate       $PY novel_rate.py results/novel/novel_rate.json
run fig_data         $PY fig_data.py results/figdata
run exposure_exact   $PY exposure_exact.py results/change/exposure_exact.json
run exposure_sweep   $PY exposure_sweep.py results/change/exposure_sweep.json
run incidents_raw    $PY incidents_raw_exact.py results/change/incidents_raw_exact.json
run first_time       $PY first_time_events.py app-platform-role results/change/first_time_app-platform-role.json
run cohort_scan      $PY cohort_explore.py scan
run cohort_report    $PY cohort_explore.py report results/cohort_explore/report.json

# RQ1, fixed boundary at equal alert budgets
run ladder_dump      $PY ladder_dump.py results/ladder/dump_run.json
run budget_table     $PY aggregate_budget.py results/cont results/wr_table results/ladder
run first_event      $PY first_event.py results/cont results/wr_table results/ladder
run firstseen_rules  $PY firstseen_rules.py results/ladder

# RQ2, RQ4 and RQ5, online operation
run online4          $PY ladder_online4.py results/ladder/online4.json
run online5          $PY ladder_online5.py results/ladder/online5_raw.json results/ladder/online4.json
run online5_windows  $PY online5_windows.py results/ladder/online5_raw.json public_names.json results/ladder

# RQ3, one module changed at a time
run ablate           $PY ladder_ablate.py results/ladder/ablate.json
run ablate_table     $PY ablate_table.py results/ladder/ablate.json results/ladder/online4.json results/ladder/ablate_common

# supplement: the foreign-target set matched on service, alert handling variants, earlier measurements
run online6          $PY ladder_online6.py results/ladder/online6_raw.json results/ladder/online4.json results/ladder/ablate.json
run online6_overlap  $PY ladder_online6_overlap.py results/ladder/online6_overlap_raw.json
run online6_table    $PY online6_table.py results/ladder/online6_raw.json results/ladder/online4.json results/ladder/ablate.json results/ladder/online6 results/ladder/online6_overlap_raw.json
run online2          $PY ladder_online2.py results/ladder/online2.json
run online3          $PY ladder_online3.py results/ladder/online3.json
run ladder           $PY ladder.py results/ladder/ladder.json
run ladder_u         $PY ladder_u.py results/ladder/ladder_u.json

# Section V-B and Figure 5, slot counts of one action
run slot_counts      $PY slot_counts.py app-platform-role ListTagsForResource results/ladder/slot_counts.json

# Section VII, limits
run excess_floor     $PY excess_floor.py results/floor/floor.json

# Section V-F, cost. Timings depend on the machine, so run it alone.
run cost_probe       $PY cost_probe.py results/ladder/cost.json

# figures (needs matplotlib); written to ambit/figures/out/
for f in fig_growth_volume fig_slot_openness fig_scenario_heatmap make_budget_curve make_ablate fig_perm_gap fig_legit_crossings fig_online_trace fig_detection_floor; do
  run "$f" $PY figures/$f.py
done

# the numbers of the paper, read from the results above. The script ends with status 1 when a number differs
# from the printed one, which is a finding and not a failed step, so it is not counted as a failure here.
$PY paper_numbers.py > logs/paper_numbers.log 2>&1
printf '%-18s %s\n' paper_numbers "$(grep -E '^[0-9]+ numbers' logs/paper_numbers.log || echo 'did not finish (see ambit/logs/paper_numbers.log)')"

# the result files next to those of our own run on the released data (expected/). A difference is reported here and,
# like a number that differs, is not counted as a failed step.
$PY check_expected.py > logs/check_expected.log 2>&1
printf '%-18s %s\n' check_expected "$(tail -n 1 logs/check_expected.log)"
[ $fail -eq 0 ] && echo "all steps finished; see ambit/logs/paper_numbers.log and ambit/logs/check_expected.log" || echo "some steps failed"
exit $fail
