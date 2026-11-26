#!/usr/bin/env python3
"""AS: baselines and the fixed configuration (M1, M2 unseen-only, per-group budget) at the same alert budget per identity-day.
usage: python3 aggregate_budget.py results/cont results/wr_table results/ladder"""
import collections, json, pickle, sys
from pathlib import Path
import numpy as np
C = Path(sys.argv[1]); WR = Path(sys.argv[2]); LDR = Path(sys.argv[3]); SEEDS = [42, 43, 44, 45, 46]; SETS = ["v5", "v7", "pay_struct"]; BUDGETS = (1.0 / 7.0, 1.0, 10.0); GROUPS = ("act", "tgt", "val")
man = json.loads((C / "manifest.json").read_text()); lite = json.load(open(WR / "ours_lite.json")); inv = {(st, s): r["_meta"]["in_vocab"] for st in SETS for s, r in lite[st].items()}
RAW = lambda r: r.get("raw_full_attack", r.get("raw_attack")); LAB = {"tpp3s": "TPP-3S", "deepcase": "DeepCASE", "airtag": "AIRTAG"}


def thr(cal, k):
    v = np.sort(cal)[::-1]; return v[k] if k < len(v) else -np.inf


dump = {f.stem[len("dump_"):]: pickle.loads(f.read_bytes()) for f in sorted(LDR.glob("dump_*.pkl"))}; shorts = sorted(dump)
info = {}
for s, d in dump.items():
    tt = d["tt"]; n = len(tt); info[s] = (n, max((tt[n // 2 - 1] - tt[0]) / 86400.0, 1e-9), max((tt[-1] - tt[n // 2]) / 86400.0, 1e-9))
# res[method][b][short] = (eval alerts per day, broken) ; tpr[method][b][(set, sid)] = list over seeds
ops = collections.defaultdict(lambda: collections.defaultdict(dict)); tpr = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list))); victim = {}
for s, d in dump.items():
    n, cd, ed = info[s]; h = n // 2
    for b in BUDGETS:
        k = int(np.floor(b / 3.0 * cd)); th = {g: thr(d["sc"][g][:h], k) for g in GROUPS}; hit = np.any([d["sc"][g][h:] > th[g] for g in GROUPS], 0); ops["Ours"][b][s] = (hit.sum() / ed, hit.sum() > max(2 * b * ed, 1.0))
        for key, lst in d["atk"].items():
            victim[key] = s; tpr["Ours"][b][key].append(float(np.mean([np.mean(np.any([t[g] > th[g] for g in GROUPS], 0)) for t in lst if len(t["act"])])))
for meth, lab in LAB.items():
    for sd in SEEDS:
        f = C / f"{meth}_seed{sd}_cont.json"
        if not f.exists(): print("missing", f.name); continue
        blocks = collections.defaultdict(dict)
        for r in json.load(open(f)): blocks[r["scenario_id"]][r["seed"]] = RAW(r)
        cont = {}
        for sid, bl in blocks.items():
            x = np.concatenate([np.asarray(bl[i], float) for i in sorted(bl)])
            if len(x) == man[sid]["n_use"]: cont[man[sid]["short"]] = x
        atk = {}
        for st in SETS:
            g = WR / "base" / (f"{meth}_seed{sd}_{st}" + ("_with_raw" if meth == "tpp3s" and st == "v5" else "") + ".json"); tr = collections.defaultdict(dict)
            for r in json.load(open(g)): tr[r["scenario_id"]][r["seed"]] = np.asarray(RAW(r), float)
            for sid, bl in tr.items(): atk[(st, sid)] = [bl[i] for i in sorted(bl)]
        for b in BUDGETS:
            for s, x in cont.items():
                if s not in info: continue
                n, cd, ed = info[s]; h = n // 2; th = thr(x[:h], int(np.floor(b * cd))); hit = x[h:] > th; ops[lab][b].setdefault(s, []); ops[lab][b][s].append((hit.sum() / ed, hit.sum() > max(2 * b * ed, 1.0)))
                for key, lst in atk.items():
                    if victim.get(key) == s: tpr[lab][b][key].append(float(np.mean([np.mean(a > th) for a in lst if len(a)])))
M = ["TPP-3S", "DeepCASE", "AIRTAG", "Ours"]; keys = sorted(victim, key=lambda k: (SETS.index(k[0]), -inv.get(k, 0))); out = []; js = {}
grp = lambda k: "within-range" if inv.get(k, 0) >= 0.95 else ("out-of-range" if inv.get(k, 1) <= 0.25 else "mixed")
for b in BUDGETS:
    out += [f"## budget {b:.3f} alert events per identity-day", "", "| identity (cal days, eval days) | " + " | ".join(f"{m}: eval alerts/day (budget broken)" for m in M) + " |", "|---|" + "---|" * len(M)]
    for s in shorts:
        cells = []
        for m in M:
            v = ops[m][b].get(s)
            if v is None: cells.append("--"); continue
            v = [v] if isinstance(v, tuple) else v; cells.append(f"{np.mean([x[0] for x in v]):.2f} ({sum(1 for x in v if x[1])}/{len(v)})")
        out.append(f"| {s[:26]} ({info[s][1]:.1f}, {info[s][2]:.1f}) | " + " | ".join(cells) + " |")
    brk = []
    for m in M:
        c = t = 0
        for s in shorts:
            v = ops[m][b].get(s)
            if v is None: continue
            v = [v] if isinstance(v, tuple) else v; c += sum(1 for x in v if x[1]); t += len(v)
        brk.append(f"{c}/{t}")
    out += ["| budget broken (identity x seed) | " + " | ".join(brk) + " |", "", "| scenario | victim | in-vocab | " + " | ".join(M) + " |", "|---|---|---|" + "---|" * len(M)]
    for k in keys: out.append(f"| {k[0]}:{k[1]} | {victim[k][:16]} | {inv.get(k, float('nan')):.2f} | " + " | ".join(f"{np.mean(tpr[m][b][k]):.2f}" if tpr[m][b][k] else "--" for m in M) + " |")
    out.append("")
    for g in ("within-range", "mixed", "out-of-range", "all"):
        ks = [k for k in keys if g == "all" or grp(k) == g]
        if not ks: continue
        vals = {m: float(np.mean([np.mean(tpr[m][b][k]) for k in ks if tpr[m][b][k]])) for m in M}; js[f"{b}|{g}"] = vals; out.append(f"- mean over {g} (n={len(ks)}): " + ", ".join(f"{m} {v:.3f}" for m, v in vals.items()))
    out.append("")
(LDR / "budget_summary.md").write_text("\n".join(out)); (LDR / "budget_summary.json").write_text(json.dumps(js, indent=1)); print("\n".join(out))
