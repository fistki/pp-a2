#!/usr/bin/env python3
"""AM: are benign excess-call events explained by mutating calls of other principals? usage: excess_cause.py <out.json>
Only aggregates and role/event names are written; no key ids, IPs or account ids."""
import calendar, collections, gzip, json, sys, time
from datetime import datetime
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); ROOT = HERE.parent; DATA = ROOT / "data"
import excess_floor as X
TARGETS = ["ecs-task-exec-role", "analytics-lambda-role", "service-role-ecs", "service-role-autoscaling", "admin-sso-role"]
def pkey(ui, es):
    t = ui.get("type") or "Unknown"
    if t == "AssumedRole":
        si = (ui.get("sessionContext") or {}).get("sessionIssuer") or {}; return (si.get("arn") or ui.get("arn") or "").split("/")[-1]
    if t == "AWSService": return "service:" + (ui.get("invokedBy") or es or "unknown")
    if t == "IAMUser": return "user"
    if t == "Root": return "root"
    return t
tc = {}
def hour(s):
    k = s[:13]; v = tc.get(k)
    if v is None: v = calendar.timegm(time.strptime(k, "%Y-%m-%dT%H")) // 3600; tc[k] = v
    return v
cand = collections.defaultdict(set); n = 0
with gzip.open(DATA / "cloudtrail_consolidated.jsonl.gz", "rt") as fh:
    for i, line in enumerate(fh):
        if '"readOnly": false' not in line and '"readOnly":false' not in line: continue
        try: e = json.loads(line)
        except Exception: continue
        if e.get("readOnly") is not False: continue
        try: h = hour(e.get("eventTime") or "")
        except Exception: continue
        cand[(pkey(e.get("userIdentity") or {}, e.get("eventSource") or ""), (e.get("eventSource") or "").split(".")[0] + ":" + (e.get("eventName") or ""))].add(h); n += 1
print("mutating events", n, "candidates", len(cand), flush=True)
out = {}
for short in TARGETS:
    t = []; a = []; ntr = 0
    for sp in ("train", "test"):
        with (X.D / f"events_{sp}_{short}.jsonl").open() as fh:
            for line in fh:
                e = json.loads(line); t.append(X.ts(e["t"])); a.append(e.get("a") or "")
        if sp == "train": ntr = len(t)
    t = np.array(t); a = np.array(a); f = collections.Counter(a[:ntr].tolist()).most_common(1)[0][0]; tx = np.sort(t[a == f]); u, c = X.series(tx, 3600); base = X.rolling_median(u, c, 3600, True); ok = ~np.isnan(base)
    ub = u[ok]; e_ = c[ok] - base[ok]; lvl = float(np.median(c[ok])); ix = np.flatnonzero(e_ >= max(10.0, 0.25 * lvl)); starts = ub[ix[np.r_[True, np.diff(ub[ix]) > 1]]] if len(ix) else np.array([], dtype=np.int64)
    allh = np.arange(int(ub[0]), int(ub[-1]) + 1); mid = allh[len(allh) // 2]; r = {"action": f, "level": lvl, "n_events": int(len(starts)), "events_first": int(np.sum(starts < mid)), "events_second": int(np.sum(starts >= mid))}
    s1 = starts[starts < mid]; s2 = starts[starts >= mid]; h1 = allh[allh < mid]; h2 = allh[allh >= mid]; sel = []
    for (pk, ev), H in cand.items():
        if pk == short or not len(s1): continue
        Hx = H | {h + 1 for h in H}; hit = sum(1 for h in s1 if h in Hx); 
        if hit < 3: continue
        hr = hit / len(s1); br = sum(1 for h in h1 if h in Hx) / len(h1)
        if hr >= 0.3 and hr / max(br, 1e-9) >= 5: sel.append((hr / max(br, 1e-9), hr, br, pk, ev))
    sel.sort(reverse=True); r["causes"] = [{"principal": pk[:40], "event": ev, "hit": round(hr, 2), "base": round(br, 4)} for _, hr, br, pk, ev in sel[:12]]; r["n_causes"] = len(sel)
    if sel and len(s2):
        U = set().union(*[cand[(pk, ev)] for _, _, _, pk, ev in sel]); Ux = U | {h + 1 for h in U}; r["explained_share"] = float(np.mean([h in Ux for h in s2])); r["exposure_share"] = float(np.mean([h in Ux for h in h2]))
        m2 = ub >= mid; days = len(h2) / 24.0; r["k_before"], _ = X.kstar(e_[m2], ub[m2], days, 30.0, 1)
        mask = U | {h + 1 for h in U} | {h + 2 for h in U}; keep = np.array([h not in mask for h in ub[m2]]); r["k_after"], _ = X.kstar(e_[m2][keep], ub[m2][keep], days, 30.0, 1) if keep.any() else (float("nan"), 0); r["masked_share"] = float(1 - keep.mean())
    elif len(s2):
        m2 = ub >= mid; r["k_before"], _ = X.kstar(e_[m2], ub[m2], len(h2) / 24.0, 30.0, 1)
    out[short] = r; print(short, json.dumps(r)[:1500], flush=True)
Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
