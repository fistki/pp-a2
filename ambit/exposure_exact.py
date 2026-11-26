#!/usr/bin/env python3
"""Share of active hours of each identity whose first event follows a change call within 3600 s (any service; same service as that event).
Same lag definition as M4 and figdata/incidents.json. usage: exposure_exact.py <out.json>"""
import collections, json, pickle, sys
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; D = HERE.parent / "output" / "sub_nhi_check" / "all_nhi_v2"
calls = pickle.loads((HERE / "results" / "change" / "calls.pkl").read_bytes()); CT = np.array(sorted(c[0] for c in calls), float); BYS = collections.defaultdict(list)
for t, s in calls: BYS[s].append(t)
BYS = {s: np.array(sorted(v), float) for s, v in BYS.items()}
def ts(s): return datetime.fromisoformat(s[:19] + "+00:00").timestamp()
def lag(arr, t):
    j = np.searchsorted(arr, t, "right") - 1; return t - arr[j] if j >= 0 else np.inf
def work(short):
    first = {}
    for sp in ("train", "test"):
        with (D / f"events_{sp}_{short}.jsonl").open() as fh:
            for line in fh:
                e = json.loads(line); t = ts(e["t"]); h = int(t // 3600)
                if h not in first or t < first[h][0]: first[h] = (t, (e.get("s") or "").split(".")[0])
    a = sum(1 for t, s in first.values() if lag(CT, t) <= 3600); b = sum(1 for t, s in first.values() if s in BYS and lag(BYS[s], t) <= 3600)
    return short, len(first), a, b
if __name__ == "__main__":      # release: guard added so that worker processes can import this file
    shorts = sorted(f.name[len("events_train_"):-len(".jsonl")] for f in D.glob("events_train_*.jsonl"))
    with Pool(8) as p: R = p.map(work, shorts)
    H = sum(r[1] for r in R); A = sum(r[2] for r in R); B = sum(r[3] for r in R)
    out = {"active_hours": H, "any_service": A / H, "same_service": B / H, "per_identity": {r[0]: [r[1], r[2] / max(r[1], 1), r[3] / max(r[1], 1)] for r in R}}
    Path(sys.argv[1]).write_text(json.dumps(out, indent=1)); print(H, round(A / H, 3), round(B / H, 3))
