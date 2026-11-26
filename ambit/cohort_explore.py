#!/usr/bin/env python3
"""AB: is there signal in other uses of the peer-group concept? (provenance of targets/values, co-movement with peers)

usage: cohort_explore.py scan            # pass 1, per-identity first-seen tables (parallel) -> results/cohort_explore/fs_<short>.pkl
       cohort_explore.py report <out.json>"""
import collections, json, math, pickle, sys, zlib
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "output" / "sub_nhi_check" / "all_nhi_v2"; OUT = HERE / "results" / "cohort_explore"; OUT.mkdir(parents=True, exist_ok=True)
VCAP = 500; BURN = 14 * 86400.0; MIN_TEST = 2000
SETS = {"v5": "fair_streams_v5", "v7": "fair_streams", "pay_struct": "fair_streams_pay_struct"}


def pt(s): return datetime.fromisoformat(s[:-1] + "+00:00").timestamp() if s.endswith("Z") else datetime.fromisoformat(s).timestamp()
def vh(v): return zlib.crc32(json.dumps(v, sort_keys=True, default=str).encode())
def shorts(): return sorted(f.name[len("events_train_"):-len(".jsonl")] for f in DATA.glob("events_train_*.jsonl"))


def vkeys(a, rp):
    if not isinstance(rp, dict): return []
    return [(a, k, vh(v)) for j, (k, v) in enumerate(rp.items()) if j < 16]


def scan(short):
    fa = {}; fr = {}; far = {}; fv = {}; nv = collections.Counter(); capped = set()
    days = collections.Counter(); hours = collections.Counter(); nov = []; new_test = []; n_test = 0; t0 = None; disorder = 0; last = -1e18
    tr = {"a": set(), "s": set(), "r": set()}; n_train = 0
    for split in ("train", "test"):
        with (DATA / f"events_{split}_{short}.jsonl").open() as fh:
            for line in fh:
                e = json.loads(line); t = pt(e["t"]); a = e.get("a") or ""; r = e.get("r") or ""; rp = e.get("rp") or {}
                if t < last: disorder += 1
                last = max(last, t)
                if t0 is None: t0 = t
                days[int(t // 86400)] += 1; hours[int(t // 3600)] += 1
                na = a not in fa; nr = r not in fr; nar = (a, r) not in far; newv = []
                for key in vkeys(a, rp):
                    ak = key[:2]
                    if ak in capped: continue
                    if key not in fv:
                        fv[key] = t; nv[ak] += 1; newv.append(key)
                        if nv[ak] > VCAP: capped.add(ak)
                if na: fa[a] = t
                if nr: fr[r] = t
                if nar: far[(a, r)] = t
                if (na or nar) and t - t0 > BURN: nov.append(t)
                if split == "train":
                    n_train += 1; tr["a"].add(a); tr["s"].add(e.get("s") or ""); tr["r"].add(r)
                else:
                    n_test += 1
                    if na or nr or nar or newv: new_test.append((t, na, r if nr else None, (a, r) if nar else None, [k for k in newv if k[:2] not in capped]))
    out = {"short": short, "fa": fa, "fr": fr, "far": far, "fv": fv, "capped": capped, "days": days, "hours": hours, "nov": nov, "new_test": new_test,
           "n_test": n_test, "n_train": n_train, "train": tr, "disorder": disorder, "t0": t0}
    (OUT / f"fs_{short}.pkl").write_bytes(pickle.dumps(out)); print(short, n_train, n_test, "nov", len(nov), "new_test", len(new_test), "capped", len(capped), "disorder", disorder, flush=True)


def jac(x, y): return len(x & y) / max(len(x | y), 1)


def cohorts(D):
    S = sorted(D); cj = json.loads((HERE / "results" / "cohort_assignments.json").read_text()); name = [x.split("/")[-1] for x in cj["nhi_list"]]
    hard = {}
    for n, h in zip(name, cj["hard"]):
        m = [s for s in S if s == n] or [s for s in S if n.startswith(s) or s.startswith(n)]   # release: exact name first, a public name can be a prefix of another
        if len(m) == 1: hard[m[0]] = h
        else: print("cohort name unmatched", n, m)
    K = {"K1": {s: [u for u in S if u != s and hard.get(u) == hard.get(s)] for s in S}, "K0": {s: [u for u in S if u != s] for s in S}}
    for nm, fld, th in (("K2", "a", 0.2), ("K3", "s", 0.5), ("K4", "r", 0.05)):
        K[nm] = {}
        for s in S:
            c = sorted(((jac(D[s]["train"][fld], D[u]["train"][fld]), u) for u in S if u != s), reverse=True)
            K[nm][s] = [u for j, u in c[:3] if j >= th]
    return K


def cat(D, K, v, kind, x, t):
    """S / P / O / N for item x of kind (fr, far, fv) at time t for identity v under peer map K"""
    if D[v][kind].get(x, 1e18) < t: return "S"
    peers = set(K[v]); known = [u for u in D if u != v and D[u][kind].get(x, 1e18) < t]
    if any(u in peers for u in known): return "P"
    return "O" if known else "N"


RANK = {"S": 0, "P": 1, "O": 2, "N": 3}


def report(outp):
    D = {s: pickle.loads((OUT / f"fs_{s}.pkl").read_bytes()) for s in shorts()}; S = sorted(D); K = cohorts(D); KN = ["K1", "K2", "K3", "K4", "K0"]
    big = [s for s in S if D[s]["n_test"] >= MIN_TEST]; js = {"peers": {k: K[k] for k in KN}, "big": big}; L = []
    L += ["## peers per definition", ""] + [f"- {k}: " + "; ".join(f"{s[:22]} <- {[u[:14] for u in K[k][s]]}" for s in S) for k in KN if k != "K0"] + [""]
    # ---------------- B1 benign
    ben = {k: {} for k in KN}
    for k in KN:
        for v in S:
            c = {kind: collections.Counter() for kind in ("r", "ar", "val")}; n = D[v]["n_test"]
            for t, na, r, ar, newv in D[v]["new_test"]:
                if r is not None: c["r"][cat(D, K[k], v, "fr", r, t)] += 1
                if ar is not None: c["ar"][cat(D, K[k], v, "far", ar, t)] += 1
                if newv: c["val"][max((cat(D, K[k], v, "fv", x, t) for x in newv), key=RANK.get)] += 1
            ben[k][v] = {kind: {"n": n, **{q: c[kind][q] for q in "PON"}} for kind in c}
    js["B1_benign"] = ben
    # ---------------- B1 attack (category C events)
    atk = {k: {} for k in KN}
    for tag, dname in SETS.items():
        for g in sorted((HERE / "results" / dname).glob("*.json")):
            if g.name == "manifest.json": continue
            b = json.loads(g.read_text()); v = b["short"]
            if v not in D: print("victim missing", v); continue
            cc = {k: {kind: collections.Counter() for kind in ("r", "ar", "val")} for k in KN}; nC = 0; nAll = 0
            for tr in b["trials"]:
                for e, f in zip(tr["events"], tr["is_attack"]):
                    if not f: continue
                    nAll += 1; t = pt(e["t"]); a = e.get("a") or ""; r = e.get("r") or ""; rp = e.get("rp") or {}
                    if D[v]["fa"].get(a, 1e18) >= t: continue
                    nC += 1
                    vk = [x for x in vkeys(a, rp) if x[:2] not in D[v]["capped"]]
                    for k in KN:
                        cc[k]["r"][cat(D, K[k], v, "fr", r, t)] += 1; cc[k]["ar"][cat(D, K[k], v, "far", (a, r), t)] += 1
                        cc[k]["val"][max((cat(D, K[k], v, "fv", x, t) for x in vk), key=RANK.get) if vk else "S"] += 1
            for k in KN: atk[k][f"{tag}|{g.stem}"] = {"victim": v, "nC": nC, "nAll": nAll, **{kind: dict(cc[k][kind]) for kind in cc[k]}}
    js["B1_attack"] = atk
    L += ["## B1. provenance of targets and values (S self / P peers only / O non-peers only / N nobody)", ""]
    for kind, lab in (("ar", "(a, r)"), ("r", "r"), ("val", "value")):
        L += [f"### {lab}", "", "| K | benign self-new rate (median, big ids) | benign: P share of self-new (median) | benign O+N rate (median) | benign O rate <= 0.1% (ids) | attack C: self-new rate | attack C: P share of self-new | attack C: O+N rate | attack C: O rate |", "|---|---|---|---|---|---|---|---|---|"]
        for k in KN:
            sn = []; ps = []; on = []; orate = []
            for v in big:
                x = ben[k][v][kind]; tot = x["P"] + x["O"] + x["N"]; sn.append(tot / x["n"]); on.append((x["O"] + x["N"]) / x["n"]); orate.append(x["O"] / x["n"])
                if tot: ps.append(x["P"] / tot)
            a_sn = []; a_ps = []; a_on = []; a_o = []
            for sid, x in atk[k].items():
                if x["nC"] == 0: continue
                c = x[kind]; tot = c.get("P", 0) + c.get("O", 0) + c.get("N", 0); a_sn.append(tot / x["nC"]); a_on.append((c.get("O", 0) + c.get("N", 0)) / x["nC"]); a_o.append(c.get("O", 0) / x["nC"])
                if tot: a_ps.append(c.get("P", 0) / tot)
            m = lambda z: "--" if not z else f"{np.median(z):.4f}"; mm = lambda z: "--" if not z else f"{np.mean(z):.3f}"
            L.append(f"| {k} | {m(sn)} | {m(ps)} (n={len(ps)}) | {m(on)} | {sum(1 for o in orate if o <= 0.001)}/{len(orate)} | {mm(a_sn)} (n={len(a_sn)}) | {mm(a_ps)} (n={len(a_ps)}) | {mm(a_on)} | {mm(a_o)} |")
        L.append("")
        L += [f"per identity, {lab}: self-new / P / O / N counts out of n test events (K1 | K2 | K4)", ""]
        for v in S:
            L.append(f"- {v[:30]} n={D[v]['n_test']}: " + " | ".join("{P}/{O}/{N}".format(**ben[k][v][kind]) for k in ("K1", "K2", "K4")))
        L.append("")
    L += ["### attack C events per scenario, (a, r) and value categories under K1 and K0", ""]
    for sid in sorted(atk["K1"]):
        x = atk["K1"][sid]; y = atk["K0"][sid]
        if x["nC"]: L.append(f"- {sid} ({x['victim'][:18]}) C={x['nC']}/{x['nAll']}: ar K1 {x['ar']} K0 {y['ar']} ; val K1 {x['val']} K0 {y['val']}")
    L.append("")
    # ---------------- B2 co-movement
    novd = {s: set(int(t // 86400) for t in D[s]["nov"]) for s in S}; novh = {s: set(int(t // 3600) for t in D[s]["nov"]) for s in S}
    L += ["## B2. co-movement with peers", "", "novelty days per identity: " + ", ".join(f"{s[:16]} {len(novd[s])}/{len(D[s]['days'])}" for s in S), ""]
    js["B2_day"] = {}; js["B2_hour"] = {}
    for unit in ("day", "hour"):
        L += [f"### novelty coincidence, {unit}" + (" (+-1 bin)" if unit == "hour" else ""), "", "| K | identities eligible | pass (coinc >= 0.5 and lift >= 2) | median coincidence | median base rate |", "|---|---|---|---|---|"]
        for k in KN:
            rows = {}
            for v in S:
                if len(novd[v]) < 10 or not K[k][v]: continue
                if unit == "day":
                    pn = set().union(*[novd[u] for u in K[k][v]]); co = len(novd[v] & pn) / len(novd[v]); act = D[v]["days"]; base = sum(c for d, c in act.items() if d in pn) / sum(act.values()); based = len(set(act) & pn) / len(act)
                else:
                    p0 = set().union(*[novh[u] for u in K[k][v]]); pn = p0 | {h + 1 for h in p0} | {h - 1 for h in p0}; co = len(novh[v] & pn) / len(novh[v]); act = D[v]["hours"]; base = sum(c for h, c in act.items() if h in pn) / sum(act.values()); based = len(set(act) & pn) / len(act)
                rows[v] = (co, based, base)
            js[f"B2_{unit}"][k] = rows
            ok = sum(1 for co, b, _ in rows.values() if co >= 0.5 and co / max(b, 1e-9) >= 2)
            L.append(f"| {k} | {len(rows)} | {ok} | {np.median([r[0] for r in rows.values()]) if rows else float('nan'):.3f} | {np.median([r[1] for r in rows.values()]) if rows else float('nan'):.3f} |")
        L.append("")
        L += ["per identity (coincidence / base over active bins / base weighted by events), K1 | K2 | K4 | K0", ""]
        for v in S:
            if len(novd[v]) >= 10: L.append(f"- {v[:30]}: " + " | ".join(("{:.2f}/{:.2f}/{:.2f}".format(*js[f'B2_{unit}'][k][v]) if v in js[f"B2_{unit}"][k] else "--") for k in ("K1", "K2", "K4", "K0")))
        L.append("")
    # P's benign alerts
    op = HERE / "results" / "cont" / "ours.pkl"
    if op.exists():
        ours = pickle.loads(op.read_bytes()); js["B2_alerts"] = {}
        L += ["### benign alert incidents of P (E3, evaluation half) coinciding with peer novelty within +-1 hour bin", ""]
        for alpha in (0.001, 0.01):
            L += [f"nominal {alpha}", "", "| identity | incidents | " + " | ".join(f"{k} coinc / base" for k in KN) + " |", "|---|---|" + "---|" * len(KN)]
            for v, r in sorted(ours.items()):
                tt = r["tt"]; s = np.asarray(r["cont"]["P"], float); n = len(tt); cal = np.sort(s[: n // 2])[::-1]; kk = int(np.floor(alpha * len(cal))); th = cal[kk] if kk < len(cal) else -np.inf
                ev = np.arange(n // 2, n); at = np.sort(tt[ev][s[ev] > th]); starts = [at[0]] + [b for a_, b in zip(at[:-1], at[1:]) if b - a_ > 3600.0] if len(at) else []
                cells = []
                for k in KN:
                    if not K[k].get(v): cells.append("--"); continue
                    p0 = set().union(*[novh[u] for u in K[k][v]]); pn = p0 | {h + 1 for h in p0} | {h - 1 for h in p0}
                    co = np.mean([int(t // 3600) in pn for t in starts]) if starts else float("nan"); base = float(np.mean([int(t // 3600) in pn for t in tt[ev]]))
                    cells.append(f"{co:.2f} / {base:.2f}"); js["B2_alerts"][f"{alpha}|{k}|{v}"] = (len(starts), None if not starts else float(co), base)
                L.append(f"| {v[:28]} | {len(starts)} | " + " | ".join(cells) + " |")
            L.append("")
    # daily volume correlation
    from scipy.stats import spearmanr
    L += ["### daily volume, Spearman over days both active (pairs with >= 20 common days)", "", "| K | same-group pairs: n, median rho | other pairs: n, median rho |", "|---|---|---|"]
    rho = {}
    for i, u in enumerate(S):
        for v in S[i + 1:]:
            cd = sorted(set(D[u]["days"]) & set(D[v]["days"]))
            if len(cd) >= 20: rho[(u, v)] = float(spearmanr([D[u]["days"][d] for d in cd], [D[v]["days"][d] for d in cd])[0])
    for k in KN[:-1]:
        same = [r for (u, v), r in rho.items() if (v in K[k][u] or u in K[k][v]) and not math.isnan(r)]; oth = [r for (u, v), r in rho.items() if not (v in K[k][u] or u in K[k][v]) and not math.isnan(r)]
        L.append(f"| {k} | {len(same)}, {np.median(same) if same else float('nan'):.3f} | {len(oth)}, {np.median(oth) if oth else float('nan'):.3f} |")
    L.append(""); js["B2_rho"] = {f"{u}|{v}": r for (u, v), r in rho.items()}
    Path(outp).write_text(json.dumps(js, indent=1, default=str)); Path(outp).with_suffix(".md").write_text("\n".join(L)); print("\n".join(L))


if __name__ == "__main__":
    if sys.argv[1] == "scan":
        with Pool(8) as p: p.map(scan, sorted(shorts(), key=lambda s: -(DATA / f"events_train_{s}.jsonl").stat().st_size), chunksize=1)
    else: report(sys.argv[2])
