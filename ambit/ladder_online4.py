#!/usr/bin/env python3
"""AT-1 and AT-2: budget curve and poisoning conditions on the fixed configuration. Derived from AQ-2 (post hoc): budget given as alerts per identity-day, converted to a per-event rate by the identity's own volume; Lu only. Variant of AQ: online run of the module-wise system over the whole timeline (boundary update M7, change attribution M6).
 usage: ladder_online4.py <out.json>"""
import collections, json, math, pickle, random, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import idorder   # release: bins sort in the order of the original identity names (see idorder.py)
import ladder as LD
E = LD.E; D = LD.D; GROUPS = LD.GROUPS; K = LD.K; ALPHAS = LD.ALPHAS; ts = LD.ts; svc = LD.svc
ALPHAS = (1.0 / 30.0, 1.0 / 7.0, 1.0 / 3.0, 1.0, 3.0, 10.0); POIS = (1.0 / 7.0, 1.0)   # here: budgets in alerts per identity-day
RECAL = 1000; NCHK = 20
KINDS = ("Lu",)


def work(short):
    rng = random.Random(0); calls = pickle.loads((HERE / "results" / "change" / "calls.pkl").read_bytes()); ct = np.array([c[0] for c in calls], float); bys = collections.defaultdict(list)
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
    r = {"n": n, "n_train": n_tr, "span_days": float((tt[-1] - tt[0]) / 86400) if n else 0.0, "judge": {}, "inc": {}, "det": {}}
    if n < 100: return short, r
    # attack sets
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
    asvc = {k: sorted({svc(e) for e in v}) for k, v in atk.items()}
    first = 0; chk = set(rng.sample(range(n // 5, n), min(NCHK, n - n // 5)))
    B = LD.Boundary(); nz = {g: collections.deque() for g in GROUPS}; TH = {}; cross = {(k, al): [] for k in KINDS for al in ALPHAS}; det = collections.defaultdict(list); jstart = {}; AE = {}; pois = collections.defaultdict(list)
    def recal(i):
        el = max((tt[i - 1] - tt[0]) / 86400.0, 1.0) if i > 0 else 1.0; rho = i / el
        for al in ALPHAS:
            a_ev = min(al / max(rho, 1e-9), 0.5); ag = a_ev / K; nmin = int(math.ceil(1.0 / ag)); ncal = int(math.ceil(3.0 / ag))
            if i < nmin: continue
            w = min(i, ncal); jstart.setdefault(al, i); AE[al] = a_ev; q = int(np.floor(ag * w))
            if al == ALPHAS[0]:
                for g in GROUPS:
                    while nz[g] and nz[g][0][0] < i - w: nz[g].popleft()
            for g in GROUPS:
                v = sorted((x for j, x in nz[g] if j >= i - w), reverse=True); TH[("Lu", g, al)] = v[q] if q < len(v) else 0.0
    for i, e in enumerate(ev):
        if i % RECAL == 0 or (i < 20000 and i % 100 == 0): recal(i)
        s, p, a, sl = B.score(e); su = {g: (-math.log(p[g]) if p[g] < 1.0 else 0.0) for g in GROUPS}
        for al in ALPHAS:
            if al not in jstart: continue
            for k, sd in (("Lu", su),):
                gs = [g for g in GROUPS if sd[g] > TH[(k, g, al)]]
                if gs: cross[(k, al)].append((tt[i], svc(e), tuple(gs)))
        if i in chk:
            for name, at in atk.items():
                sc = [B.score(x) for x in at]
                for al in ALPHAS:
                    if al not in jstart: continue
                    for k in KINDS:
                        hit = [any(((-math.log(pp[g]) if pp[g] < 1.0 else 0.0) if k == "Lu" else ss[g]) > TH[(k, g, al)] for g in GROUPS) for ss, pp, _, _ in sc]
                        det[(name, k, al)].append(float(np.mean(hit)))
            first_sc = next((nm for nm in sorted(atk) if nm != "T1"), None)
            if first_sc and "T1" in atk:
                for X, Y in ((first_sc, "T1"), ("T1", first_sc)):
                    def rate(events, th):
                        o_ = [B.score(x) for x in events]; return float(np.mean([any((-math.log(pp[g]) if pp[g] < 1.0 else 0.0) > th[g] for g in GROUPS) for ss, pp, _, _ in o_]))
                    xs = [B.score(x) for x in atk[X]]; xsc = {g: [(-math.log(pp[g]) if pp[g] < 1.0 else 0.0) for ss, pp, _, _ in xs] for g in GROUPS}
                    for al in POIS:
                        if al not in jstart: continue
                        th0 = {g: TH[("Lu", g, al)] for g in GROUPS}; el = max((tt[i - 1] - tt[0]) / 86400.0, 1.0); ag = min(al / max(i / el, 1e-9), 0.5) / K; w = min(i, int(math.ceil(3.0 / ag))); q = int(np.floor(ag * w))
                        th1 = {}
                        for g in GROUPS:
                            v = sorted([x for j, x in nz[g] if j >= i - w] + [x for x in xsc[g] if x > 0.0], reverse=True); th1[g] = v[q] if q < len(v) else 0.0
                        c0 = rate(atk[Y], th0); c1y = rate(atk[Y], th1); c1x = rate(atk[X], th1)
                        log_ = []
                        for x in atk[X]:
                            a2, sl2 = LD.slots(x); pre = []
                            for g, slot, ident in sl2:
                                c_ = B.cnt.get(slot, 0); pre.append((slot, ident, slot in B.N, None if c_ is None else (c_ != 0 and ident in c_)))
                            B.update(a2, sl2); log_.append((a2, pre))
                        c2y = rate(atk[Y], th1); c2x = rate(atk[X], th1)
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
                        pois[(X == "T1", al)].append((c0, c1y, c1x, c2y, c2x))
        for g in GROUPS:
            if su[g] > 0.0: nz[g].append((i, su[g]))
        B.update(a, sl)
    samp = rng.sample(range(n), min(20000, n))
    for al in ALPHAS:
        if al not in jstart: continue
        i0 = jstart[al]; days = max((tt[-1] - tt[i0]) / 86400.0, 1e-9); r["judge"][str(al)] = {"start_event": i0, "start_day": float((tt[i0] - tt[0]) / 86400), "days": float(days), "events": n - i0}
        for k in KINDS:
            lst = []
            for t, s_, gs in cross[(k, al)]:
                if lst and t - lst[-1][1] <= 3600.0: lst[-1][1] = t; lst[-1][2].add(s_); lst[-1][3].update(gs); lst[-1][4] += 1
                else: lst.append([t, t, {s_}, set(gs), 1])
            d = {"events": len(cross[(k, al)]), "incidents": len(lst), "per30": len(lst) / days * 30.0, "any_1h": sum(1 for x in lst if near_any(x[0])), "svc_1h": sum(1 for x in lst if near_svc(x[0], x[2])),
                 "by_group": {g: sum(1 for x in lst if g in x[3]) for g in GROUPS}, "test_period": sum(1 for x in lst if x[0] >= tt[n_tr]) if n_tr < n else 0, "test_period_svc": sum(1 for x in lst if n_tr < n and x[0] >= tt[n_tr] and near_svc(x[0], x[2]))}
            d["per30_after_svc"] = (d["incidents"] - d["svc_1h"]) / days * 30.0; d["per30_after_any"] = (d["incidents"] - d["any_1h"]) / days * 30.0; r["inc"][f"{k}|{al}"] = d
    r["det"] = {f"{name}|{k}|{al}": (float(np.mean(v)), float(np.min(v)), len(v)) for (name, k, al), v in det.items()}
    r["pois"] = {f"{'T1first' if k[0] else 'SCfirst'}|{k[1]}": [float(x) for x in np.mean(np.array(v), 0)] + [len(v)] for k, v in pois.items()}
    r["gap"] = {name: float(np.mean([near_svc(tt[i], sv) for i in samp])) for name, sv in asvc.items()}; r["gap_any"] = float(np.mean([near_any(tt[i]) for i in samp]))
    print(short, n, {al: jstart.get(al) for al in ALPHAS}, {k: v["incidents"] for k, v in r["inc"].items()}, flush=True); return short, r


def main(outp):
    shorts = sorted(f.name[len("events_train_"):-len(".jsonl")] for f in D.glob("events_train_*.jsonl"))
    with Pool(6) as p: res = dict(p.map(work, sorted(shorts, key=lambda s: -(D / f"events_train_{s}.jsonl").stat().st_size), chunksize=1))
    Path(outp).write_text(json.dumps(res, indent=1)); S = sorted(res); L = []
    for al in [str(x) for x in ALPHAS]:
        J = [s for s in S if al in res[s]["judge"]]
        L += [f"## nominal {al}: judged identities {len(J)}/{len(S)}", "", "| identity | events (span d) | judged from event (day), days | Lu incidents (act/tgt/val) | Lu explained any / svc | Lu per 30d: all -> after svc | Lc incidents | Lc explained svc | Lc per 30d: all -> after svc |", "|---|---|---|---|---|---|---|---|---|"]
        tot = collections.Counter()
        for s in J:
            r = res[s]; j = r["judge"][al]; u = r["inc"][f"Lu|{al}"]; c = r["inc"].get(f"Lc|{al}", {"incidents": 0, "svc_1h": 0, "any_1h": 0, "per30": 0.0, "per30_after_svc": 0.0})
            L.append(f"| {s[:26]} | {r['n']} ({r['span_days']:.0f}) | {j['start_event']} ({j['start_day']:.0f}), {j['days']:.0f} | {u['incidents']} ({u['by_group']['act']}/{u['by_group']['tgt']}/{u['by_group']['val']}) | {u['any_1h']} / {u['svc_1h']} | {u['per30']:.1f} -> {u['per30_after_svc']:.1f} | {c['incidents']} | {c['svc_1h']} | {c['per30']:.1f} -> {c['per30_after_svc']:.1f} |")
            for k_, v in (("u", u), ("c", c)):
                tot[k_ + "inc"] += v["incidents"]; tot[k_ + "svc"] += v["svc_1h"]; tot[k_ + "any"] += v["any_1h"]
            tot["ok_after"] += int(u["per30_after_svc"] <= 60.0 * float(al)); tot["ok_before"] += int(u["per30"] <= 60.0 * float(al))
        if J: L += ["", f"- pooled Lu: incidents {tot['uinc']}, explained any {tot['uany']} ({tot['uany']/max(tot['uinc'],1):.2f}), svc {tot['usvc']} ({tot['usvc']/max(tot['uinc'],1):.2f}); identities within 2x the budget (per 30 days): before {tot['ok_before']}/{len(J)}, after svc attribution {tot['ok_after']}/{len(J)}", f"- pooled Lc: incidents {tot['cinc']}, explained svc {tot['csvc']} ({tot['csvc']/max(tot['cinc'],1):.2f})", ""]
        L += [f"### detection over checkpoints, nominal {al} (mean / min over checkpoints; scenarios averaged per identity)", "", "| identity | scenarios n | Lu scenarios | Lu T1 | Lc scenarios | Lc T1 | attribution gap: scenarios median / T1 / any |", "|---|---|---|---|---|---|---|"]; ag = collections.defaultdict(list)
        for s in J:
            r = res[s]; names = sorted({k.split("|" + "Lu|")[0] for k in r["det"] if f"|Lu|{float(al)}" in k or k.endswith(f"|Lu|{al}")})
            def get(name, kind):
                for key in (f"{name}|{kind}|{al}", f"{name}|{kind}|{float(al)}"):
                    if key in r["det"]: return r["det"][key]
                return None
            sc = [n_ for n_ in names if n_ != "T1"]; cell = {}
            for kind in KINDS:
                v = [get(n_, kind) for n_ in sc]; v = [x for x in v if x]; cell[kind] = (np.mean([x[0] for x in v]), np.min([x[1] for x in v])) if v else None; t = get("T1", kind); cell[kind + "T"] = t
                if v: ag[kind + "s"].append(cell[kind][0])
                if t: ag[kind + "t"].append(t[0])
            f = lambda x: "--" if x is None else f"{x[0]:.2f} / {x[1]:.2f}"; g_ = [r["gap"][n_] for n_ in sc if n_ in r.get("gap", {})]
            if sc or cell["LuT"]: L.append(f"| {s[:26]} | {len(sc)} | {f(cell['Lu'])} | {f(cell['LuT'])} | {f(cell.get('Lc'))} | {f(cell.get('LcT'))} | {np.median(g_) if g_ else float('nan'):.2f} / {r.get('gap', {}).get('T1', float('nan')):.2f} / {r.get('gap_any', float('nan')):.2f} |")
        L += ["", "- identity means: " + ", ".join(f"{k} {np.mean(v):.3f} (n={len(v)})" for k, v in sorted(ag.items())), ""]
    L += ["## AT-2 poisoning (mean over checkpoints): C0 Y clean | C1 Y, X-again (X scores in calibration) | C2 Y, X-again (X absorbed)", "", "| identity | budget | X first | C0 | C1 Y | C1 X again | C2 Y | C2 X again | checkpoints |", "|---|---|---|---|---|---|---|---|---|"]
    for s in S:
        for k, v in sorted(res[s].get("pois", {}).items()): L.append(f"| {s[:24]} | {float(k.split('|')[1]):.3f} | {k.split('|')[0]} | " + " | ".join(f"{x:.2f}" for x in v[:5]) + f" | {v[5]} |")
    Path(outp).with_suffix(".md").write_text("\n".join(L)); print("\n".join(L))


if __name__ == "__main__": main(sys.argv[1])
