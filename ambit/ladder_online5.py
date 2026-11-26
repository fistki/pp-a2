#!/usr/bin/env python3
"""AT-1 follow-up (the per-30-day average hides bursts): records every crossing event and incident of the online run.
Online run of ladder_online4.py on the benign stream only, with the same boundary updates (M2), recalibration schedule, per-identity
budgets in alerts per identity-day (1/30, 1/7, 1/3, 1, 3, 10), judging start (after 3/alpha_n events), crossing rule (any group above
its threshold) and incident rule (crossings less than 1 h apart on one identity). The attack checkpoint scoring of ladder_online4.py
(det, pois, gap) is skipped; its poisoning step updates the boundary and reverts it, which leaves the state unchanged unless a slot
freezes in between (checked by comparing the counts with online4.json).
Only change of computation: the threshold, the (q+1)-th largest nonzero score in the calibration window, is taken with np.partition
on a growing array instead of sorting a Python list. The window is the same: event index >= i - w and >= the pruning floor of the
deque in ladder_online4.py (popped at the smallest budget only).
Output (raw identity names, raw epoch seconds; de-identify before writing summaries):
  ids[short]: n, n_train, span_days, t_first, t_last, judge[al], inc[al] (the online4 fields, for the check),
              rec[al]: t0, t1 (judged span), cross [[t, groups bitmask act=1 tgt=2 val=4], ...], incidents [[t_start, t_end, crossings], ...]
  check: comparison of n, n_train, span_days, judge and inc with online4.json
 usage: ladder_online5.py <out.json> <online4.json> [short ...]"""
import collections, json, math, os, pickle, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import ladder as LD
E = LD.E; D = LD.D; GROUPS = LD.GROUPS; K = LD.K; ts = LD.ts; svc = LD.svc
ALPHAS = (1.0 / 30.0, 1.0 / 7.0, 1.0 / 3.0, 1.0, 3.0, 10.0)   # budgets in alerts per identity-day, as ladder_online4.py
RECAL = 1000
GBIT = {"act": 1, "tgt": 2, "val": 4}
NPROC = int(os.environ.get("NPROC", "6"))


class Win:
    """nonzero scores of one group in event order (index, score); appends are buffered and flushed before each recalibration"""
    def __init__(self): self.I = np.zeros(1024, np.int64); self.V = np.zeros(1024, np.float64); self.n = 0; self.pi = []; self.pv = []
    def flush(self):
        m = len(self.pi)
        if not m: return
        if self.n + m > len(self.V):
            cap = max(2 * len(self.V), self.n + m); I = np.zeros(cap, np.int64); V = np.zeros(cap, np.float64)
            I[:self.n] = self.I[:self.n]; V[:self.n] = self.V[:self.n]; self.I = I; self.V = V
        self.I[self.n:self.n + m] = self.pi; self.V[self.n:self.n + m] = self.pv; self.n += m; self.pi = []; self.pv = []
    def kth(self, lo, q):
        """sorted(scores with index >= lo, reverse=True)[q], or 0.0 when there are not more than q of them"""
        st = int(np.searchsorted(self.I[:self.n], lo, "left")); m = self.n - st
        if q >= m: return 0.0
        k = m - 1 - q; return float(np.partition(self.V[st:self.n], k)[k])


def work(short):
    t_wall = time.time()
    calls = pickle.loads((HERE / "results" / "change" / "calls.pkl").read_bytes()); ct = np.array([c[0] for c in calls], float); bys = collections.defaultdict(list)
    for t, s in calls: bys[s].append(t)
    bys = {s: np.array(v, float) for s, v in bys.items()}
    def near_any(t): j = np.searchsorted(ct, t, "right") - 1; return j >= 0 and t - ct[j] <= 3600.0
    def near_svc(t, svcs):
        for s in svcs:
            v = bys.get(s)
            if v is None: continue
            j = np.searchsorted(v, t, "right") - 1
            if j >= 0 and t - v[j] <= 3600.0: return True
        return False
    ev = []
    for sp in ("train", "test"):
        with (D / f"events_{sp}_{short}.jsonl").open() as fh:
            for line in fh: ev.append(E.normalise(json.loads(line)))
        if sp == "train": n_tr = len(ev)
    n = len(ev); tt = np.array([ts(e["t"]) for e in ev]); o = np.argsort(tt, kind="stable"); ev = [ev[i] for i in o]; tt = tt[o]
    r = {"n": n, "n_train": n_tr, "span_days": float((tt[-1] - tt[0]) / 86400) if n else 0.0, "t_first": int(tt[0]) if n else None, "t_last": int(tt[-1]) if n else None, "judge": {}, "inc": {}, "rec": {}}
    if n < 100: return short, r
    B = LD.Boundary(); W = {g: Win() for g in GROUPS}; floor = {g: 0 for g in GROUPS}; TH = {}; cross = {al: [] for al in ALPHAS}; jstart = {}
    def recal(i):
        el = max((tt[i - 1] - tt[0]) / 86400.0, 1.0) if i > 0 else 1.0; rho = i / el
        for g in GROUPS: W[g].flush()
        for al in ALPHAS:
            a_ev = min(al / max(rho, 1e-9), 0.5); ag = a_ev / K; nmin = int(math.ceil(1.0 / ag)); ncal = int(math.ceil(3.0 / ag))
            if i < nmin: continue
            w = min(i, ncal); jstart.setdefault(al, i); q = int(np.floor(ag * w))
            if al == ALPHAS[0]:
                for g in GROUPS: floor[g] = max(floor[g], i - w)   # ladder_online4: nz[g].popleft() while its index < i - w
            for g in GROUPS: TH[(g, al)] = W[g].kth(max(i - w, floor[g]), q)
    for i, e in enumerate(ev):
        if i % RECAL == 0 or (i < 20000 and i % 100 == 0): recal(i)
        s, p, a, sl = B.score(e); su = {g: (-math.log(p[g]) if p[g] < 1.0 else 0.0) for g in GROUPS}
        for al in ALPHAS:
            if al not in jstart: continue
            gs = [g for g in GROUPS if su[g] > TH[(g, al)]]
            if gs: cross[al].append((tt[i], svc(e), tuple(gs)))
        for g in GROUPS:
            if su[g] > 0.0: W[g].pi.append(i); W[g].pv.append(su[g])
        B.update(a, sl)
    for al in ALPHAS:
        if al not in jstart: continue
        i0 = jstart[al]; days = max((tt[-1] - tt[i0]) / 86400.0, 1e-9); r["judge"][str(al)] = {"start_event": i0, "start_day": float((tt[i0] - tt[0]) / 86400), "days": float(days), "events": n - i0}
        lst = []
        for t, s_, gs in cross[al]:
            if lst and t - lst[-1][1] <= 3600.0: lst[-1][1] = t; lst[-1][2].add(s_); lst[-1][3].update(gs); lst[-1][4] += 1
            else: lst.append([t, t, {s_}, set(gs), 1])
        d = {"events": len(cross[al]), "incidents": len(lst), "per30": len(lst) / days * 30.0, "any_1h": sum(1 for x in lst if near_any(x[0])), "svc_1h": sum(1 for x in lst if near_svc(x[0], x[2])),
             "by_group": {g: sum(1 for x in lst if g in x[3]) for g in GROUPS}, "test_period": sum(1 for x in lst if x[0] >= tt[n_tr]) if n_tr < n else 0, "test_period_svc": sum(1 for x in lst if n_tr < n and x[0] >= tt[n_tr] and near_svc(x[0], x[2]))}
        d["per30_after_svc"] = (d["incidents"] - d["svc_1h"]) / days * 30.0; d["per30_after_any"] = (d["incidents"] - d["any_1h"]) / days * 30.0; r["inc"][f"Lu|{al}"] = d
        r["rec"][str(al)] = {"t0": int(tt[i0]), "t1": int(tt[-1]), "cross": [[int(t), sum(GBIT[g] for g in gs)] for t, _, gs in cross[al]], "incidents": [[int(x[0]), int(x[1]), int(x[4])] for x in lst]}
    print(short, n, f"{time.time() - t_wall:.0f}s", {al: jstart.get(al) for al in ALPHAS}, {k: v["incidents"] for k, v in r["inc"].items()}, flush=True); return short, r


def check(res, ref):
    """field-by-field comparison with online4.json (identities in both)"""
    out = {"identities": 0, "budgets": 0, "fields": 0, "mismatch": [], "only_here": sorted(set(res) - set(ref)), "only_ref": sorted(set(ref) - set(res))}
    for s in sorted(set(res) & set(ref)):
        a = ref[s]; b = res[s]; out["identities"] += 1
        for f in ("n", "n_train", "span_days"):
            out["fields"] += 1
            if a[f] != b[f]: out["mismatch"].append([s, None, f, a[f], b[f]])
        if sorted(a["judge"]) != sorted(b["judge"]): out["mismatch"].append([s, None, "judged budgets", sorted(a["judge"]), sorted(b["judge"])])
        for al in sorted(set(a["judge"]) & set(b["judge"])):
            out["budgets"] += 1
            for f, v in a["judge"][al].items():
                out["fields"] += 1
                if b["judge"][al].get(f) != v: out["mismatch"].append([s, al, "judge." + f, v, b["judge"][al].get(f)])
            for f, v in a["inc"][f"Lu|{al}"].items():
                out["fields"] += 1
                if b["inc"][f"Lu|{al}"].get(f) != v: out["mismatch"].append([s, al, "inc." + f, v, b["inc"][f"Lu|{al}"].get(f)])
    return out


def main(outp, refp, only):
    shorts = sorted(f.name[len("events_train_"):-len(".jsonl")] for f in D.glob("events_train_*.jsonl"))
    if only: shorts = [s for s in shorts if s in only]
    t0 = time.time()
    with Pool(NPROC) as p: res = dict(p.imap_unordered(work, sorted(shorts, key=lambda s: -(D / f"events_train_{s}.jsonl").stat().st_size), chunksize=1))
    ref = json.loads(Path(refp).read_text())
    if only: ref = {s: v for s, v in ref.items() if s in only}
    ck = check(res, ref); ck["wall_s"] = time.time() - t0
    Path(outp).write_text(json.dumps({"ids": res, "check": ck}))
    print(f"check: identities {ck['identities']}, budgets {ck['budgets']}, fields {ck['fields']}, mismatches {len(ck['mismatch'])}, only here {len(ck['only_here'])}, only in ref {len(ck['only_ref'])}; wall {ck['wall_s']:.0f}s", flush=True)
    for m in ck["mismatch"][:200]: print("MISMATCH", m, flush=True)


if __name__ == "__main__": main(sys.argv[1], sys.argv[2], set(sys.argv[3:]))
