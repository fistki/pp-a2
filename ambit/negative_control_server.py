#!/usr/bin/env python3
"""Negative control for the fair-injection procedure.

Question: does the attack-injection procedure itself create the signal Ambit catches?  We push the victim's OWN
benign events through the path an attack scenario takes and score them with Ambit's frozen training boundary exactly as
ladder_dump.py scores the injected attack events of Table III (results/ladder/dump_<role>.pkl).

Path of an attack event of Table III, as read from the code:
  1. synthesizer (src/attacks/synthesize_attacks_v5.py attack_step / chain_fl_replay, used by v5 and v7;
     src/attacks/synthesize_pay_struct.py chain_pay_struct): the scenario fixes the action (an FL replay also fixes
     eventSource and errorCode from the flaws chain). rinstance := sample_rinstance(action, victim train pool from
     data/bigram_action_rinstance_monthly.json), or "<svc>:_default_" when the victim never did the action;
     payload := sample_payload(action) = a random RAW requestParameters dict for that action from data/payload_pool.json
     (fleet-wide reservoir); eventSource := "" and errorCode := "" (attack_step). pay_struct: (rinstance, payload) := a random
     pair from the victim's own training events for the action, whose identifiers are then rewritten (the rewrite is the
     attack itself and is not applied here). finalize_scenario re-draws inter-event times (KDE): times only.
  2. dump_fair_streams.py: E.normalise; relative gaps; diag_reinject.reinject_trial (rng seed 42*1000+trial, window 1500,
     jitter 0.3): mid-stream anchor, re-stamped times, merge with the real window; writes {a,t,r,e,rp} (eventSource dropped).
  3. ladder_dump.py: E.normalise; Boundary.score with the training boundary, frozen (reads a, r, e, rp only).

Benign scenarios: per identity, one per real scenario of that identity in the dump (same length = attack events per trial),
or lengths 10/20/30/40 when it has none; 8 trials each. A trial takes a contiguous run of L events of the evaluation half of
the continuous stream, starting at a position drawn with reinject_trial's anchor rule applied to the evaluation half; the run
is then injected with the same reinject_trial call and seed as the real trial of the same index.
Variants (same benign events, same random draws):
  inplace   the events where they sit in the continuous stream (no injection)
  inj       steps 2-3 only: own action, rinstance, errorCode, payload; only the time is re-stamped
  syn       steps 1-3 with the instantiation of the mirrored scenario's family (attack_step for v5/v7 non-FL and for the
            identity with no scenario; chain_fl_replay for FL-*: own eventSource/errorCode kept; pay_struct: own train pair)
  syn_step  steps 1-3 with attack_step instantiation for every scenario
  f_r / f_e / f_rp / f_rpflat   one field at a time (attack_step draws): rinstance resampled / errorCode cleared /
            payload := pool sample (raw) / payload := pool sample flattened with the extractor's depth-1 rule
  syn_flat  attack_step instantiation with the pool payload flattened (only the key format repaired)
Also: (a) instantiation check on the stored scenario JSONs (are attack payloads exact pool samples, rinstances from the train
pool, eventSource/errorCode empty); (b) the real Table III attack events re-scored with every payload that is an exact pool
sample flattened by the extractor's rule (counterfactual for the artefact).
Outputs only scores and slot kinds/status, no identifiers or payload values.
usage: python3 negative_control_server.py <out.pkl>"""
import collections, json, pickle, random, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import ladder_dump as LD                              # Boundary, slots, E: the scorer that wrote dump_*.pkl
from diag_reinject import parse_t, reinject_trial     # the injector used by dump_fair_streams.py
import __main__; __main__.NHIStats = LD.L.NHIStats
E = LD.E; D = LD.D; G = LD.GROUPS; ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src" / "attacks"))
import synthesize_attacks_v5 as S5                    # sample_rinstance, sample_payload, make_event, load_train_pool
S5.SPLITS_PATH = ROOT / "data" / "per_nhi_splits.json"; S5.MONTHLY_PATH = ROOT / "data" / "bigram_action_rinstance_monthly.json"
S5.PAYLOAD_POOL_PATH = ROOT / "data" / "payload_pool.json"
TRIALS = 8; SEED = 42; WH = 1500; JIT = 0.3; NOSCEN = (10, 20, 30, 40)
SCEN_JSON = {"v5": ROOT / "data" / "synthesized_attacks_v5.json", "v7": ROOT / "data" / "synthesized_attacks_v7.json",
             "pay_struct": ROOT / "data" / "synthesized_attacks_pay_struct.json"}
VARIANTS = ("inj", "syn", "syn_step", "f_r", "f_e", "f_rp", "f_rpflat", "syn_flat")
jd = lambda v: json.dumps(v, sort_keys=True, default=str)


def flatten_rp(rp):
    """verbatim from scripts/sub_nhi_extract_all_v2.py (wrote events_*.jsonl); copied here"""
    if rp is None:
        return {}
    if not isinstance(rp, dict):
        return {"__root__": rp}
    out = {}
    for k, v in rp.items():
        if isinstance(v, dict) and v:
            for ck, cv in v.items():
                out[f"{k}.{ck}"] = cv
        else:
            out[k] = v
    return out


def anchor(N, rng, window_half=WH):
    """the position rule of diag_reinject.reinject_trial for a stream of N events"""
    wh = min(window_half, max(20, (N - 10) // 3)); lo = max(int(0.1 * N), wh); hi = min(int(0.6 * N), N - wh)
    if hi <= lo: lo, hi = wh, N - wh
    if hi <= lo: lo, hi = 1, max(2, N - 1)
    return rng.randint(lo, hi)


def score(B, events):
    """group scores (m, 3) and, per group, (slot kind, status) of the slot that gives the group maximum"""
    sc = np.zeros((len(events), 3)); st = []
    for i, e in enumerate(events):
        a, sl = LD.slots(e); best = [(0.0, "", "")] * 3
        for g, slot, ident in sl:
            x, _ = B.item(a, slot, ident); j = G.index(g)
            if x > best[j][0]:
                N = B.N.get(slot, 0); best[j] = (x, slot[0], "new_slot" if N == 0 else ("open" if B.cnt[slot] is None else "new_ident"))
        s, _, _, _ = B.score(e)
        sc[i] = [s[g] for g in G]; st.append(tuple((b[1], b[2]) for b in best))
        assert all(abs(best[j][0] - sc[i][j]) < 1e-12 for j in range(3))
    return sc, st


def inject(scen_events, tfts, tf, tr):
    """steps 2-3: scenario JSON round trip, dump_fair_streams.py, fair-stream JSON round trip, ladder_dump.py normalise"""
    sc = json.loads(json.dumps({"events": scen_events}))["events"]
    atk_ev = [E.normalise(e) for e in sc if str(e.get("phase", "attack") or "attack").startswith("attack")]
    atk_ts = [parse_t(e["t"]) for e in atk_ev]
    rel = [0.0] + [max(0.0, atk_ts[i] - atk_ts[i - 1]) for i in range(1, len(atk_ts))]
    merged, is_attack = reinject_trial(tfts, tf, atk_ev, rel, random.Random(SEED * 1000 + tr), WH, JIT)
    out = json.loads(json.dumps([{"a": e["a"], "t": e["t"], "r": e["r"], "e": e["e"], "rp": e.get("rp", {})} for e in merged]))
    return [E.normalise(e) for e, f in zip(out, is_attack) if f]


def work(short):
    dump = pickle.loads((HERE / "results" / "ladder" / f"dump_{short}.pkl").read_bytes())
    specs = [(tag, sid, len(lst[0]["act"])) for (tag, sid), lst in sorted(dump["atk"].items())] or [("none", f"L{L}", L) for L in NOSCEN]
    ev = [E.normalise(e) for tr in json.loads((LD.CD / f"CONT-{short}.json").read_text())["trials"] for e in tr["events"]]
    n = len(ev); half = n // 2; NE = n - half
    src = {}
    for tag, sid, L in specs:
        for tr in range(TRIALS):
            s = anchor(NE, random.Random(f"src|{short}|{tag}|{sid}|{tr}")); assert s + L <= NE; src[(tag, sid, tr)] = s
    Lof = {(t, i): L for t, i, L in specs}; need = {ev[half + s + j]["a"] for (tag, sid, tr), s in src.items() for j in range(Lof[(tag, sid)])}
    has_ps = any(t == "pay_struct" for t, _, _ in specs)
    # training boundary (as ladder_dump.work, without the per-event training p-values it does not need here) + own (r, rp) pairs
    B = LD.Boundary(); own = collections.defaultdict(list)
    with (D / f"events_train_{short}.jsonl").open() as fh:
        for line in fh:
            raw = json.loads(line); e = E.normalise(raw); a, sl = LD.slots(e); B.update(a, sl)
            if has_ps and (raw.get("a") or "") in need and (raw.get("rp") or {}):   # synthesize_pay_struct.load_nhi_own_payloads
                own[raw.get("a") or ""].append((raw.get("r") or "", raw.get("rp") or {}))
    tf = [E.normalise(e) for e in E.load_test_events(short)]; tfts = [parse_t(e["t"]) for e in tf]
    splits = S5.load_splits(); monthly = S5.load_monthly(); ppool = S5.load_payload_pool()
    pk = [p for p in splits if S5.safe_short(p) == short]; assert len(pk) == 1; pool = S5.load_train_pool(pk[0], monthly, splits)
    pset = {a: {jd(x) for x in v} for a, v in ppool.items()}
    r = {"n": n, "half": half, "specs": specs, "trials": {}, "maxdiff_inplace": 0.0, "ps_fallback": 0, "ps_events": 0, "r_default": 0, "events": 0}
    for tag, sid, L in specs:
        fam = "pay_struct" if tag == "pay_struct" else ("fl" if sid.startswith("FL-") else "step"); out = []
        for tr in range(TRIALS):
            s = src[(tag, sid, tr)]; idx = half + s + np.arange(L); bev = [ev[i] for i in idx]
            rec = {"start": s, "family": fam, "actions": [b["a"] for b in bev]}
            sc, st = score(B, bev); rec["inplace"] = (sc, st)
            r["maxdiff_inplace"] = max(r["maxdiff_inplace"], float(np.max(np.abs(sc - np.stack([dump["sc"][g][idx] for g in G], 1)))))
            rng = random.Random(f"syn|{short}|{tag}|{sid}|{tr}"); rps = random.Random(f"ps|{short}|{tag}|{sid}|{tr}"); V = {v: [] for v in VARIANTS}
            for b in bev:
                a = b["a"]; t = S5.parse_t(b["t"]); mk = lambda rr, ss, ee, pp: S5.make_event(a, rr, t, "attack_burst", True, "", eventSource=ss, errorCode=ee, payload=pp)
                r_s, in_tr = S5.sample_rinstance(a, pool, rng, default_service=a.split(":")[0].lower() if ":" in a else "unknown")   # attack_step order
                p_s = S5.sample_payload(a, rng); r["events"] += 1; r["r_default"] += int(not in_tr)
                r_fl = r_s if in_tr else f"{(b['s'] or '').split('.')[0]}:_default_"                                               # chain_fl_replay default
                V["inj"].append(mk(b["r"], b["s"], b["e"], b["rp"]))
                V["syn_step"].append(mk(r_s, "", "", p_s))
                if fam == "step": V["syn"].append(mk(r_s, "", "", p_s))
                elif fam == "fl": V["syn"].append(mk(r_fl, b["s"], b["e"] or "", p_s))
                else:
                    r["ps_events"] += 1
                    if own.get(a): r_ps, p_ps = rps.choice(own[a]); V["syn"].append(mk(r_ps, "", "", dict(p_ps)))
                    else: r["ps_fallback"] += 1; V["syn"].append(mk(b["r"], "", "", b["rp"]))
                V["f_r"].append(mk(r_s, b["s"], b["e"], b["rp"])); V["f_e"].append(mk(b["r"], b["s"], "", b["rp"]))
                V["f_rp"].append(mk(b["r"], b["s"], b["e"], p_s)); V["f_rpflat"].append(mk(b["r"], b["s"], b["e"], flatten_rp(p_s)))
                V["syn_flat"].append(mk(r_s, "", "", flatten_rp(p_s)))
            for v, evs in V.items():
                inj = inject(evs, tfts, tf, tr); assert len(inj) == L; rec[v] = score(B, inj)
            out.append(rec)
        r["trials"][(tag, sid)] = out
    # (b) real attack events of Table III: original vs exact-pool payloads flattened
    r["atk_cf"] = {}; r["maxdiff_atk"] = 0.0
    for tag, dname in LD.SETS.items():
        for g_ in sorted((HERE / "results" / dname).glob("*.json")):
            if g_.name == "manifest.json": continue
            bl = json.loads(g_.read_text())
            if bl["short"] != short: continue
            lst = []
            for k, tr in enumerate(bl["trials"]):
                at = [E.normalise(e) for e, f in zip(tr["events"], tr["is_attack"]) if f]
                inpool = np.array([isinstance(e["rp"], dict) and jd(e["rp"]) in pset.get(e["a"], ()) for e in at], bool)
                fl = [dict(e, rp=flatten_rp(e["rp"])) if p else e for e, p in zip(at, inpool)]
                changed = np.array([jd(x["rp"]) != jd(y["rp"]) for x, y in zip(at, fl)], bool)
                so, sto = score(B, at); sf, stf = score(B, fl); lst.append({"orig": (so, sto), "flat": (sf, stf), "in_pool": inpool, "changed": changed, "actions": [e["a"] for e in at]})
                ref = dump["atk"][(tag, g_.stem)][k]
                if len(at): r["maxdiff_atk"] = max(r["maxdiff_atk"], float(np.max(np.abs(so - np.stack([ref[g] for g in G], 1)))))
            r["atk_cf"][(tag, g_.stem)] = lst
    # (a) instantiation check on the stored scenario JSONs
    ic = {}; trainr = {a: {x for x, _ in v} for a, v in pool.items()}
    for tag, p in SCEN_JSON.items():
        for s in json.loads(p.read_text())["scenarios"]:
            if S5.safe_short(s["target_nhi"]) != short or (tag, s["scenario_id"]) not in dump["atk"]: continue
            at = [e for e in s["events"] if str(e.get("phase", "attack") or "attack").startswith("attack")]
            pay = [e.get("payload") or {} for e in at]
            ic[(tag, s["scenario_id"])] = {"n": len(at),
                "payload_exact_pool_sample": int(sum(1 for e, q in zip(at, pay) if jd(q) in pset.get(e["action"], ()))),
                "payload_empty": int(sum(1 for q in pay if not q)),
                "payload_nested_top_level": int(sum(1 for q in pay if isinstance(q, dict) and any(isinstance(v, dict) and v for v in q.values()))),
                "rinstance_from_train_pool": int(sum(1 for e in at if e.get("rinstance", "") in trainr.get(e["action"], ()))),
                "rinstance_default": int(sum(1 for e in at if str(e.get("rinstance", "")).endswith(":_default_"))),
                "eventSource_empty": int(sum(1 for e in at if not e.get("eventSource"))),
                "errorCode_empty": int(sum(1 for e in at if not e.get("errorCode")))}
    r["inst_check"] = ic
    print(short, n, len(specs), "maxdiff", r["maxdiff_inplace"], r["maxdiff_atk"], flush=True)
    return short, r


def main(outp, only=None):
    shorts = sorted(json.loads(f.read_text())["short"] for f in LD.CD.glob("CONT-*.json"))
    if only: shorts = [s for s in shorts if s in only.split(",")]
    with Pool(5) as p: res = dict(p.map(work, sorted(shorts, key=lambda s: -(D / f"events_train_{s}.jsonl").stat().st_size), chunksize=1))
    Path(outp).write_bytes(pickle.dumps(res)); print("wrote", outp)


if __name__ == "__main__": main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
