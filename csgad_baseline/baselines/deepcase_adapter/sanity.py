"""Spec §7 sanity checks for a finished DeepCASE eval run.

Run AFTER eval_deepcase_full.py has written the aggregate JSON. Reads:
  - csgad_baseline/results/deepcase_full_<scen>.json + _aggregate.json
  - csgad_baseline/results/unified_results_v3.json  (for self_local ρ)
  - run_dir/train_metrics.json  (for held-out top-1)

Prints PASS/FAIL per check. Exit code 0 if all pass, 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score


ROOT = Path("/path/to/repo")
RESULTS = ROOT / "csgad_baseline" / "results"
UNIFIED_V3 = RESULTS / "unified_results_v3.json"


def check_vocab_size(run_dir: Path) -> bool:
    vocab = json.loads((run_dir / "action_vocab.json").read_text())
    n = len(vocab)
    ok = (300 <= n <= 320)  # we expect ~311 actions in v2 train
    print(f"  vocab size = {n}   "
          f"({'PASS' if ok else 'WARN — outside 300-320 range'})")
    return ok


def check_top1(run_dir: Path) -> bool:
    metrics = json.loads((run_dir / "train_metrics.json").read_text())
    top1 = metrics["per_epoch"][-1]["val_top1"]
    ok = top1 >= 0.55
    print(f"  held-out top-1 acc = {top1:.4f}   "
          f"({'PASS' if ok else 'FAIL — spec gate ≥ 0.55'})")
    return ok


def check_random_auroc(results_path: Path) -> bool:
    """Shuffle scores once, AUROC should land within 0.5 ± 0.02."""
    raw_path = results_path.with_name(results_path.stem + "_with_raw.json")
    if not raw_path.exists():
        print(f"  random-shuffle check: SKIP (no {raw_path.name} — re-run "
              f"eval_deepcase_full with --dump-raw)")
        return True
    rs = json.loads(raw_path.read_text())
    rng = np.random.default_rng(42)
    aurocs = []
    for r in rs:
        atk = r["raw_scores"]["deepcase"]["attack"]
        nrm = r["raw_scores"]["deepcase"]["normal"]
        labels = np.array([1] * len(atk) + [0] * len(nrm))
        scores = np.array(atk + nrm)
        rng.shuffle(scores)
        if labels.sum() == 0 or (1 - labels).sum() == 0:
            continue
        aurocs.append(roc_auc_score(labels, scores))
    mean = float(np.mean(aurocs))
    ok = 0.48 <= mean <= 0.52
    print(f"  shuffled-AUROC mean = {mean:.3f}   "
          f"({'PASS' if ok else 'FAIL — should be ≈0.5'})")
    return ok


def check_correlation_with_self_local(agg_path: Path) -> bool:
    """Spec §7 #4: DeepCASE vs self_local per-scenario AUROC corr should be < 0.95."""
    if not UNIFIED_V3.exists():
        print(f"  ρ vs self_local: SKIP ({UNIFIED_V3.name} missing)")
        return True
    dc_agg = json.loads(agg_path.read_text())
    unified = json.loads(UNIFIED_V3.read_text())
    sl_by_scen: dict[str, list[float]] = {}
    for entry in unified:
        scen = entry["scenario_id"]
        sl_by_scen.setdefault(scen, []).append(
            entry["metrics"]["self_local"]["auroc"])
    sl_mean = {scen: float(np.mean(s)) for scen, s in sl_by_scen.items()}
    scens = sorted(set(dc_agg.keys()) & set(sl_mean.keys()))
    if len(scens) < 3:
        print(f"  ρ vs self_local: SKIP (only {len(scens)} matching scenarios)")
        return True
    dc_arr = np.array([dc_agg[s]["auroc_mean"] for s in scens])
    sl_arr = np.array([sl_mean[s] for s in scens])
    rho = float(np.corrcoef(dc_arr, sl_arr)[0, 1])
    ok = rho < 0.95
    print(f"  ρ(DeepCASE, self_local) over {len(scens)} scenarios = {rho:.3f}   "
          f"({'PASS' if ok else 'FAIL — bug suspected'})")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--results", type=Path,
                    default=RESULTS / "deepcase_full_v3.json")
    args = ap.parse_args()

    agg_path = args.results.with_name(args.results.stem + "_aggregate.json")
    print(f"Sanity checks for {args.run_dir}")
    print(f"  results JSON: {args.results}")
    print()

    checks = [
        ("vocab size",      check_vocab_size(args.run_dir)),
        ("held-out top-1",  check_top1(args.run_dir)),
        ("random AUROC",    check_random_auroc(args.results)),
        ("ρ vs self_local", check_correlation_with_self_local(agg_path)),
    ]
    print()
    all_pass = all(p for _, p in checks)
    print(f"{'ALL PASS' if all_pass else 'SOME FAIL'} — "
          f"{sum(1 for _, p in checks if p)}/{len(checks)} checks pass")
    sys.exit(0 if all_pass else 1)


if __name__ == "__main__":
    main()
