#!/usr/bin/env python3
"""Chance baseline of Finding 6 for several attribution windows.
Same definition as exposure_exact.py (share of active hours of each identity whose first event follows a change call within
the window, any service and the service of that event), pooled over identities, for windows of 10 min to 24 h.
 usage: exposure_sweep.py <out.json>"""
import collections, json, pickle, sys
from datetime import datetime
from pathlib import Path
import numpy as np
import change_attr as CA
HERE = Path(__file__).resolve().parent
calls = pickle.loads((HERE / "results" / "change" / "calls.pkl").read_bytes()); CT = np.array(sorted(c[0] for c in calls), float)
BYS = collections.defaultdict(list)
for t, s in calls: BYS[s].append(t)
BYS = {s: np.array(sorted(v), float) for s, v in BYS.items()}
W = [600, 1800, 3600, 3 * 3600, 6 * 3600, 24 * 3600]
def ts(s): return datetime.fromisoformat(s[:19] + "+00:00").timestamp()
def lag(arr, t):
    j = np.searchsorted(arr, t, "right") - 1; return t - arr[j] if j >= 0 else np.inf
H = 0; A = collections.Counter(); B = collections.Counter()
for f in sorted(CA.D.glob("events_train_*.jsonl")):
    short = f.name[len("events_train_"):-len(".jsonl")]; first = {}
    for sp in ("train", "test"):
        with (CA.D / f"events_{sp}_{short}.jsonl").open() as fh:
            for line in fh:
                e = json.loads(line); t = ts(e["t"]); h = int(t // 3600)
                if h not in first or t < first[h][0]: first[h] = (t, (e.get("s") or "").split(".")[0])
    for t, s in first.values():
        H += 1; la = lag(CT, t); lb = lag(BYS[s], t) if s in BYS else np.inf
        for w in W: A[w] += la <= w; B[w] += lb <= w
out = {"active_hours": H, "any": {str(w): A[w] / H for w in W}, "same": {str(w): B[w] / H for w in W}}
Path(sys.argv[1]).write_text(json.dumps(out, indent=1)); print(json.dumps(out))
