#!/usr/bin/env python3
"""Numbers of Sec. VI-A (Setup) and Sec. VI-B (RQ1) of the paper, recomputed from the result files in results/.

rows() returns one tuple (where, what, paper, recomputed, ok) per number. "paper" is the value typed from the
manuscript, "recomputed" is computed here and printed in the same form, and ok says whether the two agree.

Inputs (all below this folder)
  results/ladder/dump_<identity>.pkl    group scores of Ambit on the test stream ("sc", times "tt") and on the
                                        attack trials of each scenario ("atk")
  results/cont, results/wr_table/base   per-event scores of TPP-3S, DeepCASE and AIRTAG on the test stream and on the
                                        attack trials, one file per seed
  results/wr_table/ours_lite.json       share of a scenario's attack events whose action the victim has used
  results/negative_control/negative_control.json, results/policy/policy_check.json    the checks on the corpus
  results/novel/novel_rate.json, results/ladder/online4.json    test events per identity, identities of the online runs

Thresholds, detection, first-event shares and the first-seen rules are computed as in aggregate_budget.py,
first_event.py and firstseen_rules.py, whose lines are copied below.

usage: python numbers_rq1.py      prints the table and exits with status 1 if a row does not agree
"""
import collections
import json
import pickle
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
LDR, CONT, WR = RES / "ladder", RES / "cont", RES / "wr_table"

SETS = ["v5", "v7", "pay_struct"]                    # corpus sets: G1, G2, PAYS
BUDGETS = (1.0 / 7.0, 1.0, 10.0)                     # alert events per identity-day
GROUPS = ("act", "tgt", "val")                       # action, target and value group of Ambit
LAB = {"tpp3s": "TPP-3S", "deepcase": "DeepCASE", "airtag": "AIRTAG"}
LEARNED = list(LAB.values())
FS_ACT, FS_ANY = "first-seen action", "first-seen any slot"
RULES = {FS_ACT: ("act",), FS_ANY: GROUPS}           # a first-seen rule alerts when a score of its groups is positive
COLS = LEARNED + [FS_ACT, FS_ANY, "Ambit"]           # column order of Table III
WITHIN = 0.95                                        # within-action: at least this share of events on used actions
WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]

# Numbers of the scope that the files in results/ cannot give: (where, what, paper, reason)
UNAVAILABLE = [
    ("Sec. VI-A, Baselines", "tuning budget of each learned baseline per seed", "about six GPU-hours",
     "results/ holds the per-event scores of the baselines, not their training or tuning logs"),
]


def RAW(r):
    """per-event scores of a baseline record"""
    return r.get("raw_full_attack", r.get("raw_attack"))


def thr(cal, k):
    """threshold that leaves at most k calibration scores above it (aggregate_budget.py)"""
    v = np.sort(cal)[::-1]
    return v[k] if k < len(v) else -np.inf


def over_budget(hits, b, days):
    """a run exceeds the budget when its alert events pass 2b per day and one event (aggregate_budget.py)"""
    return bool(hits > max(2 * b * days, 1.0))


def load_scores():
    """Per-scenario detection, first-event hits and budget flags of every method, from the stored scores."""
    man = json.loads((CONT / "manifest.json").read_text())
    dump = {f.stem[len("dump_"):]: pickle.loads(f.read_bytes()) for f in sorted(LDR.glob("dump_*.pkl"))}
    seeds = {m: sorted(int(re.search(r"seed(\d+)", f.name).group(1)) for f in CONT.glob(f"{m}_seed*_cont.json")) for m in LAB}
    info, th, victim, benign = {}, {}, {}, {}
    det = collections.defaultdict(lambda: collections.defaultdict(dict))     # det[method][b][scenario] = share of attack events that alert
    first = collections.defaultdict(lambda: collections.defaultdict(list))   # first[method][scenario] = per trial (first event alerts, one of the first three alerts), b = 1
    runs = collections.defaultdict(lambda: collections.defaultdict(list))    # runs[method][b] = (identity, above 2b) per run
    trial_hits = collections.defaultdict(dict)                               # trial_hits[b][scenario] = alert flags of Ambit per trial

    # Ambit and the two first-seen rules, from the score dumps
    for s, d in dump.items():
        tt = d["tt"]; n = len(tt); h = n // 2                                # calibration half [0, h), evaluation half [h, n)
        cd = max((tt[h - 1] - tt[0]) / 86400.0, 1e-9); ed = max((tt[-1] - tt[h]) / 86400.0, 1e-9)
        info[s] = (n, cd, ed); th[s] = {}
        ev = {g: d["sc"][g][h:] for g in GROUPS}; benign[s] = np.stack([ev[g] for g in GROUPS], 1)
        for b in BUDGETS:
            k = int(np.floor(b / 3.0 * cd)); t = {g: thr(d["sc"][g][:h], k) for g in GROUPS}; th[s][b] = t
            hit = np.any([ev[g] > t[g] for g in GROUPS], 0); runs["Ambit"][b].append((s, over_budget(hit.sum(), b, ed)))
            for key, lst in d["atk"].items():
                victim[key] = s
                tr = [np.any([x[g] > t[g] for g in GROUPS], 0) for x in lst if len(x["act"])]
                det["Ambit"][b][key] = float(np.mean([x.mean() for x in tr])); trial_hits[b][key] = tr
                if b == 1.0: first["Ambit"][key] = [(bool(x[0]), bool(x[:3].any())) for x in tr]
        for rule, gs in RULES.items():
            hits = int(np.any([ev[g] > 0 for g in gs], 0).sum())
            for b in BUDGETS: runs[rule][b].append((s, over_budget(hits, b, ed)))
            for key, lst in d["atk"].items():
                tr = [np.any([x[g] > 0 for g in gs], 0) for x in lst if len(x["act"])]
                for b in BUDGETS: det[rule][b][key] = float(np.mean([x.mean() for x in tr]))
                first[rule][key] = [(bool(x[0]), bool(x[:3].any())) for x in tr]

    # learned baselines: threshold from the calibration half of the test stream, attack scores from the injected streams
    by_seed = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list)))
    for meth, lab in LAB.items():
        for sd in seeds[meth]:
            blocks = collections.defaultdict(dict)
            for r in json.loads((CONT / f"{meth}_seed{sd}_cont.json").read_text()): blocks[r["scenario_id"]][r["seed"]] = RAW(r)
            cont = {}
            for sid, bl in blocks.items():
                x = np.concatenate([np.asarray(bl[i], float) for i in sorted(bl)])
                if len(x) == man[sid]["n_use"]: cont[man[sid]["short"]] = x
            atk, recs = {}, []
            for st in SETS:
                name = f"{meth}_seed{sd}_{st}" + ("_with_raw" if meth == "tpp3s" and st == "v5" else "")
                tr = collections.defaultdict(dict)
                for r in json.loads((WR / "base" / f"{name}.json").read_text()):
                    a = np.asarray(RAW(r), float); tr[r["scenario_id"]][r["seed"]] = a; recs.append(((st, r["scenario_id"]), a))
                for sid, bl in tr.items(): atk[(st, sid)] = [bl[i] for i in sorted(bl)]
            for b in BUDGETS:
                for s, x in cont.items():
                    if s not in info: continue
                    n, cd, ed = info[s]; h = n // 2; t = thr(x[:h], int(np.floor(b * cd))); hit = x[h:] > t
                    runs[lab][b].append((s, over_budget(hit.sum(), b, ed)))
                    for key, lst in atk.items():
                        if victim.get(key) == s: by_seed[lab][b][key].append(float(np.mean([np.mean(a > t) for a in lst if len(a)])))
                    if b == 1.0:                                             # first_event.py: every trial of every seed
                        for key, a in recs:
                            if victim.get(key) == s and len(a): first[lab][key].append((bool(a[0] > t), bool((a[:3] > t).any())))
    for lab in by_seed:
        for b in by_seed[lab]:
            for key, v in by_seed[lab][b].items(): det[lab][b][key] = float(np.mean(v))   # mean over the seeds
    return dict(info=info, th=th, victim=victim, benign=benign, det=det, first=first, runs=runs, trial_hits=trial_hits, seeds=seeds)


def rows():
    S = load_scores(); det, first, runs, victim = S["det"], S["first"], S["runs"], S["victim"]
    ids = sorted(S["info"])
    lite = json.loads((WR / "ours_lite.json").read_text())
    inv = {(st, s): r["_meta"]["in_vocab"] for st in SETS for s, r in lite[st].items()}
    keys = sorted(victim, key=lambda k: (SETS.index(k[0]), k[1]))                         # the scenarios of the corpus
    fam = {k: re.match(r"(A-COH|PAYS|SC|FL|CS|WR|AX|B)-", k[1]).group(1) for k in keys}   # family = prefix of the scenario id
    within = [k for k in keys if inv.get(k, 0) >= WITHIN]; outside = [k for k in keys if k not in within]
    linked = [k for k in keys if victim[k].startswith("service-role-")]                   # victims that are service-linked roles
    unlinked = [k for k in keys if k not in linked]; no_b = [k for k in keys if fam[k] != "B"]

    out = []

    def add(where, what, paper, rec):
        out.append((where, what, paper, rec, rec == paper))

    def mdet(m, b, ks):          # mean over scenarios of the per-scenario detection
        return float(np.mean([det[m][b][k] for k in ks if k in det[m][b]]))

    def mfirst(m, ks, i):        # mean over scenarios of the share of trials with an alert (i = 0 first event, 1 first three)
        return float(np.mean([np.mean([x[i] for x in first[m][k]]) for k in ks if first[m].get(k)]))

    def nruns(m, b):             # runs above 2b / runs
        return f"{sum(f for _, f in runs[m][b])}/{len(runs[m][b])}"

    # ---- Sec. VI-A, Data: "the ten identities with at least 2,000 test events, with each test stream cut to its first 150,000 events"
    novel = json.loads((RES / "novel" / "novel_rate.json").read_text())
    big = sorted(i for i, v in novel.items() if v["n_test"] >= 2000)
    add("Sec. VI-A, Data", "identities with at least 2,000 test events", "ten", WORDS[len(big)])
    add("Sec. VI-A, Data", "of these, identities with stored scores of the comparison", "ten", WORDS[len(set(big) & set(ids))])
    add("Sec. VI-A, Data", "longest test stream of the comparison (events)", "150,000", f"{max(S['info'][s][0] for s in ids):,}")
    add("Sec. VI-A, Data", "identities of the online runs", "22", str(len(json.loads((LDR / "online4.json").read_text()))))

    # ---- Sec. VI-A, Attacks: "The 38 scenarios target nine of these ten identities ... G2 repeats the ten replays of G1"
    add("Sec. VI-A, Attacks", "scenarios", "38", str(len(keys)))
    add("Sec. VI-A, Attacks", "identities the scenarios target", "nine", WORDS[len({victim[k] for k in keys})])
    g1 = {k[1] for k in keys if k[0] == "v5" and fam[k] in ("SC", "FL")}; g2 = {k[1] for k in keys if k[0] == "v7"}
    add("Sec. VI-A, Attacks", "replays (SC, FL) of G1 that G2 repeats", "ten", WORDS[len(g1 & g2)] if len(g1 & g2) == len(g1) else f"{len(g1 & g2)} of {len(g1)}")

    # ---- Sec. VI-A, Baselines: "trained it on the same training parts with five seeds"
    add("Sec. VI-A, Baselines", "seeds per learned baseline", "five", ", ".join(sorted({WORDS[len(v)] for v in S["seeds"].values()})))

    # ---- Table II: scenarios per family, all and within-action
    T2 = [("SC", ("SC",), "12", "0"), ("FL", ("FL",), "8", "2"), ("CS", ("CS",), "2", "0"), ("A-COH", ("A-COH",), "3", "0"),
          ("WR, AX", ("WR", "AX"), "6", "6"), ("B", ("B",), "3", "3"), ("PAYS", ("PAYS",), "4", "4")]
    for name, fs, p_all, p_in in T2:
        add(f"Table II, row {name}, col All", "scenarios of the family", p_all, str(sum(fam[k] in fs for k in keys)))
        add(f"Table II, row {name}, col Within-action", "of these, within-action", p_in, str(sum(fam[k] in fs for k in within)))
    add("Table II, row Total, col All", "scenarios", "38", str(len(keys)))
    add("Table II, row Total, col Within-action", "within-action scenarios", "15", str(len(within)))

    # ---- Table III, first block: mean detection per scenario
    T3A = [("b=1/7, all 38", BUDGETS[0], keys, ["0.292", "0.534", "0.666", "0.652", "0.948", "0.936"]),
           ("b=1, all 38", 1.0, keys, ["0.387", "0.598", "0.666", "0.652", "0.948", "0.936"]),
           ("within-action (15)", 1.0, within, ["0.397", "0.509", "0.487", "0.144", "0.884", "0.853"]),
           ("outside-action (23)", 1.0, outside, ["0.381", "0.656", "0.783", "0.984", "0.990", "0.990"]),
           ("b=10, all 38", 10.0, keys, ["0.590", "0.643", "0.668", "0.652", "0.948", "0.936"])]
    for name, b, ks, paper in T3A:
        for m, p in zip(COLS, paper): add(f"Table III, row {name}, col {m}", f"mean detection over {len(ks)} scenarios", p, f"{mdet(m, b, ks):.3f}")
    add("Table III, row label within-action", "within-action scenarios", "15", str(len(within)))
    add("Table III, row label outside-action", "outside-action scenarios", "23", str(len(outside)))

    # ---- Table III, second block: checks on the corpus at b = 1
    # keys flattened / values ignored: attack events rescored by negative_control.py, mean over the scenarios
    nc = json.loads((RES / "negative_control" / "negative_control.json").read_text()); cf = nc["attack_counterfactual"]["per_scenario"]
    ncm = lambda budget, field: float(np.mean([r[budget][field] for r in cf.values()]))
    flat = {FS_ANY: ncm("firstseen", "pool_payload_flattened"), "Ambit": ncm("1", "pool_payload_flattened")}
    noval = {FS_ANY: ncm("firstseen", "val_group_ignored"), "Ambit": ncm("1", "val_group_ignored")}
    for m, p in ((FS_ANY, "0.924"), ("Ambit", "0.911")): add(f"Table III, row keys flattened (38), col {m}", "mean detection, pool parameters flattened", p, f"{flat[m]:.3f}")
    for m, p in ((FS_ANY, "0.652"), ("Ambit", "0.652")): add(f"Table III, row values ignored (38), col {m}", "mean detection, value group ignored", p, f"{noval[m]:.3f}")
    add("Table III, row labels keys flattened and values ignored", "scenarios rescored", "38", str(len(cf)))
    # allowed events: only the attack events that the victim's policy allows (policy simulator), from policy_check.py
    pc = json.loads((RES / "policy" / "policy_check.json").read_text()); ps = pc["per_scenario"]
    some = [k for k, r in ps.items() if r["policy_known"] and r["counts"]["sim"].get("allowed", 0) > 0]   # scenarios with an allowed event
    alw = pc["table_vi_b1"]["all"]["allowed events, simulator resource * (policy-known)"]
    for m, name, p in (("TPP-3S", "TPP-3S", "0.247"), ("DeepCASE", "DeepCASE", "0.505"), ("AIRTAG", "AIRTAG", "0.549"), (FS_ANY, "FS any slot", "0.917")):
        add(f"Table III, row allowed events (26), col {m}", "mean detection of allowed events, as stored by policy_check.py", p, f"{alw[name]['detection']:.3f}")
    add("Table III, row allowed events (26), col Ambit", "mean over the scenarios of the detection of allowed events", "0.898", f"{np.mean([ps[k]['ambit_detection']['sim'] for k in some]):.3f}")
    add("Table III, row label allowed events", "scenarios with a known policy and an allowed event", "26", str(len(some)))
    # without the B scenarios, and without the scenarios on service-linked victims: means over the subset
    for m, p in (("TPP-3S", "0.358"), ("DeepCASE", "0.586"), ("AIRTAG", "0.655"), ("Ambit", "0.959")):
        add(f"Table III, row without B (35), col {m}", f"mean detection over {len(no_b)} scenarios", p, f"{mdet(m, 1.0, no_b):.3f}")
    add("Table III, row label without B", "scenarios outside family B", "35", str(len(no_b)))
    for m, p in zip(COLS, ["0.333", "0.531", "0.588", "0.746", "0.974", "0.958"]):
        add(f"Table III, row not service-linked (29), col {m}", f"mean detection over {len(unlinked)} scenarios", p, f"{mdet(m, 1.0, unlinked):.3f}")
    add("Table III, row label not service-linked", "scenarios whose victim is not a service-linked role", "29", str(len(unlinked)))

    # ---- Table III, third block: trials with an alert at b = 1, and runs above 2b
    for m, p in zip(COLS, ["0.466", "0.622", "0.663", "0.605", "0.895", "0.895"]):
        add(f"Table III, row first attack event, col {m}", "share of trials whose first attack event alerts", p, f"{mfirst(m, keys, 0):.3f}")
    for m, p in zip(COLS, ["0.528", "0.699", "0.663", "0.658", "1.000", "0.974"]):
        add(f"Table III, row within first three, col {m}", "share of trials with an alert in the first three attack events", p, f"{mfirst(m, keys, 1):.3f}")
    for m, p in zip(COLS, ["21/50", "2/50", "12/50", "1/10", "6/10", "0/10"]):
        add(f"Table III, row Runs above 2b, col {m}", "runs whose alert events exceed 2b per day, b = 1", p, nruns(m, 1.0))

    # ---- Sec. VI-B, Detection
    add("Sec. VI-B, Detection", "Ambit, mean detection at b = 1", "0.936", f"{mdet('Ambit', 1.0, keys):.3f}")
    best = max(LEARNED, key=lambda m: mdet(m, 1.0, keys))
    add("Sec. VI-B, Detection", "strongest learned baseline at b = 1", "AIRTAG", best)
    add("Sec. VI-B, Detection", "its mean detection at b = 1", "0.666", f"{mdet(best, 1.0, keys):.3f}")
    add("Sec. VI-B, Detection", "Ambit, trials whose first attack event alerts", "0.895", f"{mfirst('Ambit', keys, 0):.3f}")
    add("Sec. VI-B, Detection", "AIRTAG, trials whose first attack event alerts", "0.663", f"{mfirst('AIRTAG', keys, 0):.3f}")
    # "its thresholds change between budgets only on service-role-ecs and no attack event scores between them"
    changed = [s for s in ids if any(S["th"][s][b][g] != S["th"][s][1.0][g] for b in BUDGETS for g in GROUPS)]
    add("Sec. VI-B, Detection", "identities whose Ambit thresholds differ between the three budgets", "service-role-ecs", ", ".join(changed))
    flips = sum(int((x != y).sum()) for b in BUDGETS for k in keys if victim[k] in changed for x, y in zip(S["trial_hits"][b][k], S["trial_hits"][1.0][k]))
    add("Sec. VI-B, Detection", "attack events there whose alert differs between the budgets", "no", "no" if flips == 0 else str(flips))

    # ---- Sec. VI-B, Budget
    add("Sec. VI-B, Budget", "identities on which Ambit stays within 2b, b = 1", "ten", WORDS[sum(not f for _, f in runs["Ambit"][1.0])])
    n_over = [sum(f for _, f in runs[m][1.0]) for m in LEARNED]
    add("Sec. VI-B, Budget", "learned baselines, fewest runs above 2b", "2", str(min(n_over)))
    add("Sec. VI-B, Budget", "learned baselines, most runs above 2b", "21", str(max(n_over)))
    add("Sec. VI-B, Budget", "runs of a learned baseline (identity and seed)", "50", ", ".join(sorted({str(len(runs[m][1.0])) for m in LEARNED})))
    above = [s for s, f in runs[FS_ANY][1.0] if f]
    add("Sec. VI-B, Budget", "identities on which the rule over all slots exceeds 2b", "six", WORDS[len(above)])
    # the rule's benign alert events on these identities: events of the evaluation half with a positive group score.
    # The score of an event is its largest group score, since Ambit alerts when any group passes its threshold.
    med = {}
    for s in above:
        x = S["benign"][s]; med[s] = float(np.median(x.max(1)[(x > 0).any(1)]))
    low = [s for s in above if f"{med[s]:.1f}" == "0.0"]; high = [s for s in above if s not in low]
    add("Sec. VI-B, Budget", "of the six, identities where these events have a median score of 0.0 (near zero)", "three", WORDS[len(low)])
    add("Sec. VI-B, Budget", "the other identities of the six", "three", WORDS[len(high)])
    add("Sec. VI-B, Budget", "lowest median score on these other identities", "1.5", f"{min(med[s] for s in high):.1f}")
    add("Sec. VI-B, Budget", "highest median score on these other identities", "5.7", f"{max(med[s] for s in high):.1f}")
    zero = [s for s in ids if s not in above and all(S["th"][s][1.0][g] == 0 for g in GROUPS)]
    add("Sec. VI-B, Budget", "remaining identities whose three thresholds are zero at b = 1", "four", WORDS[len(zero)])
    add("Sec. VI-B, Budget", "identities on which the rule over the action group exceeds 2b", "one", WORDS[sum(f for _, f in runs[FS_ACT][1.0])])
    add("Sec. VI-B, Budget", "rule over the action group, mean detection of within-action scenarios", "0.144", f"{mdet(FS_ACT, 1.0, within):.3f}")

    # ---- Sec. VI-B, Misses
    add("Sec. VI-B, Misses", "Ambit, mean detection of outside-action scenarios", "0.990", f"{mdet('Ambit', 1.0, outside):.3f}")
    add("Sec. VI-B, Misses", "Ambit, mean detection of within-action scenarios", "0.853", f"{mdet('Ambit', 1.0, within):.3f}")
    lowest = sorted(keys, key=lambda k: det["Ambit"][1.0][k])[:3]
    add("Sec. VI-B, Misses", "the three scenarios with the lowest detection of Ambit, lowest first", "WR-RATE-1, B-RHYTHM-1, B-BURST-1", ", ".join(k[1] for k in lowest))

    # ---- Sec. VI-B, Validity of the corpus
    # "0.238 of the victims' own benign events alert when given such parameters": mean over the ten identities
    syn = float(np.mean([r["alert_share"]["syn"]["1"] for r in nc["per_identity"].values()]))
    add("Sec. VI-B, Validity", "own benign events that alert with the generator's parameters, mean over identities", "0.238", f"{syn:.3f}")
    add("Sec. VI-B, Validity", "Ambit, mean detection with the parameters flattened", "0.911", f"{flat['Ambit']:.3f}")
    add("Sec. VI-B, Validity", "Ambit, mean detection with request values ignored", "0.652", f"{noval['Ambit']:.3f}")
    # "31% of the outside-action events are not allowed by the victim's policy": events of outside-action scenarios with a known policy
    known_out = [r for k, r in ps.items() if r["policy_known"] and tuple(k.split("|")) in outside]
    n_ev = sum(r["events"] for r in known_out); n_ok = sum(r["counts"]["sim"].get("allowed", 0) for r in known_out)
    add("Sec. VI-B, Validity", "outside-action events that the victim's policy does not allow", "31%", f"{100.0 * (n_ev - n_ok) / n_ev:.0f}%")
    add("Sec. VI-B, Validity", "scenarios with at least one allowed event", "26", str(len(some)))
    add("Sec. VI-B, Validity", "scenarios on service-linked victims", "Nine", WORDS[len(linked)].capitalize())
    add("Sec. VI-B, Validity", "scenarios of the corpus", "38", str(len(keys)))
    add("Sec. VI-B, Validity", "service-linked roles among the victims", "three", WORDS[len({victim[k] for k in linked})])
    add("Sec. VI-B, Validity", "AIRTAG, mean detection on these scenarios", "0.918", f"{mdet('AIRTAG', 1.0, linked):.3f}")
    add("Sec. VI-B, Validity", "Ambit, mean detection on these scenarios", "0.866", f"{mdet('Ambit', 1.0, linked):.3f}")
    add("Sec. VI-B, Validity", "the other scenarios", "29", str(len(unlinked)))

    # ---- Fig. 6: the mean rows, printed with two decimals
    for m, p in zip(LEARNED + ["Ambit"], ["0.40", "0.51", "0.49", "0.85"]):
        add(f"Fig. 6(a), row mean of the 15, col {m}", f"mean detection over {len(within)} within-action scenarios, b = 1", p, f"{mdet(m, 1.0, within):.2f}")
    for m, p in zip(LEARNED + ["Ambit"], ["0.38", "0.66", "0.78", "0.99"]):
        add(f"Fig. 6(b), row mean of the 23, col {m}", f"mean detection over {len(outside)} outside-action scenarios, b = 1", p, f"{mdet(m, 1.0, outside):.2f}")
    return out


def main():
    R = rows()
    tab = [("where", "what", "paper", "recomputed", "ok")] + [(w, x, p, r, "ok" if o else "NOT OK") for w, x, p, r, o in R]
    wid = [max(len(t[i]) for t in tab) for i in range(5)]
    for t in tab: print("  ".join(c.ljust(wid[i]) for i, c in enumerate(t)).rstrip())
    bad = [r for r in R if not r[4]]
    print(f"\n{len(R)} rows, {len(R) - len(bad)} ok, {len(bad)} not ok")
    print("\nNot recomputable from the files in results/:")
    for w, x, p, why in UNAVAILABLE: print(f"  {w}: {x} (paper: {p}). Reason: {why}.")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
