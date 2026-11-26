#!/usr/bin/env python3
"""Table I, raw-identifier column with the exact 1 h lag of M4.
Same incident definition and lag rule as fig_data.py incidents(), but incidents come from change_attr.scan
(raw targets) instead of change_attr2.scan (targets reduced to kinds). Pooled shares over all identities.
 usage: incidents_raw_exact.py <out.json>"""
import collections, json, pickle, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import change_attr as CA
calls = pickle.loads((HERE / "results" / "change" / "calls.pkl").read_bytes()); ct = np.array(sorted(c[0] for c in calls), float)
bys = collections.defaultdict(list)
for t, s in calls: bys[s].append(t)
bys = {s: np.array(sorted(v), float) for s, v in bys.items()}
def lag(t, svcs=None):
    best = np.inf
    for arr in ([ct] if svcs is None else [bys[s] for s in svcs if s in bys]):
        j = np.searchsorted(arr, t, "right") - 1
        if j >= 0: best = min(best, t - arr[j])
    return best
shorts = sorted(f.name[len("events_train_"):-len(".jsonl")] for f in CA.D.glob("events_train_*.jsonl"))
per = {}; n = a = b = 0
for s in shorts:
    _, inc, _ = CA.scan(s)
    x = sum(1 for i in inc if lag(i["t"]) <= 3600); y = sum(1 for i in inc if lag(i["t"], i["svc"]) <= 3600)
    per[s] = {"incidents": len(inc), "any": x, "same": y}; n += len(inc); a += x; b += y
out = {"incidents": n, "any_service": a / n if n else None, "same_service": b / n if n else None, "per_identity": per}
Path(sys.argv[1]).write_text(json.dumps(out, indent=1)); print(n, round(a / n, 3), round(b / n, 3))
