#!/usr/bin/env python3
"""AL: benign excess-call census (detectability floor of an extra actor that adds only familiar events).
usage: excess_floor.py <out.json>"""
import collections, json, sys
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; D = HERE.parent / "output" / "sub_nhi_check" / "all_nhi_v2"
REF = 14; BUD = {"30d": 30.0, "7d": 7.0}
def ts(s): return datetime.fromisoformat(s[:19] + "+00:00").timestamp()


def events_of(c, base, unit_s, gap_units):
    """exceedance events for a threshold k are built later; here return excess array"""
    return c - base


def kstar(e, tbin, days, budget_days, gap):
    """smallest k such that the number of exceedance events (bins with e >= k, merged when bin gap <= gap) is <= days / budget_days"""
    allow = days / budget_days; cand = np.unique(e[e > 0])[::-1]
    if len(cand) == 0: return 0.0, 0
    lo = 0.0; best = float(cand[0]) + 1.0
    for k in cand:                                    # descending: count grows as k drops
        ix = np.flatnonzero(e >= k); n = 1 + int(np.sum(np.diff(tbin[ix]) > gap)) if len(ix) else 0
        if n > allow: break
        best = float(k)
    return best, int(len(cand))


def series(t, unit):
    b = (t // unit).astype(np.int64); u, c = np.unique(b, return_counts=True); return u, c


def rolling_median(u, c, unit, full):
    """baseline for each bin = median of the bins in the previous REF days. full=True: include empty bins as zeros (hourly); False: active bins only (minute)."""
    W = int(REF * 86400 // unit); base = np.full(len(u), np.nan)
    if full:
        lo, hi = int(u[0]), int(u[-1]); dense = np.zeros(hi - lo + 1); dense[u - lo] = c
        for i, b in enumerate(u):
            j = int(b) - lo
            if j >= W: base[i] = np.median(dense[j - W:j])
    else:
        left = 0
        for i, b in enumerate(u):
            while u[left] < b - W: left += 1
            if b - u[0] >= W and i - left >= 20: base[i] = np.median(c[left:i])
    return base


def work(short):
    t = []; a = []; ntr = 0
    for sp in ("train", "test"):
        with (D / f"events_{sp}_{short}.jsonl").open() as fh:
            for line in fh:
                e = json.loads(line); t.append(ts(e["t"])); a.append(e.get("a") or "")
        if sp == "train": ntr = len(t)
    t = np.array(t); a = np.array(a); active_days = len(np.unique(t // 86400)); r = {"n": len(t), "active_days": int(active_days), "actions": {}}
    if active_days < 30: return short, r
    cnt = collections.Counter(a[:ntr].tolist()); acts = [x for x, n in cnt.most_common() if n / ntr >= 0.01][:25]; r["freq"] = acts[0]
    for x in acts:
        tx = np.sort(t[a == x]); o = {"share": cnt[x] / ntr}
        for nm, unit, full, gap in (("1h", 3600, True, 1), ("1m", 60, False, 60)):
            u, c = series(tx, unit); base = rolling_median(u, c, unit, full); ok = ~np.isnan(base)
            if ok.sum() < 50: continue
            e = c[ok] - base[ok]; ub = u[ok]; days = (ub[-1] - ub[0]) * unit / 86400.0 + 1e-9; o[nm] = {"level": float(np.median(c[ok])), "days": float(days)}
            for bn, bd in BUD.items(): o[nm][f"k_{bn}"], _ = kstar(e, ub, days, bd, gap)
            if nm == "1h":
                k = o[nm]["k_30d"]; thr_ = max(k, 1.0); ix = np.flatnonzero(e >= max(10.0, 0.25 * o[nm]["level"])); ev = []
                if len(ix):
                    starts = ix[np.r_[True, np.diff(ub[ix]) > 1]]
                    lo = int(u[0]); dense = np.zeros(int(u[-1]) - lo + 1); dense[u - lo] = c
                    for s_ in starts:
                        j = int(ub[s_]) - lo; after = dense[j + 1:j + 25]; b0 = base[ok][s_]; ex = e[s_]
                        ev.append((int(ub[s_]), bool(len(after) >= 12 and np.median(after) >= b0 + 0.5 * ex)))
                o["events_hours"] = [h for h, _ in ev]; o["n_regime"] = int(sum(1 for _, p in ev if p)); o["n_transient"] = int(sum(1 for _, p in ev if not p)); o["event_rule"] = "excess >= max(10, 25% of level)"
        r["actions"][x] = o
    print(short, len(t), active_days, len(acts), flush=True); return short, r


def main(outp):
    shorts = sorted(f.name[len("events_train_"):-len(".jsonl")] for f in D.glob("events_train_*.jsonl"))
    with Pool(8) as p: res = dict(p.map(work, sorted(shorts, key=lambda s: -(D / f"events_train_{s}.jsonl").stat().st_size), chunksize=1))
    # co-occurrence of excess events across identities (most frequent action only)
    hrs = {s: set(r["actions"][r["freq"]].get("events_hours", [])) for s, r in res.items() if r.get("freq")}
    for s, r in res.items():
        if not r.get("freq"): continue
        mine = hrs[s]; oth = set().union(*[v for k, v in hrs.items() if k != s]) if len(hrs) > 1 else set(); oth = oth | {h + 1 for h in oth} | {h - 1 for h in oth}
        r["co_share"] = float(np.mean([h in oth for h in mine])) if mine else None
    for r in res.values():
        for o in r["actions"].values(): o.pop("events_hours", None)
    Path(outp).write_text(json.dumps(res, indent=1)); L = ["| identity (active days) | most frequent action | level per hour | k* 1h (30d / 7d budget) | level per active minute | k* 1m (30d / 7d) | median k* 1h over frequent actions (n) | excess events: regime / transient | co-occurring share |", "|---|---|---|---|---|---|---|---|---|"]
    g = lambda o, w, k: "--" if w not in o else f"{o[w][k]:.0f}"
    for s, r in sorted(res.items()):
        if not r.get("freq"): L.append(f"| {s[:26]} ({r['active_days']}) | not enough active days | | | | | | | |"); continue
        o = r["actions"][r["freq"]]; ks = [x["1h"]["k_30d"] for x in r["actions"].values() if "1h" in x]
        L.append(f"| {s[:26]} ({r['active_days']}) | {r['freq'][:22]} ({o['share']:.2f}) | {g(o,'1h','level')} | {g(o,'1h','k_30d')} / {g(o,'1h','k_7d')} | {g(o,'1m','level')} | {g(o,'1m','k_30d')} / {g(o,'1m','k_7d')} | {np.median(ks) if ks else float('nan'):.0f} ({len(ks)}) | {o.get('n_regime','--')} / {o.get('n_transient','--')} | {'--' if r.get('co_share') is None else format(r['co_share'], '.2f')} |")
    Path(outp).with_suffix(".md").write_text("\n".join(L)); print("\n".join(L))


if __name__ == "__main__": main(sys.argv[1])
