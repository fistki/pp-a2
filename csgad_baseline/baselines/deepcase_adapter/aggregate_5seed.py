"""Aggregate 5-train-seed DeepCASE eval results into mean ± std summary.

Reads:
  csgad_baseline/results/deepcase_full_v3_seed{42..46}_aggregate.json
Writes:
  csgad_baseline/results/deepcase_full_v3_5seed_aggregate.json

Per-train-seed aggregate files come from
  eval_deepcase_full.py --out csgad_baseline/results/deepcase_full_v3_seed{S}.json
which writes ..._aggregate.json next to it.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path("/path/to/repo")
RESULTS = ROOT / "csgad_baseline" / "results"
SEEDS = [42, 43, 44, 45, 46]

# 2026-05-15: CS dimension removed; reorganized by design group.
DESIGN = {
    "SC-CapitalOne": "SC", "SC-LUCR3-Full": "SC", "SC-Pacu-Privesc": "SC",
    "SC-Codecov-Lambda": "SC", "SC-SCARLETEEL": "SC", "SC-LLMjacking": "SC",
    "SC-AMBERSQUID": "SC",
    "WR-RATE-1": "AX", "WR-COHORT-1": "AX", "WR-PAYLOAD-1": "AX",
    "FL-01": "FL", "FL-02": "FL", "FL-03": "FL", "FL-04": "FL", "FL-05": "FL",
}
SC_7 = sorted([s for s, c in DESIGN.items() if c == "SC"])
AX_3 = sorted([s for s, c in DESIGN.items() if c == "AX"])
FL_5 = sorted([s for s, c in DESIGN.items() if c == "FL"])
ALL_15 = SC_7 + AX_3 + FL_5


def main():
    per_seed = {}
    for s in SEEDS:
        p = RESULTS / f"deepcase_full_v3_seed{s}_aggregate.json"
        if not p.exists():
            raise FileNotFoundError(f"Missing {p}")
        per_seed[s] = json.loads(p.read_text())

    # Drop CS scenarios at aggregation boundary even if present in per-seed
    # JSONs (eval_deepcase_full.py is unaware of this policy).
    scen_ids_have = sorted(per_seed[SEEDS[0]].keys())
    missing = set(ALL_15) - set(scen_ids_have)
    if missing:
        print(f"WARNING: scenarios missing from aggregates: {missing}")
    scen_ids = [s for s in ALL_15 if s in scen_ids_have]

    metric_keys = ("auroc_mean", "auprc_mean", "tpr_at_001", "tpr_at_01")
    summary = {}
    for scen in scen_ids:
        target = per_seed[SEEDS[0]][scen]["target"]
        m = {"target": target, "design": DESIGN.get(scen, "?")}
        for k in metric_keys:
            vals = [per_seed[s][scen][k] for s in SEEDS]
            m[k] = {
                "mean": float(np.mean(vals)),
                "std": float(np.std(vals, ddof=0)),
                "values": [float(v) for v in vals],
            }
        summary[scen] = m

    groups = {"All-15": ALL_15, "SC": SC_7, "AX": AX_3, "FL": FL_5}
    group_rollup = {}
    for gname, gscen in groups.items():
        gscen_present = [sc for sc in gscen if sc in summary]
        rows = {}
        for k in metric_keys:
            per_seed_means = []
            for s in SEEDS:
                vs = [per_seed[s][sc][k] for sc in gscen_present]
                per_seed_means.append(np.mean(vs))
            rows[k] = {
                "train_seed_mean": float(np.mean(per_seed_means)),
                "train_seed_std": float(np.std(per_seed_means, ddof=0)),
                "per_train_seed": [float(v) for v in per_seed_means],
            }
        group_rollup[gname] = rows

    out = {
        "config": {
            "method": "deepcase",
            "venue": "IEEE S&P 2022",
            "train_seeds": SEEDS,
            "epochs": 10, "batch_size": 512, "lr": 1e-3,
            "T_ctx": 10, "hidden": 256,
            "input_view": "action_only",
            "scenarios": "synthesized_attacks_v3.json",
        },
        "per_scenario": summary,
        "groups": group_rollup,
    }
    out_path = RESULTS / "deepcase_full_v3_5seed_aggregate.json"
    out_path.write_text(json.dumps(out, indent=2))
    print(f"wrote {out_path}")

    # ---------------- Pretty print ----------------
    print("\n" + "=" * 90)
    print("DeepCASE 5-train-seed (eval-seed-averaged) headline ± std (across train seeds)")
    print("=" * 90)
    print(f"{'group':<10}  {'AUROC':>16}  {'AUPRC':>16}  {'TPR@0.1%':>16}  {'TPR@1%':>16}")
    print("-" * 90)
    for gname in ["All-15", "SC", "AX", "FL"]:
        r = group_rollup[gname]
        def fmt(k): return f"{r[k]['train_seed_mean']:.3f}±{r[k]['train_seed_std']:.3f}"
        print(f"{gname:<10}  {fmt('auroc_mean'):>16}  {fmt('auprc_mean'):>16}  "
              f"{fmt('tpr_at_001'):>16}  {fmt('tpr_at_01'):>16}")

    print("\nPer-scenario AUROC (mean±std across 5 train seeds):")
    print("-" * 90)
    print(f"{'scenario':<20}  {'design':<6}  {'AUROC':<14}  {'AUPRC':<14}  {'TPR@0.1%':<14}")
    print("-" * 90)
    for scen in scen_ids:
        s = summary[scen]
        a = s["auroc_mean"]; p = s["auprc_mean"]; t = s["tpr_at_001"]
        print(f"{scen:<20}  {s['design']:<6}  "
              f"{a['mean']:.3f}±{a['std']:.3f}  "
              f"{p['mean']:.3f}±{p['std']:.3f}  "
              f"{t['mean']:.3f}±{t['std']:.3f}")


if __name__ == "__main__":
    main()
