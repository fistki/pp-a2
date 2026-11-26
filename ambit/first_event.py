#!/usr/bin/env python3
"""X9: first-event detection at equal alert budgets (fixed-boundary protocol), from the stored scores used in aggregate_budget.py.
usage: python3 first_event.py results/cont results/wr_table results/ladder"""
import collections, json, pickle, sys
from pathlib import Path
import numpy as np
C = Path(sys.argv[1]); WR = Path(sys.argv[2]); LDR = Path(sys.argv[3]); SEEDS = [42, 43, 44, 45, 46]; SETS = ["v5", "v7", "pay_struct"]; GROUPS = ("act", "tgt", "val"); BUD = (1.0 / 7.0, 1.0)
man = json.loads((C / "manifest.json").read_text()); RAW = lambda r: r.get("raw_full_attack", r.get("raw_attack"))
def thr(cal, k):
    v = np.sort(cal)[::-1]; return v[k] if k < len(v) else -np.inf
dump = {f.stem[len("dump_"):]: pickle.loads(f.read_bytes()) for f in sorted(LDR.glob("dump_*.pkl"))}; info = {}; victim = {}
res = collections.defaultdict(lambda: collections.defaultdict(list))   # res[(method, b)][scenario] = (first-event hit, within-3 hit) per trial
for s, d in dump.items():
    tt = d["tt"]; n = len(tt); h = n // 2; cd = max((tt[h - 1] - tt[0]) / 86400.0, 1e-9); info[s] = (n, cd)
    for b in BUD:
        k = int(np.floor(b / 3.0 * cd)); th = {g: thr(d["sc"][g][:h], k) for g in GROUPS}
        for key, lst in d["atk"].items():
            victim[key] = s
            for t in lst:
                if not len(t["act"]): continue
                hit = np.any([t[g] > th[g] for g in GROUPS], 0); res[("Ambit", b)][key].append((bool(hit[0]), bool(hit[:3].any())))
LAB = {"tpp3s": "TPP-3S", "deepcase": "DeepCASE", "airtag": "AIRTAG"}
for meth, lab in LAB.items():
    for sd in SEEDS:
        blocks = collections.defaultdict(dict)
        for r in json.load(open(C / f"{meth}_seed{sd}_cont.json")): blocks[r["scenario_id"]][r["seed"]] = RAW(r)
        cont = {}
        for sid, bl in blocks.items():
            x = np.concatenate([np.asarray(bl[i], float) for i in sorted(bl)])
            if len(x) == man[sid]["n_use"]: cont[man[sid]["short"]] = x
        for st in SETS:
            g = WR / "base" / (f"{meth}_seed{sd}_{st}" + ("_with_raw" if meth == "tpp3s" and st == "v5" else "") + ".json")
            for r in json.load(open(g)):
                key = (st, r["scenario_id"]); s = victim.get(key)
                if s is None or s not in cont: continue
                a = np.asarray(RAW(r), float)
                if not len(a): continue
                x = cont[s]; n, cd = info[s]
                for b in BUD:
                    th = thr(x[: n // 2], int(np.floor(b * cd))); res[(lab, b)][key].append((bool(a[0] > th), bool((a[:3] > th).any())))
out = {}
for (m, b), d in sorted(res.items()):
    f1 = np.mean([np.mean([x[0] for x in v]) for v in d.values()]); f3 = np.mean([np.mean([x[1] for x in v]) for v in d.values()]); out[f"{m}|{b}"] = (float(f1), float(f3), len(d))
    print(f"{m:9s} b={b:.3f}  first event {f1:.3f}  within first three {f3:.3f}  scenarios {len(d)}")
(LDR / "first_event.json").write_text(json.dumps(out, indent=1))
