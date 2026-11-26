#!/usr/bin/env python3
"""First-seen rules as baselines in the fixed-boundary protocol of Table III.
Same stored scores as aggregate_budget.py / first_event.py (results/ladder/dump_*.pkl). A first-seen rule alerts on an event
whose group score is positive, i.e. which carries an identifier unused in the training part, with no threshold.
Rules: action group (A and E slots), action and target groups, all slots. Reported like Table III: mean over scenarios of
the per-scenario share of attack events that alert (averaged over trials), first-event and within-three shares, and
identities whose alert events per day on the evaluation half exceed max(2b, 1 event) at b = 1/7, 1, 10.
usage: python3 firstseen_rules.py results/ladder"""
import glob, json, pickle, sys
from pathlib import Path
import numpy as np
L = Path(sys.argv[1]); G = ("act", "tgt", "val"); B = (1.0 / 7.0, 1.0, 10.0)
RULES = {"first-seen action group": ("act",), "first-seen action and target": ("act", "tgt"), "first-seen any slot": G}
res = {r: {} for r in RULES}; brk = {r: {b: 0 for b in B} for r in RULES}; rate = {r: {} for r in RULES}; inv = {}
for f in sorted(glob.glob(str(L / "dump_*.pkl"))):
    s = Path(f).stem[len("dump_"):]; d = pickle.loads(Path(f).read_bytes()); tt = d["tt"]; n = len(tt); h = n // 2
    ed = max((tt[-1] - tt[h]) / 86400.0, 1e-9)
    for r, gs in RULES.items():
        hits = int(np.any([d["sc"][g][h:] > 0 for g in gs], 0).sum()); rate[r][s] = hits / ed
        for b in B: brk[r][b] += int(hits > max(2 * b * ed, 1.0))
        for key, lst in d["atk"].items():
            tr = [np.any([t[g] > 0 for g in gs], 0) for t in lst if len(t["act"])]
            if tr: res[r]["|".join(key)] = (float(np.mean([x.mean() for x in tr])), float(np.mean([x[0] for x in tr])), float(np.mean([x[:3].any() for x in tr])))
    for key in d["atk"]: inv["|".join(key)] = None
sumj = json.loads((L / "budget_summary.json").read_text())
out = {}
for r in RULES:
    ks = list(res[r]); m = lambda i, sel=None: float(np.mean([res[r][k][i] for k in ks if sel is None or sel(k)]))
    out[r] = {"all": m(0), "first": m(1), "within3": m(2), "n": len(ks), "above_2b": {str(b): brk[r][b] for b in B},
              "alert_events_per_day": {k: round(v, 2) for k, v in rate[r].items()}, "per_scenario": res[r]}
    print(f"{r:30s} all {out[r]['all']:.3f} first {out[r]['first']:.3f} within3 {out[r]['within3']:.3f} n={len(ks)} above 2b {brk[r]}")
(L / "firstseen_rules.json").write_text(json.dumps(out, indent=1))
