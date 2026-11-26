#!/usr/bin/env python3
"""Foreign-target set T1 matched on (service, eventName) instead of eventName only.

Why: ladder_online4.py lines 45-58 take as T1 events of other identities whose eventName the victim issues and whose
(eventName, target) the victim never used. A policy check found that 405 of the 3,747 T1 events belong to another service
than the victim's calls of that name (e.g. API Gateway GetResources for a victim whose GetResources is the tagging API).

What this script does, per identity, in one online pass with the boundary updates, recalibration schedule and budgets of
ladder_online4.py (per identity-day budgets 1/30, 1/7, 1/3, 1, 3, 10; thresholds as in ladder_online5.py, np.partition
instead of sorting, same window):
  T1     : the original set, rebuilt exactly as ladder_online4.py (same files, filters, random.Random(0) draw).
           The checkpoints are drawn from that same generator right after it, as in ladder_online4.py, so they are the
           20 checkpoints of online4 (and of ladder_ablate.py, which draws them the same way).
  T1new  : same rules with the action key (service, eventName), service = first label of eventSource (ladder.svc):
           an event of another identity qualifies if the victim issues the same (service, eventName) and never used the
           same (service, eventName, target); at most 200 per (other identity, service, eventName); the same round-robin
           draw with its own random.Random(0).
  scenarios: the fair-stream scenario sets of ladder_online4.py, scored only to check that the boundary state at every
           checkpoint is the one of online4.
  The poisoning step of ladder_online4.py (absorb a set into the boundary and revert it, at budgets 1/7 and 1, first
  scenario then T1) is replayed with the original T1, so that the boundary state follows online4; its rates are not
  recomputed. A slot that freezes during that step (CAPD) would make the revert inexact; such events are counted.
Detection at each checkpoint (fraction of the set's events with any group above its threshold, as online4):
  full Ambit, groups act/tgt/val, budgets ALPHAS, for every set;
  action group only (ladder_ablate.py act_only: one group, rate b / volume, own calibration window), budgets 1/7 and 1,
  for T1 and T1new.
Ambit itself is unchanged: the action slot is keyed on eventName only.
Output (raw identity names; de-identify before writing summaries, see online6_table.py): ids[short] with n, t1 statistics,
det["<set>|Lu|<al>"] and det["<set>|act|<b>"] = [mean, min, checkpoints], freeze count; check against online4.json (all
det keys) and ablate.json (act_only and full det_t1).
 usage: ladder_online6.py <out.json> <online4.json> <ablate.json> [short ...]"""
import collections, json, math, os, random, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import idorder   # release: bins sort in the order of the original identity names (see idorder.py)
import ladder as LD
E = LD.E; D = LD.D; GROUPS = LD.GROUPS; K = LD.K; ts = LD.ts; svc = LD.svc
ALPHAS = (1.0 / 30.0, 1.0 / 7.0, 1.0 / 3.0, 1.0, 3.0, 10.0); POIS = (1.0 / 7.0, 1.0)   # as ladder_online4.py
ABL = (1.0 / 7.0, 1.0)                                                                 # act_only budgets, as ladder_ablate.py
RECAL = 1000; NCHK = 20
NPROC = int(os.environ.get("NPROC", "6"))


class Win:
    """nonzero scores of one group in event order (index, score); as ladder_online5.py"""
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


def draw(by, rng):
    """ladder_online4.py lines 54-57"""
    t1 = []; keys = sorted(by, key=idorder.key); rng.shuffle(keys); i = 0
    while keys and len(t1) < 200 and i < 4000:
        k = keys[i % len(keys)]; i += 1
        if by[k]: t1.append(by[k].pop(rng.randrange(len(by[k]))))
    return t1


def lu(p): return -math.log(p) if p < 1.0 else 0.0


def work(short):
    t_wall = time.time(); rng = random.Random(0)
    ev = []
    for sp in ("train", "test"):
        with (D / f"events_{sp}_{short}.jsonl").open() as fh:
            for line in fh: ev.append(E.normalise(json.loads(line)))
        if sp == "train": n_tr = len(ev)
    n = len(ev); tt = np.array([ts(e["t"]) for e in ev]); o = np.argsort(tt, kind="stable"); ev = [ev[i] for i in o]; tt = tt[o]
    r = {"n": n, "n_train": n_tr, "t1": {}, "det": {}, "judge": {}, "judge_act": {}, "freeze": 0}
    if n < 100: return short, r
    # attack sets (ladder_online4.py lines 37-44)
    atk = {}
    for tag, dname in LD.SETS.items():
        for g_ in sorted((HERE / "results" / dname).glob("*.json")):
            if g_.name == "manifest.json": continue
            b = json.loads(g_.read_text())
            if b["short"] != short: continue
            a_ = [E.normalise(e) for tr in b["trials"][:2] for e, f in zip(tr["events"], tr["is_attack"]) if f]
            if a_: atk[f"{tag}|{g_.stem}"] = a_
    # T1 (lines 45-58) and T1new, one pass over the other identities' test files
    known = {(e["a"], e["r"]) for e in ev}; acts = {e["a"] for e in ev}
    known_s = {(svc(e), e["a"], e["r"]) for e in ev}; acts_s = {(svc(e), e["a"]) for e in ev}
    by = collections.defaultdict(list); bys = collections.defaultdict(list)
    for f in sorted(D.glob("events_test_*.jsonl")):
        u = f.name[len("events_test_"):-len(".jsonl")]
        if u == short: continue
        with f.open() as fh:
            for i, line in enumerate(fh):
                if i >= 100000: break
                e = E.normalise(json.loads(line))
                if e["a"] in acts and (e["a"], e["r"]) not in known and len(by[(u, e["a"])]) < 200: by[(u, e["a"])].append(e)
                s = svc(e)
                if (s, e["a"]) in acts_s and (s, e["a"], e["r"]) not in known_s and len(bys[(u, s, e["a"])]) < 200: bys[(u, s, e["a"])].append(e)
    pool = {"T1": (len(by), sum(len(v) for v in by.values())), "T1new": (len(bys), sum(len(v) for v in bys.values()))}
    t1 = draw(by, rng)
    chk = set(rng.sample(range(n // 5, n), min(NCHK, n - n // 5)))   # line 60: same generator, right after the T1 draw
    t1n = draw(bys, random.Random(0))
    if t1: atk["T1"] = t1
    for nm, st_ in (("T1", t1), ("T1new", t1n)):
        r["t1"][nm] = {"events": len(st_), "bins": pool[nm][0], "candidates": pool[nm][1],
                       "svc_mismatch": sum(1 for x in st_ if (svc(x), x["a"]) not in acts_s),        # service differs from all the victim's calls of that name
                       "name_target_known": sum(1 for x in st_ if (x["a"], x["r"]) in known),     # would be excluded by the (eventName, target) rule
                       "actions": len({(svc(x), x["a"]) for x in st_}), "services": len({svc(x) for x in st_})}
    r["chk"] = sorted(chk)
    sets = dict(atk)
    if t1n: sets["T1new"] = t1n
    first_sc = next((nm for nm in sorted(atk) if nm != "T1"), None)
    B = LD.Boundary(); W = {g: Win() for g in GROUPS}; floor = {g: 0 for g in GROUPS}; TH = {}; jstart = {}
    fa = {b: 0 for b in ABL}; THa = {}; ja = {}; det = collections.defaultdict(list)

    def recal(i):
        el = max((tt[i - 1] - tt[0]) / 86400.0, 1.0) if i > 0 else 1.0; rho = i / el
        for g in GROUPS: W[g].flush()
        for al in ALPHAS:   # ladder_online4.py recal, as ladder_online5.py
            a_ev = min(al / max(rho, 1e-9), 0.5); ag = a_ev / K; nmin = int(math.ceil(1.0 / ag)); ncal = int(math.ceil(3.0 / ag))
            if i < nmin: continue
            w = min(i, ncal); jstart.setdefault(al, i); q = int(np.floor(ag * w))
            if al == ALPHAS[0]:
                for g in GROUPS: floor[g] = max(floor[g], i - w)
            for g in GROUPS: TH[(g, al)] = W[g].kth(max(i - w, floor[g]), q)
        for b in ABL:       # ladder_ablate.py recal for act_only: k = 1, its deque pruned below i - w at every recal
            a_ev = min(b / max(rho, 1e-9), 0.5); ag = a_ev / 1; nmin = int(math.ceil(1.0 / ag)); ncal = int(math.ceil(3.0 / ag))
            if i < nmin: continue
            w = min(i, ncal); q = int(np.floor(ag * w)); ja.setdefault(b, i); fa[b] = max(fa[b], i - w); THa[b] = W["act"].kth(fa[b], q)

    for i, e in enumerate(ev):
        if i % RECAL == 0 or (i < 20000 and i % 100 == 0): recal(i)
        s, p, a, sl = B.score(e); su = {g: lu(p[g]) for g in GROUPS}
        if i in chk:
            for name, at in sets.items():
                pp_ = [B.score(x)[1] for x in at]
                for al in ALPHAS:
                    if al not in jstart: continue
                    det[(name, "Lu", al)].append(float(np.mean([any(lu(pp[g]) > TH[(g, al)] for g in GROUPS) for pp in pp_])))
                if name in ("T1", "T1new"):
                    for b in ABL:
                        if b not in ja: continue
                        det[(name, "act", b)].append(float(np.mean([lu(pp["act"]) > THa[b] for pp in pp_])))
            if first_sc and "T1" in atk:   # replay of the boundary updates of the poisoning step (lines 89-119), original T1
                for X in (first_sc, "T1"):
                    for al in POIS:
                        if al not in jstart: continue
                        log_ = []
                        for x in atk[X]:
                            a2, sl2 = LD.slots(x); pre = []
                            for g, slot, ident in sl2:
                                c_ = B.cnt.get(slot, 0); pre.append((slot, ident, slot in B.N, None if c_ is None else (c_ != 0 and ident in c_)))
                            B.update(a2, sl2); log_.append((a2, pre))
                            r["freeze"] += sum(1 for slot, _, _, had in pre if had is not None and B.cnt.get(slot, 0) is None)
                        for a2, pre in reversed(log_):
                            B.na[a2] -= 1
                            if B.na[a2] <= 0: del B.na[a2]
                            for slot, ident, had_slot, had_ident in reversed(pre):
                                B.N[slot] -= 1; c_ = B.cnt.get(slot, 0)
                                if c_ is not None and c_ != 0 and had_ident is not None:
                                    c_[ident] -= 1
                                    if c_[ident] <= 0: del c_[ident]; B.Dn[slot] -= 1
                                if B.N[slot] <= 0:
                                    del B.N[slot]; B.cnt.pop(slot, None); B.Dn.pop(slot, None)
        for g in GROUPS:
            if su[g] > 0.0: W[g].pi.append(i); W[g].pv.append(su[g])
        B.update(a, sl)
    r["judge"] = {str(al): jstart[al] for al in ALPHAS if al in jstart}; r["judge_act"] = {str(b): ja[b] for b in ABL if b in ja}
    r["det"] = {f"{name}|{k}|{al}": (float(np.mean(v)), float(np.min(v)), len(v)) for (name, k, al), v in det.items()}
    print(short, n, f"{time.time() - t_wall:.0f}s", {k: v["events"] for k, v in r["t1"].items()}, "freeze", r["freeze"], flush=True); return short, r


def check(res, o4, ab):
    """online4.json: every det key (scenarios and T1, full Ambit) must be equal; ablate.json: det_t1 of act_only and full"""
    out = {"o4_keys": 0, "o4_mismatch": [], "o4_missing": [], "o4_extra": [], "ab_values": 0, "ab_mismatch": [], "ab_maxdiff": 0.0, "freeze": {}}
    for s in sorted(res):
        out["freeze"][s] = res[s]["freeze"]; mine = res[s]["det"]; ref = o4.get(s, {}).get("det", {})
        for k, v in ref.items():
            out["o4_keys"] += 1
            if k not in mine: out["o4_missing"].append([s, k]); continue
            if [float(x) for x in mine[k]] != [float(x) for x in v]: out["o4_mismatch"].append([s, k, list(v), list(mine[k])])
        out["o4_extra"] += [[s, k] for k in mine if "|Lu|" in k and not k.startswith("T1new|") and k not in ref]
        for var, kind in (("act_only", "act"), ("full", "Lu")):
            for b in ABL:
                x = ab.get(s, {}).get("res", {}).get(f"{var}|{b}")
                ref_v = None if x is None else x["det_t1"]; my = mine.get(f"T1|{kind}|{b}"); my_v = None if my is None else my[0]
                out["ab_values"] += 1
                if (ref_v is None) != (my_v is None) or (ref_v is not None and ref_v != my_v): out["ab_mismatch"].append([s, var, b, ref_v, my_v])
                if ref_v is not None and my_v is not None: out["ab_maxdiff"] = max(out["ab_maxdiff"], abs(ref_v - my_v))
    return out


def main(outp, o4p, abp, only):
    shorts = sorted(f.name[len("events_train_"):-len(".jsonl")] for f in D.glob("events_train_*.jsonl"))
    if only: shorts = [s for s in shorts if s in only]
    t0 = time.time()
    with Pool(NPROC) as p: res = dict(p.imap_unordered(work, sorted(shorts, key=lambda s: -(D / f"events_train_{s}.jsonl").stat().st_size), chunksize=1))
    res = json.loads(json.dumps(res))   # tuples -> lists, floats through the same JSON round trip as online4.json
    ck = check(res, json.loads(Path(o4p).read_text()), json.loads(Path(abp).read_text())); ck["wall_s"] = time.time() - t0
    Path(outp).write_text(json.dumps({"ids": res, "check": ck}))
    print(f"check online4: det keys {ck['o4_keys']}, mismatches {len(ck['o4_mismatch'])}, missing {len(ck['o4_missing'])}, extra {len(ck['o4_extra'])}; "
          f"ablate det_t1: values {ck['ab_values']}, mismatches {len(ck['ab_mismatch'])}, max |diff| {ck['ab_maxdiff']:.3g}; "
          f"freeze events {sum(ck['freeze'].values())}; wall {ck['wall_s']:.0f}s", flush=True)
    for m in (ck["o4_mismatch"] + ck["o4_missing"] + ck["ab_mismatch"])[:100]: print("MISMATCH", m, flush=True)


if __name__ == "__main__": main(sys.argv[1], sys.argv[2], sys.argv[3], set(sys.argv[4:]))
