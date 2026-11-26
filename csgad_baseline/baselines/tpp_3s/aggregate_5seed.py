"""Aggregate 5-train-seed TPP-3S eval into mean ± std summary.

Mirrors csgad_baseline/baselines/deepcase_adapter/aggregate_5seed.py with
two important differences:
  1. TPP-3S reports two scoring variants per spec §2.3:
       - tpp_3s_full   (alpha=0.5, headline; fields auroc_mean/auprc_mean)
       - tpp_3s_nll    (alpha=0.0; fields auroc_mean_nll/auprc_mean_nll)
     Both are emitted into the rollup.
  2. CS-{01,02} are dropped at aggregation time (2026-05-15 v2 framework
     change — saturated 1.0 for every learned method).

Reads:
  csgad_baseline/results/tpp3s_full_v3_seed{42..46}_aggregate.json
Writes:
  csgad_baseline/results/tpp3s_full_v3_5seed_aggregate.json
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path("/path/to/repo")
RESULTS = ROOT / "csgad_baseline" / "results"
SEEDS = [42, 43, 44, 45, 46]

# Mirrors the DESIGN map of deepcase aggregate_5seed.py.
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

# (display_name, headline_field_in_seed_agg, sibling_full_or_nll_label)
# All per-seed _aggregate.json entries carry both:
#   auroc_mean / auprc_mean / tpr_at_001 / tpr_at_01  ← tpp_3s_full (headline)
#   auroc_mean_nll / auprc_mean_nll                  ← tpp_3s_nll  (sibling)
# To keep AUPRC + TPR available for nll variant too, we'd need the eval
# driver to record those. Per spec the headline pair is AUROC; AUPRC/TPR
# matter mostly for the headline variant. We report nll-AUROC and nll-AUPRC
# only.
VARIANT_FIELDS = {
    "tpp_3s_full": {
        "auroc": "auroc_mean", "auprc": "auprc_mean",
        "tpr_at_001": "tpr_at_001", "tpr_at_01": "tpr_at_01",
    },
    "tpp_3s_nll":  {
        "auroc": "auroc_mean_nll", "auprc": "auprc_mean_nll",
    },
}


def _rollup_one_variant(per_seed: dict, scen_ids: list[str],
                        field_map: dict[str, str]) -> dict:
    """Compute mean±std (across train seeds) of per-seed scenario aggregates
    for one variant. Each per-seed value is itself an eval-seed mean (from
    eval_tpp3s_full.py)."""
    summary = {}
    for scen in scen_ids:
        target = per_seed[SEEDS[0]][scen]["target"]
        m = {"target": target, "design": DESIGN.get(scen, "?")}
        for metric_key, field in field_map.items():
            vals = [per_seed[s][scen][field] for s in SEEDS]
            m[metric_key] = {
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
        for metric_key, field in field_map.items():
            per_seed_means = []
            for s in SEEDS:
                vs = [per_seed[s][sc][field] for sc in gscen_present]
                per_seed_means.append(np.mean(vs))
            rows[metric_key] = {
                "train_seed_mean": float(np.mean(per_seed_means)),
                "train_seed_std": float(np.std(per_seed_means, ddof=0)),
                "per_train_seed": [float(v) for v in per_seed_means],
            }
        group_rollup[gname] = rows
    return {"per_scenario": summary, "groups": group_rollup}


def main():
    per_seed = {}
    for s in SEEDS:
        p = RESULTS / f"tpp3s_full_v3_seed{s}_aggregate.json"
        if not p.exists():
            raise FileNotFoundError(f"Missing {p}")
        per_seed[s] = json.loads(p.read_text())

    scen_ids_have = sorted(per_seed[SEEDS[0]].keys())
    missing = set(ALL_15) - set(scen_ids_have)
    if missing:
        print(f"WARNING: scenarios missing from aggregates: {missing}")
    scen_ids = [s for s in ALL_15 if s in scen_ids_have]

    out = {
        "config": {
            "method": "tpp_3s",
            "venue": "NeurIPS 2021 (Shchur — anomaly_tpp upstream)",
            "train_seeds": SEEDS,
            "context_size": 64,
            "mark_embedding_size": 32,
            "num_components": 16,
            "max_seq_len": 1024,
            "epochs": 50,
            "min_events_for_per_nhi": 1000,
            "global_fallback_for_cold_start": True,
            "scenarios": "synthesized_attacks_v3.json",
            "scoring_variants": {
                "tpp_3s_nll":  "alpha=0 (Shchur-NLL, per-event NLL only)",
                "tpp_3s_full": "alpha=0.5 (Shchur-3S, z(NLL) + 0.5·z(|s-2|))",
            },
        },
    }
    for variant, field_map in VARIANT_FIELDS.items():
        out[variant] = _rollup_one_variant(per_seed, scen_ids, field_map)

    out_path = RESULTS / "tpp3s_full_v3_5seed_aggregate.json"
    out_path.write_text(json.dumps(out, indent=2))
    print(f"wrote {out_path}")

    # ---------------- Pretty print ----------------
    for variant in ["tpp_3s_full", "tpp_3s_nll"]:
        gr = out[variant]["groups"]
        print("\n" + "=" * 96)
        print(f"{variant}   5-train-seed (eval-seed-averaged) headline ± std (across train seeds)")
        print("=" * 96)
        cols = list(VARIANT_FIELDS[variant].keys())
        header = f"{'group':<10}  " + "  ".join(f"{c:>16}" for c in cols)
        print(header)
        print("-" * len(header))
        for gname in ["All-15", "SC", "AX", "FL"]:
            r = gr[gname]
            def fmt(k): return f"{r[k]['train_seed_mean']:.3f}±{r[k]['train_seed_std']:.3f}"
            row = f"{gname:<10}  " + "  ".join(f"{fmt(c):>16}" for c in cols)
            print(row)

    print("\n" + "=" * 96)
    print("Per-scenario AUROC (mean±std across 5 train seeds)  — Full vs NLL")
    print("=" * 96)
    print(f"{'scenario':<20}  {'design':<6}  "
          f"{'AUROC[full]':<14}  {'AUROC[nll]':<14}  {'AUPRC[full]':<14}")
    print("-" * 96)
    for scen in scen_ids:
        a_full = out["tpp_3s_full"]["per_scenario"][scen]["auroc"]
        a_nll  = out["tpp_3s_nll"]["per_scenario"][scen]["auroc"]
        p_full = out["tpp_3s_full"]["per_scenario"][scen]["auprc"]
        design = out["tpp_3s_full"]["per_scenario"][scen]["design"]
        print(f"{scen:<20}  {design:<6}  "
              f"{a_full['mean']:.3f}±{a_full['std']:.3f}  "
              f"{a_nll['mean']:.3f}±{a_nll['std']:.3f}  "
              f"{p_full['mean']:.3f}±{p_full['std']:.3f}")


if __name__ == "__main__":
    main()
