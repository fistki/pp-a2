"""
Extract per-NHI per-month action counts from cloudtrail_consolidated.jsonl.
Single streaming pass (~4 minutes on 12M events).

Temporal split:
  Train : 2025-03 – 2025-12  (months 1-10)
  Val   : 2026-01 – 2026-02  (months 11-12)
  Test  : 2026-03 – 2026-05  (months 13-14, partial May)

Output: output/nhi_monthly_action_counts.json
"""
from __future__ import annotations

import json
import time
from collections import Counter, defaultdict
from pathlib import Path

DATA_FILE = Path("/path/to/repo/data/cloudtrail_consolidated.jsonl")
OUT       = Path("/path/to/repo/output")

TRAIN_MONTHS = [f"2025-{m:02d}" for m in range(3, 13)]   # 2025-03 .. 2025-12
VAL_MONTHS   = ["2026-01", "2026-02"]
TEST_MONTHS  = ["2026-03", "2026-04", "2026-05"]


def resolve_principal_key(ui: dict, es: str) -> str:
    t = ui.get("type", "Unknown") or "Unknown"
    if t == "AssumedRole":
        sc = ui.get("sessionContext") or {}
        si = sc.get("sessionIssuer") or {}
        return si.get("arn") or ui.get("arn") or "AssumedRole:unknown"
    if t == "IAMUser":
        return ui.get("arn") or "IAMUser:unknown"
    if t == "Root":
        return ui.get("arn") or f"Root:{ui.get('accountId', '')}"
    if t == "AWSService":
        return f"service:{ui.get('invokedBy') or es or 'unknown'}"
    return ui.get("arn") or f"{t}:{ui.get('principalId', '')}"


def main():
    v2 = json.loads((OUT / "precheck1_v2_clusters.json").read_text())
    nhi_order = [p["principal_key"] for p in v2["nhi_list"]]
    nhi_keys  = set(nhi_order)
    print(f"NHI whitelist: {len(nhi_keys)}")

    # {pk: {year_month: Counter(action -> count)}}
    monthly: dict[str, dict[str, Counter]] = {pk: defaultdict(Counter) for pk in nhi_order}

    t0 = time.time()
    lines = matched = 0

    with open(DATA_FILE, encoding="utf-8") as f:
        for raw in f:
            lines += 1
            try:
                ev = json.loads(raw)
            except Exception:
                continue

            en = ev.get("eventName") or ""
            et = ev.get("eventTime") or ""
            if not en or len(et) < 7:
                continue

            ui = ev.get("userIdentity") or {}
            es = ev.get("eventSource") or ""
            pk = resolve_principal_key(ui, es)
            if pk not in nhi_keys:
                continue

            matched += 1
            monthly[pk][et[:7]][en] += 1

            if lines % 1_000_000 == 0:
                elapsed = time.time() - t0
                print(f"  [{time.strftime('%H:%M:%S')}]  lines={lines:,}  "
                      f"matched={matched:,}  rate={lines/max(elapsed,1):,.0f}/s", flush=True)

    elapsed = time.time() - t0
    print(f"Done  lines={lines:,}  matched={matched:,}  elapsed={elapsed:.1f}s")

    out = {
        "train_months": TRAIN_MONTHS,
        "val_months":   VAL_MONTHS,
        "test_months":  TEST_MONTHS,
        "nhi_order":    nhi_order,
        "nhi_monthly":  {pk: {ym: dict(c) for ym, c in mc.items()}
                         for pk, mc in monthly.items()},
    }
    out_path = OUT / "nhi_monthly_action_counts.json"
    out_path.write_text(json.dumps(out))
    print(f"\nSaved: {out_path}  ({out_path.stat().st_size / 1e6:.1f} MB)")

    print("\nPer-NHI summary (train | val | test events):")
    for pk in nhi_order:
        mc = monthly[pk]
        tr = sum(sum(mc.get(m, {}).values()) for m in TRAIN_MONTHS)
        va = sum(sum(mc.get(m, {}).values()) for m in VAL_MONTHS)
        te = sum(sum(mc.get(m, {}).values()) for m in TEST_MONTHS)
        name = pk.split("/")[-1][:35]
        print(f"  {name:<35}  train={tr:>8,}  val={va:>7,}  test={te:>7,}")


if __name__ == "__main__":
    main()
