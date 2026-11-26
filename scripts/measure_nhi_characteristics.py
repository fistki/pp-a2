"""
Measure NHI characteristics from 14-month CloudTrail corpus.

Output: per-NHI metrics + aggregate distribution.

Metrics computed:
  - n_events (total + per active month)
  - n_distinct_actions (vocabulary size)
  - vocab_entropy (Shannon entropy of action distribution, normalized)
  - vocab_overlap_train_test (Jaccard of action sets)
  - rinstance_count
  - rinstance_overlap_train_test (Jaccard)
  - active_hours_per_day_p95
  - event_rate_median (events/min during active hours)
  - iet_log10_median, iet_log10_q95 (inter-event time, periodicity proxy)
  - assume_role_in_count (AWS services that AssumeRole this NHI)
  - assume_role_in_callers (which services)
  - arn_prefix (IaC pattern detection)
  - mode_count_klike (best_k from sub_nhi_check, where eligible)
  - max_z_pi_z (mono/multi-modal classifier)
"""
from __future__ import annotations
import json
import math
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np

ROOT = Path("/path/to/repo")
DIR_ALL = ROOT / "output" / "sub_nhi_check" / "all_nhi"
DIR_OUT = ROOT / "output" / "nhi_characterization"
DIR_OUT.mkdir(parents=True, exist_ok=True)


def parse_t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def shannon_entropy(counter):
    total = sum(counter.values())
    if total == 0:
        return 0.0
    probs = [c / total for c in counter.values()]
    H = -sum(p * math.log(p) for p in probs if p > 0)
    return H


def normalized_entropy(counter):
    """H / log(|vocab|) ∈ [0,1]. Higher = uniform; lower = concentrated."""
    H = shannon_entropy(counter)
    n = len(counter)
    if n <= 1:
        return 0.0
    return H / math.log(n)


def detect_arn_pattern(arn: str) -> str:
    """Classify an NHI ARN into IaC origin family."""
    name = arn.rsplit("/", 1)[-1]
    if name.startswith("AWSServiceRoleFor"):
        return "aws_service_linked"
    if "Lambda" in name and "Role" in name:
        return "lambda_execution"
    if "ecsTask" in name or "ECS" in name:
        return "ecs_task"
    if "EKS" in name or "eks-" in name:
        return "eks"
    if "RDS" in name or "rds-monitoring" in name:
        return "rds"
    if name.startswith("appx"):
        return "custom_appx"
    if name.startswith("projx-sysx"):
        return "custom_projx-sysx"
    if name.startswith("analytics") or name.startswith("nhi"):
        return "custom_nhi"
    if "Marketplace" in name or "marketplace" in name:
        return "marketplace"
    if "secaudit" in name or "secaudit" in name:
        return "secaudit"
    if "Admin" in name and "Service" not in name:
        return "admin"
    if name.startswith("APIGateway"):
        return "apigateway"
    return "other"


def main():
    splits = json.loads((ROOT / "data" / "per_nhi_splits.json").read_text())["splits"]
    summary = json.loads((DIR_ALL / "summary.json").read_text())
    win_summary = json.loads((DIR_ALL / "windows_summary.json").read_text())
    # AssumeRole inventory has top_20 only — load for now
    assr = json.loads((DIR_ALL / "assumerole_inventory.json").read_text())

    per_nhi: list[dict] = []
    print(f"Measuring {len(summary)} NHIs ...")
    for s in summary:
        pk = s["pk"]
        short = s["short"]
        st = splits.get(pk, {})
        train_months = set(st.get("train_months", []))
        test_months = set(st.get("test_months", []))
        status = st.get("status", "unknown")

        # Train/test events
        train_events = []
        path = DIR_ALL / f"events_train_{short}.jsonl"
        if path.exists():
            with path.open() as f:
                for line in f:
                    train_events.append(json.loads(line))
        test_events = []
        path = DIR_ALL / f"events_test_{short}.jsonl"
        if path.exists():
            with path.open() as f:
                for line in f:
                    test_events.append(json.loads(line))

        # Vocabulary metrics on train
        train_actions = Counter(e["a"] for e in train_events)
        train_rinst   = Counter(e["r"] for e in train_events)
        train_action_set = set(train_actions.keys())
        train_rinst_set  = set(train_rinst.keys())
        test_action_set  = set(e["a"] for e in test_events)
        test_rinst_set   = set(e["r"] for e in test_events)

        def jaccard(A, B):
            if not A and not B:
                return 0.0
            return len(A & B) / max(len(A | B), 1)

        # IET
        iet_log = []
        if len(train_events) >= 2:
            ts = sorted(parse_t(e["t"]) for e in train_events)
            d = np.diff(np.array(ts))
            d = d[d > 0]
            if len(d) > 0:
                iet_log = np.log10(d).tolist()

        # Active hours / event rate
        if train_events:
            ts_arr = np.array([parse_t(e["t"]) for e in train_events])
            t_min, t_max = ts_arr.min(), ts_arr.max()
            n_hours = max((t_max - t_min) / 3600.0, 1.0)
            event_rate_per_hour = len(train_events) / n_hours
            # active hours: hours that have ≥1 event
            hour_keys = set((ts_arr // 3600).astype(int).tolist())
            active_hour_frac = len(hour_keys) / max(int(n_hours), 1)
        else:
            event_rate_per_hour = 0.0
            active_hour_frac = 0.0

        # AssumeRole callers (parse name match from inventory)
        callers = []
        short_name = pk.rsplit("/", 1)[-1]
        for edge in assr.get("top_20_edges", []):
            t_short = edge["target"].rsplit("/", 1)[-1]
            if t_short == short_name or edge["target"] == pk:
                callers.append({
                    "source": edge["source"],
                    "count": edge["count"],
                })

        arn_pattern = detect_arn_pattern(pk)
        win_info = win_summary.get(short, {})
        mode_eligible = win_info.get("status") == "ok"
        max_frac = win_info.get("max_frac", None)
        if max_frac is None:
            modality = "ineligible"
        elif max_frac < 0.85:
            modality = "multi"
        else:
            modality = "mono"

        rec = {
            "pk": pk,
            "short": short,
            "status": status,
            "n_train_events": len(train_events),
            "n_test_events": len(test_events),
            "n_distinct_actions_train": len(train_action_set),
            "n_distinct_rinst_train": len(train_rinst_set),
            "vocab_entropy_normalized": round(normalized_entropy(train_actions), 3),
            "rinst_entropy_normalized": round(normalized_entropy(train_rinst), 3),
            "action_jaccard_train_test": round(jaccard(train_action_set, test_action_set), 3),
            "rinst_jaccard_train_test": round(jaccard(train_rinst_set, test_rinst_set), 3),
            "iet_log10_median": round(float(np.median(iet_log)), 3) if iet_log else None,
            "iet_log10_q05": round(float(np.quantile(iet_log, 0.05)), 3) if iet_log else None,
            "iet_log10_q95": round(float(np.quantile(iet_log, 0.95)), 3) if iet_log else None,
            "event_rate_per_hour": round(event_rate_per_hour, 1),
            "active_hour_frac": round(active_hour_frac, 3),
            "n_assume_role_callers": len(callers),
            "assume_role_callers": callers,
            "arn_pattern": arn_pattern,
            "mode_eligible": mode_eligible,
            "modality": modality,
            "max_z_pi_z": round(max_frac, 2) if max_frac else None,
            "best_k": win_info.get("best_k"),
            "n_train_months": len(train_months),
            "n_test_months": len(test_months),
        }
        per_nhi.append(rec)

    print(f"\n{'short':<48s} {'arn_pattern':<22s} {'n_act':>5s} {'vH':>5s} {'iet_m':>6s} "
          f"{'rate':>8s} {'aJac':>5s} {'modal':>6s} {'cal':>4s}")
    print("-" * 130)
    per_nhi_sorted = sorted(per_nhi, key=lambda x: (x["arn_pattern"], -x["n_train_events"]))
    for r in per_nhi_sorted:
        print(f"{r['short'][:48]:<48s} {r['arn_pattern']:<22s} "
              f"{r['n_distinct_actions_train']:>5d} "
              f"{(r['vocab_entropy_normalized'] or 0.0):>5.2f} "
              f"{(r['iet_log10_median'] or 0.0):>6.2f} "
              f"{r['event_rate_per_hour']:>8.1f} "
              f"{r['action_jaccard_train_test']:>5.2f} "
              f"{r['modality'][:5]:>6s} "
              f"{r['n_assume_role_callers']:>4d}")

    (DIR_OUT / "nhi_characteristics.json").write_text(json.dumps(per_nhi, indent=2))

    # Aggregate
    normal = [r for r in per_nhi if r["status"] == "normal"]
    iet_vals = [r["iet_log10_median"] for r in normal if r["iet_log10_median"] is not None]
    print(f"\n=== Aggregate ({len(normal)} normal NHIs) ===")
    print(f"  n_train_events: median {int(np.median([r['n_train_events'] for r in normal])):,}, "
          f"range {min(r['n_train_events'] for r in normal):,}–{max(r['n_train_events'] for r in normal):,}")
    print(f"  vocab size:     median {int(np.median([r['n_distinct_actions_train'] for r in normal]))}, "
          f"range {min(r['n_distinct_actions_train'] for r in normal)}–{max(r['n_distinct_actions_train'] for r in normal)}")
    print(f"  vocab H/log|V|: median {np.median([r['vocab_entropy_normalized'] for r in normal]):.3f} "
          f"(mean {np.mean([r['vocab_entropy_normalized'] for r in normal]):.3f})")
    print(f"  action Jaccard tr↔te: median {np.median([r['action_jaccard_train_test'] for r in normal]):.3f}")
    print(f"  events/hour:    median {np.median([r['event_rate_per_hour'] for r in normal]):.1f}, "
          f"q95 {np.quantile([r['event_rate_per_hour'] for r in normal], 0.95):.1f}")
    print(f"  IET log10 med:  median {np.median(iet_vals):.2f} "
          f"(median IET ≈ {10**np.median(iet_vals):.1f}s)")
    pat = Counter(r["arn_pattern"] for r in normal)
    print(f"  ARN patterns:   " + ", ".join(f"{k}({v})" for k, v in pat.most_common()))
    mod = Counter(r["modality"] for r in normal)
    print(f"  Modality:       " + ", ".join(f"{k}({v})" for k, v in mod.most_common()))
    print(f"  AssumeRole callers: median {int(np.median([r['n_assume_role_callers'] for r in normal]))}, "
          f"NHIs with ≥1 caller: {sum(1 for r in normal if r['n_assume_role_callers']>=1)}/{len(normal)}")


if __name__ == "__main__":
    main()
