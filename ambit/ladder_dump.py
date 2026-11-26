#!/usr/bin/env python3
"""AP-2 (post hoc): as ladder.py, with the frequency term removed (only unseen identifiers and unseen slots score) when UNSEEN_ONLY. AP (X3): module-wise system M1..M6 on all identities.
usage: ladder.py <out.json>     needs results/change/calls.pkl (change_calls.py), results/cont_streams, results/frame/prof2"""
import collections, json, math, pickle, random, re, sys, zlib
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import idorder   # release: bins sort in the order of the original identity names (see idorder.py)
import lite_frame as F
L = F.L; E = F.E
import __main__; __main__.NHIStats = L.NHIStats
D = L.DATA; CD = HERE / "results" / "cont_streams"; PD = HERE / "results" / "frame" / "prof2"
SETS = {"v5": "fair_streams_v5", "v7": "fair_streams", "pay_struct": "fair_streams_pay_struct"}
ALPHAS = (0.001, 0.01); GROUPS = ("act", "tgt", "val"); K = 3; CAPD = 50000; SPLIT = re.compile(r"[:/]")
def ts(s): return datetime.fromisoformat(s[:19] + "+00:00").timestamp()
def vh(v): return zlib.crc32(json.dumps(v, sort_keys=True, default=str).encode())
def svc(e): return (e.get("s") or "").split(".")[0]


def slots(e):
    """M1: (group, slot, identifier) triples of one event"""
    a = e.get("a") or ""; r = e.get("r") or ""; er = (e.get("e") or "") or "<ok>"; rp = e.get("rp") or {}
    out = [("act", ("A",), a), ("act", ("E", a), er)]
    if r:
        c = SPLIT.split(r)
        for j in range(len(c)): out.append(("tgt", ("T", a, j), "/".join(c[: j + 1])))
    if isinstance(rp, dict):
        for j, (k, v) in enumerate(rp.items()):
            if j >= 16: break
            out.append(("val", ("V", a, k), vh(v)))
    return a, out


class Boundary:
    """M2: per-slot counts; openness p_new = (D + 0.5) / (N + 1)"""
    def __init__(self): self.N = collections.Counter(); self.Dn = collections.Counter(); self.cnt = {}; self.na = collections.Counter()
    def item(self, a, slot, ident):
        N = self.N.get(slot, 0)
        if N == 0:
            p = 0.5 / (self.na.get(a, 0) + 1.0); return -math.log(p), p
        pn = (self.Dn[slot] + 0.5) / (N + 1.0); c = self.cnt[slot]
        if c is None: return -math.log(pn), pn
        n = c.get(ident, 0)
        if n == 0: return -math.log(pn), pn
        return 0.0, 1.0
    def score(self, e):
        a, sl = slots(e); s = {g: 0.0 for g in GROUPS}; p = {g: 1.0 for g in GROUPS}
        for g, slot, ident in sl:
            x, q = self.item(a, slot, ident)
            if x > s[g]: s[g] = x
            if q < p[g]: p[g] = q
        return s, p, a, sl
    def update(self, a, sl):
        self.na[a] += 1
        for g, slot, ident in sl:
            self.N[slot] += 1; c = self.cnt.get(slot, 0)
            if c is None: continue
            if c == 0: c = self.cnt[slot] = {}
            if ident not in c:
                c[ident] = 1; self.Dn[slot] += 1
                if self.Dn[slot] > CAPD and self.Dn[slot] / self.N[slot] > 0.5: self.cnt[slot] = None
            else: c[ident] += 1


def thr(c, alpha):
    c = np.sort(c)[::-1]; k = int(np.floor(alpha * len(c))); return c[k] if k < len(c) else -np.inf


def two_means_gap(g):
    x = np.log(g[g > 0]);
    if len(x) < 50 or x.max() - x.min() < 1e-6: return None
    if len(x) > 200000: x = np.random.RandomState(0).choice(x, 200000, replace=False)
    lo, hi = np.quantile(x, 0.1), np.quantile(x, 0.99)
    for _ in range(50):
        m = (lo + hi) / 2; a_, b_ = x[x <= m], x[x > m]
        if not len(a_) or not len(b_): break
        nlo, nhi = a_.mean(), b_.mean()
        if abs(nlo - lo) + abs(nhi - hi) < 1e-6: break
        lo, hi = nlo, nhi
    return float(math.exp((lo + hi) / 2))


def incidents(tt, W):
    if len(tt) == 0: return []
    tt = np.sort(tt); st = [0] + [i + 1 for i, g in enumerate(np.diff(tt)) if g > W]; return [(float(tt[i]), i) for i in st]


def work(short):
    rng = random.Random(0); B = Boundary(); tr_p = {g: [] for g in GROUPS}; tr_t = []; tr_s = []
    with (D / f"events_train_{short}.jsonl").open() as fh:
        for line in fh:
            e = E.normalise(json.loads(line)); s, p, a, sl = B.score(e)
            for g in GROUPS: tr_p[g].append(p[g])
            tr_t.append(ts(e["t"])); tr_s.append(svc(e)); B.update(a, sl)
    n_tr = len(tr_t); tr_t = np.array(tr_t); r = {"n_train": n_tr, "train_days": float((tr_t[-1] - tr_t[0]) / 86400) if n_tr else 0.0, "slots": len(B.N), "frozen_slots": sum(1 for v in B.cnt.values() if v is None)}
    op = collections.Counter(); tot = collections.Counter()
    for slot, N in B.N.items():
        if N >= 100: tot[slot[0]] += 1; op[slot[0]] += int((B.Dn[slot] + 0.5) / (N + 1.0) > 0.01)
    r["slot_kinds"] = {k: (tot[k], op[k]) for k in ("A", "E", "T", "V")}
    # M3 readiness
    r["ready"] = {}; r["ready_fixed14"] = bool(r["train_days"] >= 14 and n_tr >= 1000)
    for al in ALPHAS:
        ag = al / K; need = int(math.ceil(3.0 / ag)); d = {}
        for g in GROUPS:
            x = np.flatnonzero(np.asarray(tr_p[g]) <= ag); since = n_tr - (int(x[-1]) + 1 if len(x) else 0); d[g] = {"since_last_crossing": since, "need": need, "ready": bool(since >= need)}
        r["ready"][str(al)] = d
    # train crossing incidents (for the lag distribution of M6), after the first `need` events
    need0 = int(math.ceil(3.0 / (ALPHAS[0] / K))); pm = np.minimum.reduce([np.asarray(tr_p[g]) for g in GROUPS]); ix = np.flatnonzero(pm <= ALPHAS[0] / K); ix = ix[ix >= min(need0, n_tr)]
    tinc = []
    for i in ix:
        if tinc and tr_t[i] - tinc[-1][1] <= 3600.0: tinc[-1][1] = tr_t[i]; tinc[-1][2].add(tr_s[i])
        else: tinc.append([float(tr_t[i]), float(tr_t[i]), {tr_s[i]}])
    r["train_incidents"] = [(a_, sorted(c_)) for a_, b_, c_ in tinc]
    # M5 incident gap
    gaps = np.diff(tr_t) if n_tr > 1 else np.array([]); r["W"] = {"fixed": 3600.0, "two_means": two_means_gap(gaps) if len(gaps) else None, "q99": float(np.quantile(gaps, 0.99)) if len(gaps) else None}
    # test events: continuous stream if it exists, else the whole test split
    cf = CD / f"CONT-{short}.json"; cont = cf.exists()
    if cont: ev = [E.normalise(e) for tr in json.loads(cf.read_text())["trials"] for e in tr["events"]]
    else:
        ev = []
        with (D / f"events_test_{short}.jsonl").open() as fh:
            for line in fh: ev.append(E.normalise(json.loads(line)))
    n = len(ev); r["n_test"] = n; r["cont"] = cont
    if n == 0: return short, r
    tt = np.array([ts(e["t"]) for e in ev]); sc = {g: np.zeros(n) for g in GROUPS}; pp = {g: np.ones(n) for g in GROUPS}
    for i, e in enumerate(ev):
        s, p, _, _ = B.score(e)
        for g in GROUPS: sc[g][i] = s[g]; pp[g][i] = p[g]
    es = [svc(e) for e in ev]; half = n // 2 if cont else 0; evi = np.arange(half, n); days = max((tt[-1] - tt[half]) / 86400.0, 1e-9); r["eval_events"] = int(len(evi)); r["eval_days"] = float(days)
    def lb(pd_, al): return np.minimum.reduce([pd_[g] for g in GROUPS]) <= al / K
    P = None; TH = {}
    if cont:
        cal = np.arange(half)
        for al in ALPHAS: TH[al] = {g: thr(sc[g][cal], al / K) for g in GROUPS}
        if (PD / f"{short}.pkl").exists():
            stats = pickle.loads((HERE / "results" / "lite" / "lite_stats.pkl").read_bytes()); fr = F.Frame(stats, str(L.COHORT_JS)); pr = pickle.loads((PD / f"{short}.pkl").read_bytes())
            def p2max(events):
                na = pr["na"]; nak = pr["nak"]; vals = pr["vals"]; capped = pr["capped"]; o = np.zeros(len(events))
                for i, e in enumerate(events):
                    a = e.get("a") or ""; rp = e.get("rp") or {}; ss = []
                    if isinstance(rp, dict):
                        for j, (k, v) in enumerate(rp.items()):
                            if j >= 16: break
                            m = nak.get((a, k), 0)
                            if m == 0: ss.append(-math.log(0.5 / (na.get(a, 0) + 1.0))); continue
                            if (a, k) in capped: ss.append(0.0); continue
                            c = vals.get((a, k), {}); s_new = -math.log((len(c) + 0.5) / (m + 1.0)); cv = c.get(vh(v), 0)
                            ss.append(s_new if cv == 0 else min(-math.log((cv + 0.5) / (m + 1.0)), s_new))
                    if ss: o[i] = max(ss)
                return o
            def pv(events):
                s_ = fr.score(short, events); return {"mark": np.asarray(s_["mark"], float), "selfact": np.asarray(s_["selfact"], float), "p2max": p2max(events)}
            Pv = pv(ev); Pc = L.combine(Pv, cal, np.arange(n), ("mark", "p2max", "selfact")); P = (pv, Pv, Pc, {al: thr(Pc[cal], al) for al in ALPHAS})
    def lc(sd, al): return np.any([sd[g] > TH[al][g] for g in GROUPS], 0)
    r["ops"] = {}; r["inc"] = {}; r["eval_cross"] = {}
    for al in ALPHAS:
        hb = lb(pp, al)[evi]; o = {"Lb": (float(hb.mean()), float(hb.sum() / days)), "Lb_by_group": {g: float((pp[g][evi] <= al / K).sum() / days) for g in GROUPS}}
        hits = {"Lb": hb}
        if cont:
            hc = lc(sc, al)[evi]; o["Lc"] = (float(hc.mean()), float(hc.sum() / days)); o["Lc_by_group"] = {g: float((sc[g][evi] > TH[al][g]).sum() / days) for g in GROUPS}; hits["Lc"] = hc
            if P is not None: hp = (P[2][evi] > P[3][al]); o["P"] = (float(hp.mean()), float(hp.sum() / days))
        r["ops"][str(al)] = o
        r["inc"][str(al)] = {m: {w: (len(incidents(tt[evi][h], W)) if W else None) for w, W in r["W"].items()} for m, h in hits.items()}
        # crossing incidents with services (fixed 1 h grouping) for M6, computed in the parent
        r["eval_cross"][str(al)] = {}
        for m, h in hits.items():
            ti = tt[evi][h]; si = [es[i] for i in evi[h]]; o_ = np.argsort(ti); lst = []
            for j in o_:
                if lst and ti[j] - lst[-1][1] <= 3600.0: lst[-1][1] = float(ti[j]); lst[-1][2].add(si[j])
                else: lst.append([float(ti[j]), float(ti[j]), {si[j]}])
            r["eval_cross"][str(al)][m] = [(a_, sorted(c_)) for a_, b_, c_ in lst]
    samp = evi if len(evi) <= 20000 else np.array(sorted(rng.sample(list(evi), 20000))); r["eval_sample"] = [(float(tt[i]), es[i]) for i in samp]
    # attacks (continuous-stream identities only)
    r["atk"] = {}
    if cont:
        def rate(events):
            m = len(events); s2 = {g: np.zeros(m) for g in GROUPS}; p2 = {g: np.ones(m) for g in GROUPS}
            for i, e in enumerate(events):
                s, p, _, _ = B.score(e)
                for g in GROUPS: s2[g][i] = s[g]; p2[g][i] = p[g]
            o = {}
            for al in ALPHAS:
                d = {"Lc": float(lc(s2, al).mean()), "Lb": float(lb(p2, al).mean()), "Lb_tgt": float((p2["tgt"] <= al / K).mean()), "Lb_none": float(1.0 - lb(p2, al).mean())}
                if P is not None:
                    x = P[0](events); cat = {v: np.concatenate([P[1][v][:half], x[v]]) for v in x}; pa = L.combine(cat, np.arange(half), np.arange(half, half + m), ("mark", "p2max", "selfact")); d["P"] = float((pa > P[3][al]).mean())
                o[str(al)] = d
            o["n"] = m; return o
        for tag, dname in SETS.items():
            for g_ in sorted((HERE / "results" / dname).glob("*.json")):
                if g_.name == "manifest.json": continue
                b = json.loads(g_.read_text())
                if b["short"] != short: continue
                at = [E.normalise(e) for tr in b["trials"] for e, f in zip(tr["events"], tr["is_attack"]) if f]
                if at: r["atk"][f"{tag}|{g_.stem}"] = rate(at)
        known = set()
        with (D / f"events_train_{short}.jsonl").open() as fh:
            for line in fh:
                e = json.loads(line); known.add((e.get("a") or "", e.get("r") or ""))
        for e in ev[:half]: known.add((e["a"], e["r"]))
        acts = set(B.na); by = collections.defaultdict(list)
        for f in sorted(D.glob("events_test_*.jsonl")):
            u = f.name[len("events_test_"):-len(".jsonl")]
            if u == short: continue
            with f.open() as fh:
                for i, line in enumerate(fh):
                    if i >= 200000: break
                    e = E.normalise(json.loads(line))
                    if e["a"] in acts and (e["a"], e["r"]) not in known and len(by[(u, e["a"])]) < 400: by[(u, e["a"])].append(e)
        t1 = []; keys = sorted(by, key=idorder.key); rng.shuffle(keys); i = 0
        while keys and len(t1) < 200 and i < 4000:
            k = keys[i % len(keys)]; i += 1
            if by[k]: t1.append(by[k].pop(rng.randrange(len(by[k]))))
        if t1: r["atk"]["T1"] = rate(t1)
    if cont:
        dump = {"tt": tt, "sc": {g: sc[g] for g in GROUPS}, "atk": {}}
        for tag, dname in SETS.items():
            for g_ in sorted((HERE / "results" / dname).glob("*.json")):
                if g_.name == "manifest.json": continue
                b = json.loads(g_.read_text())
                if b["short"] != short: continue
                lst = []
                for tr in b["trials"]:
                    at = [E.normalise(e) for e, f in zip(tr["events"], tr["is_attack"]) if f]; m = len(at); s2 = {g: np.zeros(m) for g in GROUPS}
                    for i, e in enumerate(at):
                        s, p, _, _ = B.score(e)
                        for g in GROUPS: s2[g][i] = s[g]
                    lst.append(s2)
                dump["atk"][(tag, g_.stem)] = lst
        (HERE / "results" / "ladder" / f"dump_{short}.pkl").write_bytes(pickle.dumps(dump))
    print(short, n_tr, n, "cont" if cont else "-", flush=True); return short, r


def main(outp):
    shorts = sorted(json.loads(f.read_text())["short"] for f in CD.glob("CONT-*.json"))
    with Pool(6) as p: res = dict(p.map(work, sorted(shorts, key=lambda s: -(D / f"events_train_{s}.jsonl").stat().st_size), chunksize=1))
    calls = pickle.loads((HERE / "results" / "change" / "calls.pkl").read_bytes()); ct = np.array([c[0] for c in calls], float); bys = collections.defaultdict(list)
    for t, s in calls: bys[s].append(t)
    bys = {s: np.array(v, float) for s, v in bys.items()}
    def lag_any(t): j = np.searchsorted(ct, t, "right") - 1; return t - ct[j] if j >= 0 else np.inf
    def lag_svc(t, svcs):
        best = np.inf
        for s in svcs:
            v = bys.get(s)
            if v is None: continue
            j = np.searchsorted(v, t, "right") - 1
            if j >= 0: best = min(best, t - v[j])
        return best
    lags = [lag_svc(t, sv) for r in res.values() for t, sv in r.get("train_incidents", [])]; lags = [x for x in lags if x <= 86400.0]
    LQ = float(np.quantile(lags, 0.95)) if len(lags) >= 20 else None; M6 = {"n_lag_samples": len(lags), "lag_q50": float(np.median(lags)) if lags else None, "lag_q95": LQ}
    rules = {"any_1h": lambda t, sv: lag_any(t) <= 3600.0, "svc_1h": lambda t, sv: lag_svc(t, sv) <= 3600.0}
    if LQ is not None: rules["svc_learned"] = lambda t, sv: lag_svc(t, sv) <= LQ
    for s, r in res.items():
        r.pop("train_incidents", None)
        if "eval_cross" not in r: continue
        r["attr"] = {}; smp = r.pop("eval_sample", [])
        for al, d in r.pop("eval_cross").items():
            r["attr"][al] = {m: {"incidents": len(lst), **{k: int(sum(1 for t, sv in lst if f(t, sv))) for k, f in rules.items()}} for m, lst in d.items()}
        r["exposure"] = {k: float(np.mean([f(t, [sv]) for t, sv in smp])) if smp else None for k, f in rules.items()}
    out = {"M6": M6, "ids": res}; Path(outp).write_text(json.dumps(out, indent=1, default=str)); S = sorted(res); C = [s for s in S if res[s].get("cont")]; Lm = []
    Lm += [f"M6 lag samples {M6}", "", "## M3 readiness (events since the last boundary crossing at the end of training / needed) and M5 gap", "", "| identity | train events (days) | ready@0.1% act/tgt/val | ready@1% act/tgt/val | fixed 14d rule | slots >=100 obs: total(open) A/E/T/V | W two-means / q99 (s) |", "|---|---|---|---|---|---|---|"]
    for s in S:
        r = res[s]; rd = lambda al: "/".join(("Y" if r["ready"][al][g]["ready"] else "n") for g in GROUPS); w = r["W"]
        Lm.append(f"| {s[:28]} | {r['n_train']} ({r['train_days']:.0f}) | {rd('0.001')} | {rd('0.01')} | {'Y' if r['ready_fixed14'] else 'n'} | " + " ".join(f"{k}:{v[0]}({v[1]})" for k, v in r["slot_kinds"].items()) + f" | {'--' if not w['two_means'] else format(w['two_means'], '.0f')} / {'--' if w['q99'] is None else format(w['q99'], '.0f')} |")
    for al in ("0.001", "0.01"):
        Lm += ["", f"## operating point, nominal {al}: realised rate / crossing events per day (evaluation part)", "", "| identity (eval events, days) | Lc | Lb | P | Lc per group act/tgt/val (per day) | Lb per group |", "|---|---|---|---|---|---|"]
        for s in S:
            r = res[s]
            if "ops" not in r: continue
            o = r["ops"][al]; f = lambda k: "--" if k not in o else "{:.4f} / {:.1f}".format(*o[k]); gb = lambda k: "--" if k not in o else "/".join(f"{o[k][g]:.1f}" for g in GROUPS)
            Lm.append(f"| {s[:26]} ({r['eval_events']}, {r['eval_days']:.1f}) | {f('Lc')} | {f('Lb')} | {f('P')} | {gb('Lc_by_group')} | {gb('Lb_by_group')} |")
        a = float(al); Lm.append("| within 2x nominal (continuous-stream identities) | " + " | ".join(f"{sum(1 for s in C if k in res[s]['ops'][al] and res[s]['ops'][al][k][0] <= 2 * a)}/{len(C)}" for k in ("Lc", "Lb", "P")) + " | | |")
        Lm += ["", f"## incidents in the evaluation part, nominal {al}: fixed 1h / two-means / q99 ; attribution of fixed-1h incidents (any 1h / same service 1h / same service learned lag) ; exposure", "", "| identity | Lc incidents | Lc attributed | Lb incidents | Lb attributed | exposure any/svc/learned |", "|---|---|---|---|---|---|"]
        for s in S:
            r = res[s]
            if "inc" not in r: continue
            ic = lambda m: "--" if m not in r["inc"][al] else "/".join(str(r["inc"][al][m][w]) for w in ("fixed", "two_means", "q99")); at = lambda m: "--" if m not in r["attr"][al] else f"{r['attr'][al][m]['incidents']}: " + "/".join(str(r["attr"][al][m].get(k, "--")) for k in ("any_1h", "svc_1h", "svc_learned"))
            ex = "/".join("--" if r["exposure"].get(k) is None else f"{r['exposure'][k]:.2f}" for k in ("any_1h", "svc_1h", "svc_learned")); Lm.append(f"| {s[:26]} | {ic('Lc')} | {at('Lc')} | {ic('Lb')} | {at('Lb')} | {ex} |")
        Lm += ["", f"## attack event detection, nominal {al}", "", "| scenario | victim | n | Lc | Lb | P | Lb target group | no group fires (Lb) |", "|---|---|---|---|---|---|---|---|"]; agg = collections.defaultdict(list)
        for s in C:
            for k, d in sorted(res[s]["atk"].items()):
                x = d[al]; Lm.append(f"| {k} | {s[:18]} | {d['n']} | {x['Lc']:.2f} | {x['Lb']:.2f} | {x.get('P', float('nan')):.2f} | {x['Lb_tgt']:.2f} | {x['Lb_none']:.2f} |"); key = "T1" if k == "T1" else "scenarios"
                for m in ("Lc", "Lb", "P"):
                    if m in x: agg[(key, m)].append(x[m])
        Lm += ["", "- means: " + ", ".join(f"{k[0]} {k[1]} {np.mean(v):.3f} (n={len(v)})" for k, v in sorted(agg.items()))]
    Path(outp).with_suffix(".md").write_text("\n".join(Lm)); print("\n".join(Lm))


if __name__ == "__main__": main(sys.argv[1])
