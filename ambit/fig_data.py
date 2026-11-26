#!/usr/bin/env python3
"""Data for the figures (aggregates and timestamps only; no identifiers).
usage: fig_data.py <out_dir>
  growth_<short>.json : daily cumulative distinct actions and distinct (action, target kind); daily event counts   (Fig. closed behaviour, volume)
  slots_<short>.json  : per slot (group, N, D) over the full history                                                  (Fig. slot openness)
  online_<short>.json : threshold per group over time and crossing events, budget 1/7 per identity-day               (Fig. online trace)
  incidents.json      : first-time incidents (kind-reduced) with times and attribution flags, change calls per hour   (Fig. legitimate crossings)"""
import collections, json, math, pickle, re, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import ladder as LD
E = LD.E; D = LD.D; GROUPS = LD.GROUPS; K = LD.K; ts = LD.ts; svc = LD.svc
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True); KIND = re.compile(r"[0-9a-f]{8,}|\d{6,}"); KDIR = HERE.parent / "data" / "kinds"
def shorts(): return sorted(f.name[len("events_train_"):-len(".jsonl")] for f in D.glob("events_train_*.jsonl"))
def load(short):
    ev = []
    for sp in ("train", "test"):
        with (D / f"events_{sp}_{short}.jsonl").open() as fh, (KDIR / f"kinds_{sp}_{short}.txt").open() as kh:
            for line, kk in zip(fh, kh, strict=True): x = E.normalise(json.loads(line)); x["k"] = int(kk); ev.append(x)   # release: kind index from data/kinds (computed on the original identifiers, see README)
    ev.sort(key=lambda e: e["t"]); return ev


def growth_and_slots(short):
    ev = load(short); t0 = ts(ev[0]["t"]); acts = set(); kinds = set(); day = collections.OrderedDict(); B = LD.Boundary()
    for e in ev:
        d = int((ts(e["t"]) - t0) // 86400); a = e["a"]; k = (a, e["k"]); acts.add(a); kinds.add(k)
        x = day.setdefault(d, [0, 0, 0]); x[0] += 1; x[1] = len(acts); x[2] = len(kinds)
        a_, sl = LD.slots(e); B.update(a_, sl)
    (OUT / f"growth_{short}.json").write_text(json.dumps({"n": len(ev), "days": [[d] + v for d, v in day.items()]}))
    grp = {"A": "act", "E": "act", "T": "tgt", "V": "val"}
    (OUT / f"slots_{short}.json").write_text(json.dumps([[grp[s[0]], int(B.N[s]), int(B.Dn[s]), (s[2] if s[0] == "T" else -1)] for s in B.N]))
    print("growth", short, len(ev), flush=True)


def online(short, b=1.0 / 7.0):
    ev = load(short); n = len(ev); tt = np.array([ts(e["t"]) for e in ev]); B = LD.Boundary(); nz = {g: collections.deque() for g in GROUPS}; TH = None; trace = []; cross = []; started = None
    for i, e in enumerate(ev):
        if i % 1000 == 0 or (i < 20000 and i % 100 == 0):
            el = max((tt[i - 1] - tt[0]) / 86400.0, 1.0) if i > 0 else 1.0; ag = min(b / max(i / el, 1e-9), 0.5) / K; nmin = int(math.ceil(1.0 / ag)); ncal = int(math.ceil(3.0 / ag))
            if i >= nmin:
                w = min(i, ncal); q = int(np.floor(ag * w)); TH = {}
                for g in GROUPS:
                    while nz[g] and nz[g][0][0] < i - w: nz[g].popleft()
                    v = sorted((x for j, x in nz[g]), reverse=True); TH[g] = v[q] if q < len(v) else 0.0
                started = started if started is not None else float(tt[i]); trace.append([float(tt[i])] + [TH[g] for g in GROUPS] + [w])
        s, p, a, sl = B.score(e); su = {g: (-math.log(p[g]) if p[g] < 1.0 else 0.0) for g in GROUPS}
        if TH is not None:
            gs = [g for g in GROUPS if su[g] > TH[g]]
            if gs: cross.append([float(tt[i]), svc(e), gs, max(su[g] for g in gs)])
        for g in GROUPS:
            if su[g] > 0.0: nz[g].append((i, su[g]))
        B.update(a, sl)
    (OUT / f"online_{short}.json").write_text(json.dumps({"n": n, "t0": float(tt[0]), "t1": float(tt[-1]), "start": started, "trace": trace, "cross": cross}))
    print("online", short, len(cross), flush=True)


def incidents():
    import change_attr2 as CA
    calls = pickle.loads((HERE / "results" / "change" / "calls.pkl").read_bytes()); ct = np.array([c[0] for c in calls], float); bys = collections.defaultdict(list)
    for t, s in calls: bys[s].append(t)
    bys = {s: np.array(v) for s, v in bys.items()}
    def lag(t, svcs=None):
        best = np.inf
        for arr in ([ct] if svcs is None else [bys[s] for s in svcs if s in bys]):
            j = np.searchsorted(arr, t, "right") - 1
            if j >= 0: best = min(best, t - arr[j])
        return best
    out = {"calls_per_hour": collections.Counter(int(t // 3600) for t in ct), "ids": {}}
    for s in shorts():
        _, inc, hours = CA.scan(s)
        out["ids"][s] = {"hours": [min(hours), max(hours)] if hours else None, "n_active_hours": len(hours), "inc": [[i["t"], i["n"], sorted(i["kinds"]), lag(i["t"]), lag(i["t"], i["svc"])] for i in inc]}
    out["calls_per_hour"] = sorted(out["calls_per_hour"].items()); (OUT / "incidents.json").write_text(json.dumps(out, default=float)); print("incidents done", flush=True)


def job(x):
    kind, s = x
    if kind == "g": growth_and_slots(s)
    elif kind == "o": online(s)
    else: incidents()


if __name__ == "__main__":
    S = sorted(shorts(), key=lambda s: -(D / f"events_train_{s}.jsonl").stat().st_size)
    jobs = [("o", "app-platform-role"), ("o", "service-role-ecs"), ("o", "ecs-task-exec-role"), ("i", None)] + [("g", s) for s in S]
    with Pool(8) as p: p.map(job, jobs, chunksize=1)
