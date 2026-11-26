#!/usr/bin/env python3
"""X7: module alternatives of the fixed configuration under one protocol (online over the full history, budgets 1/7 and 1 per identity-day).
Variants are computed in one pass per identity, each with its own calibration state:
  full     : groups act/tgt/val, unseen identifiers scored by openness, per-identity rate b / volume, all scores enter calibration
  act_only : only the action group (M1 reduced to the action slots)
  verbatim : unseen identifier scored -log(0.5/(N_s+1)) whatever the slot's openness (M2 without openness)
  freq     : with the rarity of used identifiers (M2 with the frequency term)
  merged   : one score = max over groups, one threshold at the whole rate (M3 without separate groups)
  uniform  : the same per-event rate 0.001 for every identity, groups separate (M3 without the per-identity budget)
  excl     : crossing scores kept out of calibration (M5 variant)
Attribution (M4) is applied afterwards to the incidents of every variant (same service, 1 h).
 usage: ladder_ablate.py <out.json>"""
import collections, json, math, pickle, random, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import idorder   # release: bins sort in the order of the original identity names (see idorder.py)
import ladder as LD
E = LD.E; D = LD.D; GROUPS = LD.GROUPS; ts = LD.ts; svc = LD.svc
BUDGETS = (1.0 / 7.0, 1.0); VARS = ("full", "act_only", "verbatim", "freq", "merged", "uniform", "excl"); NCHK = 20; RECAL = 1000


def score(B, e):
    """returns per group: unseen-only (openness), with frequency, verbatim-unseen"""
    a, sl = LD.slots(e); su = {g: 0.0 for g in GROUPS}; sf = {g: 0.0 for g in GROUPS}; sv = {g: 0.0 for g in GROUPS}
    for g, slot, ident in sl:
        N = B.N.get(slot, 0)
        if N == 0:
            x = -math.log(0.5 / (B.na.get(a, 0) + 1.0)); u = f = v = x
        else:
            c = B.cnt[slot]; pn = (B.Dn[slot] + 0.5) / (N + 1.0)
            if c is None or ident not in c: u = f = -math.log(pn); v = -math.log(0.5 / (N + 1.0))
            else: u = 0.0; v = 0.0; f = min(-math.log((c[ident] + 0.5) / (N + 1.0)), -math.log(pn))
        if u > su[g]: su[g] = u
        if f > sf[g]: sf[g] = f
        if v > sv[g]: sv[g] = v
    return a, sl, su, sf, sv


def groups_of(var):
    return ("act",) if var == "act_only" else (("all",) if var == "merged" else GROUPS)


def scores_for(var, su, sf, sv):
    if var == "freq": return sf
    if var == "verbatim": return sv
    if var == "merged": return {"all": max(su.values())}
    if var == "act_only": return {"act": su["act"]}
    return su


def work(short):
    rng = random.Random(0); calls = pickle.loads((HERE / "results" / "change" / "calls.pkl").read_bytes()); bys = collections.defaultdict(list)
    for t, s in calls: bys[s].append(t)
    bys = {s: np.array(v, float) for s, v in bys.items()}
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
    n = len(ev); tt = np.array([ts(e["t"]) for e in ev]); o = np.argsort(tt, kind="stable"); ev = [ev[i] for i in o]; tt = tt[o]; r = {"n": n, "res": {}}
    if n < 100: return short, r
    atk = {}
    for tag, dname in LD.SETS.items():
        for g_ in sorted((HERE / "results" / dname).glob("*.json")):
            if g_.name == "manifest.json": continue
            b = json.loads(g_.read_text())
            if b["short"] != short: continue
            a_ = [E.normalise(e) for tr in b["trials"][:2] for e, f in zip(tr["events"], tr["is_attack"]) if f]
            if a_: atk[f"{tag}|{g_.stem}"] = a_
    known = {(e["a"], e["r"]) for e in ev}; acts = {e["a"] for e in ev}; by = collections.defaultdict(list)
    for f in sorted(D.glob("events_test_*.jsonl")):
        u = f.name[len("events_test_"):-len(".jsonl")]
        if u == short: continue
        with f.open() as fh:
            for i, line in enumerate(fh):
                if i >= 100000: break
                e = E.normalise(json.loads(line))
                if e["a"] in acts and (e["a"], e["r"]) not in known and len(by[(u, e["a"])]) < 200: by[(u, e["a"])].append(e)
    t1 = []; keys = sorted(by, key=idorder.key); rng.shuffle(keys); i = 0
    while keys and len(t1) < 200 and i < 4000:
        k = keys[i % len(keys)]; i += 1
        if by[k]: t1.append(by[k].pop(rng.randrange(len(by[k]))))
    if t1: atk["T1"] = t1
    chk = set(rng.sample(range(n // 5, n), min(NCHK, n - n // 5)))
    CFG = [(v, b) for v in VARS for b in (BUDGETS if v != "uniform" else (None,))]
    st = {c: {"nz": {g: collections.deque() for g in groups_of(c[0])}, "TH": None, "start": None, "cross": [], "det": collections.defaultdict(list)} for c in CFG}
    B = LD.Boundary()
    def recal(i):
        el = max((tt[i - 1] - tt[0]) / 86400.0, 1.0) if i > 0 else 1.0; rho = i / el
        for c in CFG:
            v, b = c; G = groups_of(v); k = len(G)
            a_ev = 0.001 if v == "uniform" else min(b / max(rho, 1e-9), 0.5); ag = a_ev / k; nmin = int(math.ceil(1.0 / ag)); ncal = int(math.ceil(3.0 / ag))
            if i < nmin: continue
            S = st[c]; w = min(i, ncal); q = int(np.floor(ag * w)); S["start"] = S["start"] if S["start"] is not None else i; TH = {}
            for g in G:
                d = S["nz"][g]
                while d and d[0][0] < i - w: d.popleft()
                vals = sorted((x for j, x in d), reverse=True); TH[g] = vals[q] if q < len(vals) else 0.0
            S["TH"] = TH
    for i, e in enumerate(ev):
        if i % RECAL == 0 or (i < 20000 and i % 100 == 0): recal(i)
        a, sl, su, sf, sv = score(B, e)
        for c in CFG:
            S = st[c]; sc = scores_for(c[0], su, sf, sv); hit = False
            if S["TH"] is not None:
                gs = [g for g in sc if sc[g] > S["TH"][g]]
                if gs: S["cross"].append((float(tt[i]), svc(e))); hit = True
            for g, x in sc.items():
                if x > 0.0 and not (c[0] == "excl" and hit): S["nz"][g].append((i, x))
        if i in chk:
            sco = {name: [score(B, x) for x in at] for name, at in atk.items()}
            for c in CFG:
                S = st[c]
                if S["TH"] is None: continue
                for name, lst in sco.items():
                    S["det"][name].append(float(np.mean([any(x > S["TH"][g] for g, x in scores_for(c[0], su_, sf_, sv_).items()) for _, _, su_, sf_, sv_ in lst])))
        B.update(a, sl)
    for c in CFG:
        S = st[c]
        if S["start"] is None: continue
        i0 = S["start"]; days = max((tt[-1] - tt[i0]) / 86400.0, 1e-9); lst = []
        for t, s_ in S["cross"]:
            if lst and t - lst[-1][1] <= 3600.0: lst[-1][1] = t; lst[-1][2].add(s_)
            else: lst.append([t, t, {s_}])
        expl = sum(1 for x in lst if near_svc(x[0], x[2]))
        sc_ = [np.mean(v) for k, v in S["det"].items() if k != "T1"]; t1_ = S["det"].get("T1")
        r["res"][f"{c[0]}|{c[1]}"] = {"days": days, "incidents": len(lst), "explained": expl, "det_scen": float(np.mean(sc_)) if sc_ else None, "det_t1": float(np.mean(t1_)) if t1_ else None}
    print(short, n, flush=True); return short, r


def main(outp):
    shorts = sorted(f.name[len("events_train_"):-len(".jsonl")] for f in D.glob("events_train_*.jsonl"))
    with Pool(8) as p: res = dict(p.map(work, sorted(shorts, key=lambda s: -(D / f"events_train_{s}.jsonl").stat().st_size), chunksize=1))
    Path(outp).write_text(json.dumps(res, indent=1)); L = ["| variant | budget | judged | incidents (after attribution) | within 2x budget | detection: scenarios | detection: foreign-target |", "|---|---|---|---|---|---|---|"]
    for v in VARS:
        for b in (BUDGETS if v != "uniform" else (None,)):
            key = f"{v}|{b}"; J = [s for s in res if key in res[s]["res"]]; inc = sum(res[s]["res"][key]["incidents"] for s in J); ex = sum(res[s]["res"][key]["explained"] for s in J)
            ok = sum(1 for s in J if (b is None) or (res[s]["res"][key]["incidents"] - res[s]["res"][key]["explained"]) / res[s]["res"][key]["days"] * 30.0 <= 60.0 * b)
            ds = [res[s]["res"][key]["det_scen"] for s in J if res[s]["res"][key]["det_scen"] is not None]; dt = [res[s]["res"][key]["det_t1"] for s in J if res[s]["res"][key]["det_t1"] is not None]
            L.append(f"| {v} | {'0.1% per event' if b is None else format(b, '.3f')} | {len(J)} | {inc} ({inc - ex}) | {ok}/{len(J)} | {np.mean(ds) if ds else float('nan'):.3f} (n={len(ds)}) | {np.mean(dt) if dt else float('nan'):.3f} (n={len(dt)}) |")
    Path(outp).with_suffix(".md").write_text("\n".join(L)); print("\n".join(L))


if __name__ == "__main__": main(sys.argv[1])
