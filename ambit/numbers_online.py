#!/usr/bin/env python3
"""Numbers of the online evaluation, recomputed from the result files and printed next to the values of the paper.

Covers Section VI-C (RQ2: Table IV and the paragraphs Budget, Detection and What the budget buys), Section VI-E (RQ4),
the paragraph "Attack scores admitted" of Section VI-F (RQ5) and the threshold range of Section V-B.

Inputs, all below results/ next to this file:
  ladder/online4.json                  online run over the full trace (ladder_online4.py)
  ladder/dump_<identity>.pkl           score dumps of the fixed-boundary comparison (ladder_dump.py)
  figdata/online_app-platform-role.json, figdata/incidents.json, figdata/slots_service-role-sso.json (fig_data.py)
  change/incidents_raw_exact.json      first-time incidents on raw identifiers (incidents_raw_exact.py)

usage: python numbers_online.py      prints the table and exits with status 1 if a row does not match"""
import json, pickle, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
GROUPS = ("act", "tgt", "val")
# budgets of ladder_online4.py in alerts per identity-day, with the column labels of Table IV
BUDGETS = (("1/30", 1.0 / 30.0), ("1/7", 1.0 / 7.0), ("1/3", 1.0 / 3.0), ("1", 1.0), ("3", 3.0), ("10", 10.0))
WEEK = 1.0 / 7.0
DAY = 1.0

# Table IV as printed, one value per budget in the order of BUDGETS
T4 = {
    "judged": ("11", "19", "19", "20", "20", "20"),
    "within": ("11/11", "18/19", "18/19", "19/20", "20/20", "20/20"),
    "incidents": ("23", "99", "223", "487", "1,119", "1,993"),
    "explained": ("0.48", "0.38", "0.29", "0.23", "0.15", "0.12"),
    "scenario": ("0.853", "0.855", "0.855", "0.879", "0.888", "0.893"),
    "foreign": ("0.616", "0.824", "0.864", "0.916", "0.935", "0.947"),
}

# numbers that the result files present do not give: (where, what, paper, reason)
# The 30-day windows of Table IV and of the Budget paragraph are in numbers_modules.py (results/ladder/online5.json).
UNAVAILABLE = [
    ("Sec. VI-F, Attack scores admitted", "size of the foreign-target set", "200",
     "the size of the set is a constant of ladder_online4.py and is not written to online4.json"),
]


def pct(x): return "{:.0f}%".format(100.0 * x)


def rows():
    R = []
    def add(where, what, paper, rec, ok=None):   # without an explicit test, a row is ok when the formatted value equals the printed one
        R.append((where, what, paper, rec, (rec == paper) if ok is None else bool(ok)))

    # ---- layout of online4.json: per identity n, span_days, judge[b], inc["Lu|b"], det["<set>|Lu|b"] = [mean, minimum, checkpoints], pois, gap
    on = json.loads((RES / "ladder" / "online4.json").read_text()); ids = sorted(on)
    def judged(b): return [s for s in ids if str(b) in on[s]["judge"]]
    def inc(s, b): return on[s]["inc"]["Lu|{}".format(b)]
    def within(s, b): return inc(s, b)["incidents"] / on[s]["judge"][str(b)]["days"] <= 2.0 * b   # incidents per day over the judged span
    def scen(s): return sorted({k.rsplit("|Lu|", 1)[0] for k in on[s]["det"]} - {"T1"})          # attack sets of the identity without the foreign-target set
    def det(s, name, b): return on[s]["det"].get("{}|Lu|{}".format(name, b))
    def scen_det(s, b, names=None):   # mean over the identity's scenarios of the mean over the points in time
        v = [det(s, n, b) for n in (scen(s) if names is None else names)]; v = [x[0] for x in v if x is not None]
        return float(np.mean(v)) if v else None
    def t1_det(s, b):
        x = det(s, "T1", b); return None if x is None else x[0]
    def mean_over(S, f, b):   # mean over the identities of S that have a value
        v = [f(s, b) for s in S]; v = [x for x in v if x is not None]
        return (float(np.mean(v)) if v else float("nan")), len(v)

    # ---- Sec. V-B, "the role's target threshold ranges from 5.9 to 8.7 over the trace" (b=1/7)
    tr = np.array(json.loads((RES / "figdata" / "online_app-platform-role.json").read_text())["trace"])   # rows: time, thresholds of the three groups, window length
    tgt = tr[:, 1 + GROUPS.index("tgt")]
    add("Sec. V-B", "app-platform-role, b=1/7: lowest target threshold over the trace", "5.9", "{:.1f}".format(tgt.min()))
    add("Sec. V-B", "app-platform-role, b=1/7: highest target threshold over the trace", "8.7", "{:.1f}".format(tgt.max()))

    # ---- Table IV (all rows but the 30-day windows)
    add("Table IV, caption", "identities in the trace", "22", str(len(ids)))
    for j, (lab, b) in enumerate(BUDGETS):
        J = judged(b); col = "col b=" + lab
        n_inc = sum(inc(s, b)["incidents"] for s in J); n_exp = sum(inc(s, b)["svc_1h"] for s in J)
        add("Table IV, row Identities judged, " + col, "identities with enough events to be judged", T4["judged"][j], str(len(J)))
        add("Table IV, row Within 2b, on average, " + col, "judged identities with at most 2b incidents per day over the judged span", T4["within"][j], "{}/{}".format(sum(within(s, b) for s in J), len(J)))
        add("Table IV, row Incidents, " + col, "incidents of the judged identities, before attribution", T4["incidents"][j], "{:,}".format(n_inc))
        add("Table IV, row Share explained, " + col, "incidents with a change call on one of their services at most 1 h before", T4["explained"][j], "{:.2f}".format(n_exp / n_inc))
        add("Table IV, row Scenario detection, " + col, "mean over the judged scenario victims", T4["scenario"][j], "{:.3f}".format(mean_over(J, scen_det, b)[0]))
        add("Table IV, row Foreign-target detection, " + col, "mean over the judged identities", T4["foreign"][j], "{:.3f}".format(mean_over(J, t1_det, b)[0]))

    # ---- Sec. VI-C, Budget
    J = judged(WEEK); n_week = sum(inc(s, WEEK)["incidents"] for s in J)
    add("Sec. VI-C, Budget", "identities judged at b=1/7, of all", "19 of 22", "{} of {}".format(len(J), len(ids)))
    add("Sec. VI-C, Budget", "incidents at b=1/7", "99", str(n_week))
    add("Sec. VI-C, Budget", "identities within 2b at b=1/7", "18 of 19", "{} of {}".format(sum(within(s, WEEK) for s in J), len(J)))
    for lab, b in BUDGETS[1:4]:   # "the exception, here and up to one alert per identity-day"
        add("Sec. VI-C, Budget", "identities above 2b at b=" + lab, "service-role-eks", ", ".join(s for s in judged(b) if not within(s, b)) or "none")
    span = max(on["service-role-eks"]["judge"][str(b)]["days"] for _, b in BUDGETS[1:4])
    add("Sec. VI-C, Budget", "service-role-eks: judged span in days at b=1/7 to 1", "<1", "{:.2f}".format(span), ok=span < 1.0)
    never = [s for s in ids if not on[s]["judge"]]; n_never = sum(v["incidents"] for s in never for v in on[s]["inc"].values())
    add("Sec. VI-C, Budget", "incidents of the identities never judged", "none", "none" if n_never == 0 else str(n_never))

    # ---- Sec. VI-C, Detection
    add("Sec. VI-C, Detection", "scenario detection at b=1/7", "0.855", "{:.3f}".format(mean_over(J, scen_det, WEEK)[0]))
    add("Sec. VI-C, Detection", "foreign-target detection at b=1/7", "0.824", "{:.3f}".format(mean_over(J, t1_det, WEEK)[0]))
    add("Sec. VI-C, Detection", "scenario detection at b=1", "0.879", "{:.3f}".format(mean_over(judged(DAY), scen_det, DAY)[0]))
    add("Sec. VI-C, Detection", "foreign-target detection at b=1", "0.916", "{:.3f}".format(mean_over(judged(DAY), t1_det, DAY)[0]))
    add("Sec. VI-C, Detection", "incidents at b=1", "487", str(sum(inc(s, DAY)["incidents"] for s in judged(DAY))))
    add("Sec. VI-C, Detection", "incidents at b=1/7", "99", str(n_week))
    add("Sec. VI-C, Detection", "scenario victims behind the scenario rate at b=1/7", "11", str(mean_over(J, scen_det, WEEK)[1]))
    # added scenarios: those of the online run that are not among the scenarios of the fixed-boundary score dumps
    dump = {f.stem[len("dump_"):]: pickle.loads(f.read_bytes()) for f in sorted((RES / "ladder").glob("dump_*.pkl"))}
    fixed = {(s, "{}|{}".format(st, sid)) for s, d in dump.items() for st, sid in d["atk"]}
    added = {(s, n) for s in ids for n in scen(s)} - fixed
    add("Sec. VI-C, Detection", "scenarios of the online run outside the fixed-boundary comparison", "8", str(len(added)))
    # "the 0.936 of RQ1": fixed boundary at b=1, thresholds from the first half of each dump (as in aggregate_budget.py), mean over the scenarios
    tpr = {}
    for s, d in dump.items():
        tt = d["tt"]; h = len(tt) // 2; k = int(np.floor(DAY / 3.0 * max((tt[h - 1] - tt[0]) / 86400.0, 1e-9))); th = {}
        for g in GROUPS:
            c = np.sort(d["sc"][g][:h])[::-1]; th[g] = c[k] if k < len(c) else -np.inf
        for key, trials in d["atk"].items():
            tpr.setdefault(key, []).append(float(np.mean([np.mean(np.any([t[g] > th[g] for g in GROUPS], 0)) for t in trials if len(t["act"])])))
    add("Sec. VI-C, Detection", "RQ1: scenario detection with a fixed boundary at b=1, mean over the {} scenarios".format(len(tpr)), "0.936", "{:.3f}".format(np.mean([np.mean(v) for v in tpr.values()])))
    # "four of its eight scenarios are detected at 0.68 to 0.85 on average and not at all at their worst point in time": the
    # scenarios whose mean over the points in time is above 0 and whose minimum over them is 0
    A = "app-platform-role"; sc = [det(A, n, WEEK) for n in scen(A)]
    avg0 = sorted(x[0] for x in sc if x[1] == 0.0 and x[0] > 0.0)
    add("Sec. VI-C, Detection", "app-platform-role: scenarios", "8", str(len(sc)))
    add("Sec. VI-C, Detection", "app-platform-role, b=1/7: scenarios detected on average and not at all at their worst point in time", "4", str(len(avg0)))
    add("Sec. VI-C, Detection", "their mean detection at b=1/7, lowest and highest", "0.68 to 0.85", "{:.2f} to {:.2f}".format(avg0[0], avg0[-1]) if avg0 else "none")
    S = "secaudit-role-b"; mine = sorted(n for s, n in added if s == S)
    add("Sec. VI-C, Detection", "secaudit-role-b: added scenarios", "6", str(len(mine)))
    add("Sec. VI-C, Detection", "secaudit-role-b: mean detection of its added scenarios at b=1/7", "0.16", "{:.2f}".format(scen_det(S, WEEK, mine)))

    # ---- Sec. VI-C, What the budget buys
    every = [s for s in ids if all(str(b) in on[s]["judge"] for _, b in BUDGETS)]; lo = BUDGETS[0][1]; hi = BUDGETS[-1][1]
    add("Sec. VI-C, What the budget buys", "identities judged at every budget", "11", str(len(every)))
    add("Sec. VI-C, What the budget buys", "on these, scenario detection at b=1/30", "0.853", "{:.3f}".format(mean_over(every, scen_det, lo)[0]))
    add("Sec. VI-C, What the budget buys", "on these, scenario detection at b=10", "0.934", "{:.3f}".format(mean_over(every, scen_det, hi)[0]))
    add("Sec. VI-C, What the budget buys", "on these, foreign-target detection at b=1/30", "0.616", "{:.3f}".format(mean_over(every, t1_det, lo)[0]))
    add("Sec. VI-C, What the budget buys", "on these, foreign-target detection at b=10", "0.925", "{:.3f}".format(mean_over(every, t1_det, hi)[0]))
    bs = sorted({float(k) for s in ids for k in on[s]["judge"]})
    add("Sec. VI-C, What the budget buys", "largest budget of the run over the smallest", "300", "{:.0f}".format(bs[-1] / bs[0]))
    # "two identities are detected poorly": scenario or foreign-target detection below one half at every budget at which the identity is judged
    def low(s, b): return any(x is not None and x < 0.5 for x in (scen_det(s, b), t1_det(s, b)))
    poor = [s for s in ids if on[s]["judge"] and all(low(s, b) for _, b in BUDGETS if str(b) in on[s]["judge"])]
    add("Sec. VI-C, What the budget buys", "identities with a detection below 0.5 at every budget at which they are judged", "secaudit-role-b, service-role-sso", ", ".join(poor) or "none")
    # "a new second-level target on almost every call of five of its ten actions": slots_<identity>.json rows are [group, N, D, target level];
    # the slot of the action name holds every event, so its D counts the actions; a second-level target slot counts when its p_new is at least 0.9
    sl = json.loads((RES / "figdata" / "slots_service-role-sso.json").read_text())
    n_act = max((N, D) for g, N, D, lev in sl if g == "act")[1]
    n_open = sum(1 for g, N, D, lev in sl if g == "tgt" and lev == 1 and (D + 0.5) / (N + 1.0) >= 0.9)
    add("Sec. VI-C, What the budget buys", "service-role-sso: actions whose second-level target slot has p_new >= 0.9, of its actions", "5 of 10", "{} of {}".format(n_open, n_act))

    # ---- Sec. VI-E, Explained incidents
    add("Sec. VI-E, Explained incidents", "incidents at b=1/7", "99", str(n_week))
    add("Sec. VI-E, Explained incidents", "share to which M4 attaches a change call", "38%", pct(sum(inc(s, WEEK)["svc_1h"] for s in J) / n_week))
    # Finding 6 on target kinds: figdata/incidents.json rows are [time, events, kinds, lag to a change call on any service, on a service of the incident]
    f6 = [i for v in json.loads((RES / "figdata" / "incidents.json").read_text())["ids"].values() for i in v["inc"]]
    add("Sec. VI-E, Explained incidents", "Finding 6, target kinds: first-time incidents at most 1 h after a change call on one of their services", "65%", pct(np.mean([i[4] <= 3600.0 for i in f6])))
    raw = json.loads((RES / "change" / "incidents_raw_exact.json").read_text())["per_identity"]
    add("Sec. VI-E, Explained incidents", "Finding 6, raw identifiers: the same share", "45%", pct(sum(v["same"] for v in raw.values()) / sum(v["incidents"] for v in raw.values())))

    # ---- Sec. VI-E, Misleading change calls: gap[<set>] is the share of the identity's own event times within 1 h after a change call on a service of the set
    g_t1 = [on[s]["gap"]["T1"] for s in J if "T1" in on[s]["gap"]]
    add("Sec. VI-E, Misleading change calls", "exposure to a change call on a service of the foreign-target set, median over the identities judged at b=1/7", "4%", pct(np.median(g_t1)))
    g_sc = float(np.median([np.median([on[s]["gap"][n] for n in scen(s)]) for s in J if scen(s)]))
    add("Sec. VI-E, Misleading change calls", "exposure to a change call on a service of a scenario, median over scenarios, then over the judged victims", "none", "none" if g_sc == 0.0 else pct(g_sc))

    # ---- Sec. VI-F, Attack scores admitted: pois["<first attack>|b"] = [later attack clean, later attack after the first, first repeated,
    #      later attack with the first also in the boundary, first repeated with it in the boundary, checkpoints], means over the points in time
    def pois(kind, col):   # mean over the scenario victims at b=1/7
        v = [on[s]["pois"]["{}|{}".format(kind, WEEK)][col] for s in ids if "{}|{}".format(kind, WEEK) in on[s].get("pois", {})]
        return float(np.mean(v)), len(v)
    add("Sec. VI-F, intro", "scenario victims in the two conditions at b=1/7", "11", str(pois("T1first", 0)[1]))
    for kind, name in (("SCfirst", "one scenario"), ("T1first", "the foreign-target set")):
        x = "{:.2f}".format(pois(kind, 2)[0]); add("Sec. VI-F, Attack scores admitted", "first attack ({}) repeated after its scores entered the window".format(name), "not at all", x, ok=x == "0.00")
        x = "{:.2f}".format(pois(kind, 4)[0]); add("Sec. VI-F, Attack scores admitted", "the same with its items also added to the boundary", "not at all", x, ok=x == "0.00")
    add("Sec. VI-F, Attack scores admitted", "later scenario, no first attack", "0.85", "{:.2f}".format(pois("T1first", 0)[0]))
    add("Sec. VI-F, Attack scores admitted", "later scenario after the foreign-target set", "0.41", "{:.2f}".format(pois("T1first", 1)[0]))
    add("Sec. VI-F, Attack scores admitted", "foreign-target set after one scenario", "0.83", "{:.2f}".format(pois("SCfirst", 1)[0]))
    return R


def main():
    R = rows(); head = ("where", "what", "paper", "recomputed", "ok")
    T = [head] + [(w, x, p, r, "ok" if o else "NOT OK") for w, x, p, r, o in R]; wd = [max(len(t[i]) for t in T) for i in range(5)]
    for n, t in enumerate(T):
        print("  ".join(c.ljust(wd[i]) for i, c in enumerate(t)).rstrip())
        if n == 0: print("  ".join("-" * w for w in wd))
    bad = [r for r in R if not r[4]]
    print("\n{} rows, {} ok, {} not ok".format(len(R), len(R) - len(bad), len(bad)))
    print("\nUNAVAILABLE ({}): numbers that the result files present do not give".format(len(UNAVAILABLE)))
    for where, what, paper, reason in UNAVAILABLE: print("  {} | {} | paper: {} | {}".format(where, what, paper, reason))
    sys.exit(1 if bad else 0)


if __name__ == "__main__": main()
