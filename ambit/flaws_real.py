#!/usr/bin/env python3
"""AN: flaws.cloud - (A) how really stolen instance-role credentials were used, (B) closed behaviour and excess floor of the automation identities.
Self-contained (run isolated on untrusted data): python3 -I flaws_real.py <flaws_raw_dir> <norm_flaws_dir> <out.json>
Only aggregates are written, with the identity names of the public trace as they are; no source addresses."""
import collections, gzip, json, sys
from datetime import datetime
from pathlib import Path
import numpy as np
raw = Path(sys.argv[1]); norm = Path(sys.argv[2]); outp = Path(sys.argv[3]); C = collections.Counter; out = {"A": {}, "B": {}}; L = []
def ts(s): return datetime.fromisoformat(s[:19] + "+00:00").timestamp()
# ---------------- A
ROLES = ("flaws", "aws:ec2-instance"); ev = {r: [] for r in ROLES}
for f in sorted(raw.glob("*.gz")):
    for r in json.load(gzip.open(f, "rt")).get("Records", []):
        ui = r.get("userIdentity") or {}
        if ui.get("type") != "AssumedRole": continue
        nm = (((ui.get("sessionContext") or {}).get("sessionIssuer") or {}).get("arn") or "").split("/")[-1]
        if nm not in ev: continue
        ip = r.get("sourceIPAddress") or ""; ev[nm].append((r.get("eventTime") or "", (r.get("eventSource") or "").split(".")[0] + ":" + (r.get("eventName") or ""), ui.get("accessKeyId") or "", bool(r.get("errorCode")), ip.endswith("amazonaws.com") or ip == "AWS Internal", ip, r.get("errorCode") or ""))
for role in ROLES:
    E = sorted(ev[role]); svc = [x for x in E if x[4]]; X = [x for x in E if not x[4]]; allowed = {x[1] for x in E if not x[3]}
    by = collections.defaultdict(list)
    for x in X: by[x[2]].append(x)
    S = list(by.values()); n = np.array([len(s) for s in S]); S5 = [s for s in S if len(s) >= 5]
    def first_out(s):
        for i, x in enumerate(s):
            if x[3] or x[1] not in allowed: return i
        return None
    fo = [first_out(s) for s in S5]; early = float(np.mean([f is not None and f < 10 for f in fo])) if S5 else None; stay = [s for s, f in zip(S5, fo) if f is None]
    a = {"events": len(E), "aws_service_origin_events": len(svc), "external_events": len(X), "sessions": len(S), "origins": len({x[5] for x in X}), "origins_per_session_median": float(np.median([len({x[5] for x in s}) for s in S])),
         "events_per_session_q": np.quantile(n, [0.5, 0.9, 0.99, 1]).tolist(), "allowed_actions": len(allowed), "distinct_actions_all": len({x[1] for x in X}), "error_share": float(np.mean([x[3] for x in X])),
         "sessions_ge5": len(S5), "distinct_actions_per_session_median_ge5": float(np.median([len({x[1] for x in s}) for s in S5])) if S5 else None, "error_share_per_session_median_ge5": float(np.median([np.mean([x[3] for x in s]) for s in S5])) if S5 else None,
         "early_out_share": early, "first_out_index_median": float(np.median([f for f in fo if f is not None])) if any(f is not None for f in fo) else None, "stay_share": len(stay) / len(S5) if S5 else None,
         "stay_events_q": np.quantile([len(s) for s in stay], [0.5, 0.9, 1]).tolist() if stay else None, "stay_actions": C(x[1] for s in stay for x in s).most_common(8), "stay_duration_h_median": float(np.median([(ts(s[-1][0]) - ts(s[0][0])) / 3600 for s in stay])) if stay else None,
         "first_action": C(s[0][1] for s in S).most_common(6), "top_errors": C(x[6] for x in X if x[3]).most_common(4), "top_allowed_actions": C(x[1] for x in X if not x[3]).most_common(8), "sessions_all_events_stay": float(np.mean([first_out(s) is None for s in S])),
         "years": dict(sorted(C(x[0][:4] for x in X).items()))}
    out["A"][role] = a; L += [f"## A. {role}", ""] + [f"- {k}: {v}" for k, v in a.items()] + [""]
# ---------------- B
def series(t, unit):
    b = (t // unit).astype(np.int64); return np.unique(b, return_counts=True)
def rolling_median(u, c, W):
    lo = int(u[0]); dense = np.zeros(int(u[-1]) - lo + 1); dense[u - lo] = c; base = np.full(len(u), np.nan)
    for i, b in enumerate(u):
        j = int(b) - lo
        if j >= W: base[i] = np.median(dense[j - W:j])
    return base
def kstar(e, tb, days, bd):
    allow = days / bd; cand = np.unique(e[e > 0])[::-1]
    if not len(cand): return 0.0
    best = float(cand[0]) + 1.0
    for k in cand:
        ix = np.flatnonzero(e >= k)
        if 1 + int(np.sum(np.diff(tb[ix]) > 1)) > allow: break
        best = float(k)
    return best
rows = []
for f in sorted(norm.glob("events_*.jsonl")):
    t = []; a = []; ar = []
    with f.open() as fh:
        for line in fh:
            e = json.loads(line); t.append(ts(e["t"])); a.append(e.get("a") or ""); ar.append((e.get("a") or "", e.get("r") or ""))
    if len(t) < 100: continue
    o = np.argsort(t, kind="stable"); t = np.array(t)[o]; a = [a[i] for i in o]; ar = [ar[i] for i in o]; n = len(t); cut = int(0.8 * n); sa = set(a[:cut]); sar = set(ar[:cut]); nte = n - cut
    r = {"name": f.stem[len("events_"):][:44], "n": n, "active_days": int(len(np.unique(t // 86400))), "span_days": float((t[-1] - t[0]) / 86400), "n_test": nte, "new_action_share": sum(x not in sa for x in a[cut:]) / nte, "new_pair_share": sum(x not in sar for x in ar[cut:]) / nte, "actions": len(set(a))}
    fa = C(a[:cut]).most_common(1)[0][0]; tx = t[np.array([x == fa for x in a])]; u, c = series(tx, 3600); r["freq_action"] = fa; r["freq_share"] = C(a[:cut])[fa] / cut
    if len(u) > 1 and (u[-1] - u[0]) > 14 * 24 + 50 and (u[-1] - u[0]) < 60000:
        base = rolling_median(u, c, 14 * 24); ok = ~np.isnan(base)
        if ok.sum() >= 20:
            e_ = c[ok] - base[ok]; ub = u[ok]; days = (ub[-1] - ub[0]) / 24.0 + 1e-9; r["level"] = float(np.median(c[ok])); r["k_30d"] = kstar(e_, ub, days, 30.0)
    r["type"] = "no baseline" if r["active_days"] < 30 else ("unknown" if "k_30d" not in r else ("periodic" if r["k_30d"] <= max(10.0, 0.25 * r["level"]) else "event-driven")); rows.append(r)
out["B"] = rows
L += ["## B. per identity (>= 100 events)", "", "| identity | events | active days / span | actions | new action share (last 20%) | new (a, r) share | most frequent action (share) | level per hour | k* 1h (30d) | type |", "|---|---|---|---|---|---|---|---|---|---|"]
for r in sorted(rows, key=lambda x: -x["n"]): L.append(f"| {r['name']} | {r['n']} | {r['active_days']} / {r['span_days']:.0f} | {r['actions']} | {r['new_action_share']:.4f} | {r['new_pair_share']:.4f} | {r['freq_action'][:22]} ({r['freq_share']:.2f}) | {r.get('level', float('nan')):.0f} | {r.get('k_30d', float('nan')):.0f} | {r['type']} |")
outp.write_text(json.dumps(out, indent=1, default=str)); outp.with_suffix(".md").write_text("\n".join(L)); print("\n".join(L))
