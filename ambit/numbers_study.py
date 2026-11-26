#!/usr/bin/env python3
"""Numbers of Sec. IV (Characterizing NHI Behavior) and Sec. VII (Limits) of the paper, recomputed from results/.

rows() returns one tuple (where, what, paper, recomputed, ok) per number. "paper" is the value typed from the
manuscript, "recomputed" is computed here and printed in the same form, and ok says whether the two agree.

Inputs (all below this folder)
  results/novel/novel_rate.json            events per identity and split, actions new in the test part (novel_rate.py)
  results/figdata/growth_<identity>.json   per active day: events, distinct actions, distinct (action, target kind) pairs
  results/figdata/slots_<identity>.json    per slot: group, observations N, distinct identifiers D
  results/figdata/incidents.json           first-time incidents on target kinds with their lag to a change call
  results/change/*.json                    the same on raw identifiers, active hours, who issues change calls (stored)
  results/iam_gap/act_gap_paged.txt        granted and used actions per identity and service (stored)
  results/flaws_real/flaws_real.json       use of the exposed credential in the flaws.cloud trace (flaws_real.py)
  results/ladder/firstseen_rules.json      alert events per day of the first-seen rules (firstseen_rules.py)
  results/ladder/slot_counts.json          slot counts of the tag queries of app-platform-role (slot_counts.py)
  results/change/first_time_app-platform-role.json   first-time events by action and resource type (first_time_events.py)
  results/floor/floor.json                 volume floor per identity (excess_floor.py)
  results/cohort_explore/report.json       targets new to an identity that another identity had touched (cohort_explore.py)

usage: python numbers_study.py      prints the table and exits with status 1 if a row does not agree
"""
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / "results"

UNAVAILABLE = [
    ("Sec. IV, Finding 5", "volume of one identity varies by more than an order of magnitude from day to day", "several identities",
     "a reading of Figure 2(b), not a number"),
]


def load(rel):
    return json.loads((RES / rel).read_text())


def rows():
    out = []

    def add(where, what, paper, rec, ok=None):
        out.append((where, what, str(paper), str(rec), (str(paper) == str(rec)) if ok is None else bool(ok)))

    novel = load("novel/novel_rate.json")
    ids = sorted(novel)
    growth = {s: load(f"figdata/growth_{s}.json") for s in ids}
    slots = {s: load(f"figdata/slots_{s}.json") for s in ids}

    # ---- opening paragraph of Sec. IV
    n_train = {s: novel[s]["n_train"] for s in ids}
    n_test = {s: novel[s]["n_test"] for s in ids}
    total = sum(n_train.values()) + sum(n_test.values())
    add("Sec. IV, opening", "identities", "22", len(ids))
    add("Sec. IV, opening", "events of the trace", "9.68 million", "{:.2f} million".format(total / 1e6))
    add("Sec. IV, opening", "smallest training part, events", "58", min(n_train.values()))
    add("Sec. IV, opening", "largest training part, events", "4.8 million", "{:.1f} million".format(max(n_train.values()) / 1e6))
    active = {s: len(growth[s]["days"]) for s in ids}                       # one row per day with at least one event
    add("Sec. IV, opening", "identities active on fewer than 30 days", "ten", ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"][sum(1 for s in ids if active[s] < 30)] if sum(1 for s in ids if active[s] < 30) <= 10 else sum(1 for s in ids if active[s] < 30))

    # ---- Finding 1: granted and used actions (provider's action-level records)
    g = {}
    for line in (RES / "iam_gap" / "act_gap_paged.txt").read_text().splitlines():
        if not line.strip():
            continue
        name, _svc, granted, used, _ = line.split("|")
        a = g.setdefault(name, [0, 0])
        a[0] += int(granted)
        a[1] += int(used)
    add("Sec. IV, Finding 1", "identities whose roles still exist", "18", len(g))
    add("Sec. IV, Finding 1", "actions granted to them", "35,800", "{:,}".format(sum(v[0] for v in g.values())))
    add("Sec. IV, Finding 1", "actions they used", "459", sum(v[1] for v in g.values()))
    unused = {s: 1.0 - v[1] / v[0] for s, v in g.items()}
    add("Sec. IV, Finding 1", "share left unused by the median identity", "83%", "{:.0f}%".format(100 * statistics.median(unused.values())))
    sl = sorted(unused[s] for s in unused if s.startswith("service-role-"))
    add("Sec. IV, Finding 1", "service-linked roles among them", "six", {6: "six"}.get(len(sl), len(sl)))
    add("Sec. IV, Finding 1", "smallest unused share of a service-linked role", "58%", "{:.0f}%".format(100 * sl[0]))
    add("Sec. IV, Finding 1", "largest unused share of a service-linked role", "94%", "{:.0f}%".format(100 * sl[-1]))
    admin = sorted((v[0], v[1]) for v in g.values() if v[0] > 10000)
    add("Sec. VII, The operator in the loop", "roles with an administrator policy (more than 10,000 granted actions)", "three", {3: "three"}.get(len(admin), len(admin)))

    # ---- Finding 2: closed behavior
    add("Sec. IV, Finding 2", "benign test events", "1,718,784", "{:,}".format(sum(n_test.values())))
    new_ev = sum(novel[s]["new_events"] for s in ids)
    add("Sec. IV, Finding 2", "test events with an action not issued in training", "2,393", "{:,}".format(new_ev))
    add("Sec. IV, Finding 2", "their share", "0.14%", "{:.2f}%".format(100.0 * new_ev / sum(n_test.values())))
    add("Sec. IV, Finding 2", "identities that issue none", "19", sum(1 for s in ids if novel[s]["new_events"] == 0))
    long_ids = [s for s in ids if active[s] >= 30]
    add("Sec. IV, Finding 2", "identities active on at least 30 days", "12", len(long_ids))
    day90 = []
    for s in long_ids:
        days = growth[s]["days"]                                             # [day, events, actions so far, pairs so far]
        final = days[-1][3]
        day90.append(next(d[0] for d in days if d[3] >= 0.9 * final))
    add("Sec. IV, Finding 2", "day by which half of them hold 90% of their final set of pairs", "33", "{:g}".format(statistics.median(day90)), ok=round(statistics.median(day90)) == 33)

    # ---- Finding 3: the exposed credential of the flaws.cloud trace
    fl = load("flaws_real/flaws_real.json")["A"]["flaws"]
    add("Sec. IV, Finding 3", "sessions that use the exposed credential", "783", fl["sessions"])
    add("Sec. IV, Finding 3", "distinct actions they attempt", "778", fl["distinct_actions_all"])
    add("Sec. IV, Finding 3", "actions that ever succeed", "six", {6: "six"}.get(fl["allowed_actions"], fl["allowed_actions"]))
    add("Sec. IV, Finding 3", "sessions with at least five events", "121", fl["sessions_ge5"])
    add("Sec. IV, Finding 3", "of these, share that stays inside the allowed set", "none", "none" if fl["stay_share"] == 0 else fl["stay_share"])
    add("Sec. IV, Finding 3", "index of the first event outside the allowed set, median session", "first event", "first event" if fl["first_out_index_median"] == 0 else fl["first_out_index_median"])

    # ---- Finding 4: slots differ in how closed they are
    allslots = [x for s in ids for x in slots[s]]                             # [group, N, D, level]
    add("Fig. 3, caption", "slots of the 22 identities", "2,283", "{:,}".format(len(allslots)))
    big = [(x[2] + 0.5) / (x[1] + 1.0) for x in allslots if x[1] >= 100]       # p_new of Equation 2
    add("Sec. IV, Finding 4", "slots with at least 100 observations", "1,358", "{:,}".format(len(big)))
    add("Sec. IV, Finding 4", "of these, share with p_new <= 0.01", "72%", "{:.0f}%".format(100.0 * sum(1 for p in big if p <= 0.01) / len(big)))
    add("Sec. IV, Finding 4", "of these, share with p_new > 0.1", "2.1%", "{:.1f}%".format(100.0 * sum(1 for p in big if p > 0.1) / len(big)))
    sc = RES / "ladder" / "slot_counts.json"
    if sc.exists():
        sc = json.loads(sc.read_text())
        by = {r["slot"]: r for r in sc["slots"]}
        add("Sec. IV, Finding 4", "tag queries of app-platform-role in training", "436,874", "{:,}".format(sc["events_of_action"]))
        add("Sec. IV, Finding 4", "distinct identifiers at the cluster level", "54", by["(T, a, 2)"]["D"])
        add("Sec. IV, Finding 4", "distinct identifiers at the task level", "459", by["(T, a, 3)"]["D"])
        add("Sec. V-B", "score of a task the role has not queried", "6.0", "{:.1f}".format(by["(T, a, 3)"]["score_of_unused"]))
        add("Sec. V-B", "score of a cluster it has not touched", "8.3", "{:.1f}".format(by["(T, a, 2)"]["score_of_unused"]))
        add("Sec. V-B", "score of a service it has not used", "11.0", "{:.1f}".format(by["(T, a, 0)"]["score_of_unused"]))
    else:
        UNAVAILABLE.append(("Sec. IV, Finding 4 and Sec. V-B", "slot counts and scores of the tag queries", "436,874; 54; 459; 6.0; 8.3; 11.0", "run slot_counts.py app-platform-role ListTagsForResource results/ladder/slot_counts.json"))
    fs = load("ladder/firstseen_rules.json")
    perday = fs["first-seen any slot"]["alert_events_per_day"]                 # the ten identities with a continuous test stream
    quiet = [s for s, v in perday.items() if v < 1.0]
    loud = sorted(v for v in perday.values() if v >= 1.0)
    add("Sec. IV, Finding 4", "identities compared", "ten", {10: "ten"}.get(len(perday), len(perday)))
    add("Sec. IV, Finding 4", "identities on which the rule on any unused identifier hardly alerts", "four", {4: "four"}.get(len(quiet), len(quiet)))
    add("Sec. IV, Finding 4", "fewest alert events a day on the other six", "43", "{:.0f}".format(loud[0]))
    add("Sec. IV, Finding 4", "most alert events a day on the other six", "10,680", "{:,.0f}".format(loud[-1]))
    at = fs["first-seen action and target"]["alert_events_per_day"]
    add("Sec. IV, Finding 4", "of the six, identities on which the rule on actions and targets alerts", "three", {3: "three"}.get(sum(1 for s, v in perday.items() if v >= 1.0 and at[s] >= 1.0), "?"))

    # ---- Finding 5: volume
    med = {s: statistics.median(d[1] for d in growth[s]["days"]) for s in ids}
    lo = min(med, key=med.get)
    hi = max(med, key=med.get)
    add("Sec. IV, Finding 5", "identity with the smallest median of events per active day", "service-role-elb", lo)
    add("Sec. IV, Finding 5", "that median", "1", "{:g}".format(med[lo]))
    add("Sec. IV, Finding 5", "identity with the largest median", "app-platform-role", hi)
    add("Sec. IV, Finding 5", "that median", "20,822", "{:,.0f}".format(med[hi]))

    def per_day(s):                                                            # events over the 24-hour periods since the first event
        return growth[s]["n"] / (growth[s]["days"][-1][0] + 1)
    add("Sec. IV, Finding 5", "app-platform-role, events a day on average", "20,515", "{:,.0f}".format(per_day("app-platform-role")))
    add("Sec. IV, Finding 5", "analytics-lambda-role, events a day on average", "159", "{:,.0f}".format(per_day("analytics-lambda-role")))
    add("Sec. IV, Finding 5", "events a day that a rate of 0.1% flags on app-platform-role", "about 20", "{:.1f}".format(0.001 * per_day("app-platform-role")), ok=round(0.001 * per_day("app-platform-role"), -1) == 20)
    add("Sec. IV, Finding 5", "days per flagged event on analytics-lambda-role at that rate", "six", "{:.1f}".format(1.0 / (0.001 * per_day("analytics-lambda-role"))), ok=round(1.0 / (0.001 * per_day("analytics-lambda-role"))) == 6)

    # ---- Finding 6 and Table I: first-time behavior and change calls
    ecs = growth["service-role-ecs"]["days"]
    inc_pairs = {d[0]: d[3] - (ecs[i - 1][3] if i else 0) for i, d in enumerate(ecs)}
    add("Sec. IV, Finding 6", "service-role-ecs: pairs added on days 242 and 243", "40", inc_pairs.get(242, 0) + inc_pairs.get(243, 0))
    add("Sec. IV, Finding 6", "service-role-ecs: pairs in all", "105", ecs[-1][3])
    sb = growth["secaudit-role-b"]["days"]
    newdays = [d[0] for i, d in enumerate(sb) if d[3] > (sb[i - 1][3] if i else 0)]
    add("Sec. IV, Finding 6", "secaudit-role-b: days with new pairs after day 14", "8", sum(1 for d in newdays if d > 14))

    attr = load("change/attr.json")
    add("Sec. IV, Finding 6", "change calls of the account", "18,125", "{:,}".format(attr["change_calls"]))
    add("Sec. VII, One account", "of these, from deployment services", "53", sum(n for who, n in attr["who"] if who.startswith("tool:")))

    inc = load("figdata/incidents.json")["ids"]                               # inc rows: [start, events, kinds, lag to any change call, lag to one on a service of the incident]
    kinds = [i for s in ids for i in inc[s]["inc"]]
    raw = load("change/incidents_raw_exact.json")
    add("Table I, raw identifiers", "incidents, 22 identities", "419", raw["incidents"])
    add("Table I, target kinds", "incidents, 22 identities", "118", len(kinds))
    add("Table I, raw identifiers", "incidents of app-platform-role", "264", raw["per_identity"]["app-platform-role"]["incidents"])
    add("Table I, target kinds", "incidents of app-platform-role", "41", len(inc["app-platform-role"]["inc"]))
    add("Table I, raw identifiers", "its first-time events", "662", attr["ids"]["app-platform-role"]["events"])
    ft = RES / "change" / "first_time_app-platform-role.json"
    if ft.exists():
        ft = json.loads(ft.read_text())
        tags = [(k, n) for a, k, n in ft["by_action_and_resource_type"] if a == "ListTagsForResource"]
        on_tasks = sum(n for k, n in tags if k == "ecs/task")
        add("Table I, raw identifiers", "its first-time events, recounted on the released identifiers", "662", ft["first_time_events"])
        add("Table I, raw identifiers", "tag queries on single tasks among them", "548", on_tasks)
    else:
        UNAVAILABLE.append(("Table I, raw identifiers", "tag queries on single tasks among the first-time events of app-platform-role", "548", "run first_time_events.py app-platform-role results/change/first_time_app-platform-role.json"))
    add("Table I, target kinds", "its first-time events", "145", sum(i[1] for i in inc["app-platform-role"]["inc"]))
    add("Table I, raw identifiers", "incidents with a change call at most 1 h before, any service", "0.61", "{:.2f}".format(raw["any_service"]))
    add("Table I, raw identifiers", "the same, same service", "0.45", "{:.2f}".format(raw["same_service"]))
    add("Table I, target kinds", "incidents with a change call at most 1 h before, any service", "0.91", "{:.2f}".format(sum(1 for i in kinds if i[3] is not None and i[3] <= 3600) / len(kinds)))
    same = sum(1 for i in kinds if i[4] is not None and i[4] <= 3600) / len(kinds)
    add("Table I, target kinds", "the same, same service", "0.65", "{:.2f}".format(same))
    ex = load("change/exposure_exact.json")
    add("Table I", "active hours with a change call at most 1 h before, any service", "0.098", "{:.3f}".format(ex["any_service"]))
    add("Table I", "the same, same service", "0.011", "{:.3f}".format(ex["same_service"]))
    add("Sec. IV, Finding 6", "incidents on target kinds over the trace", "118", len(kinds))
    add("Sec. IV, Finding 6", "identities that produce none", "9", sum(1 for s in ids if not inc[s]["inc"]))
    add("Sec. IV, Finding 6", "share that starts at most an hour after a change call on one of its services", "65%", "{:.0f}%".format(100 * same))
    add("Sec. IV, Finding 6", "active hours preceded by such a call", "1.1%", "{:.1f}%".format(100 * ex["same_service"]))
    hours = [h for s in ids for h in (inc[s]["hours"] or [])]                  # first and last active hour of each identity
    span_days = (max(hours) - min(hours) + 1) / 24.0                            # length of the trace
    add("Sec. IV, Finding 6", "length of the trace in months of 30.44 days", "14", "{:.0f}".format(span_days / 30.44))
    add("Sec. IV, Finding 6", "days per incident for the whole account", "three and a half", "{:.1f}".format(span_days / len(kinds)), ok=abs(span_days / len(kinds) - 3.5) < 0.25)
    sweep = load("change/exposure_sweep.json")
    add("Sec. IV, Finding 6", "lags at which the chance rate was measured, shortest and longest", "ten minutes to a day",
        "{:g} minutes to {:g} hours".format(min(int(k) for k in sweep["same"]) / 60, max(int(k) for k in sweep["same"]) / 3600),
        ok=min(int(k) for k in sweep["same"]) == 600 and max(int(k) for k in sweep["same"]) == 86400)

    # ---- Sec. VII: volume floor
    floor = load("floor/floor.json")
    have = {}
    for s, r in floor.items():
        a = r.get("actions", {}).get(r.get("freq"), {}).get("1h")
        if a is not None:
            have[s] = a                                                        # level: normal hourly volume, k_30d: smallest excess that benign traffic reaches at most once in 30 days
    add("Sec. VII, An adversary inside the boundary", "identities for which the floor can be computed", "ten", {10: "ten"}.get(len(have), len(have)))
    add("Sec. VII, An adversary inside the boundary", "of these, floor of at most 50 calls an hour", "six", {6: "six"}.get(sum(1 for a in have.values() if a["k_30d"] <= 50), sum(1 for a in have.values() if a["k_30d"] <= 50)))
    add("Sec. VII, An adversary inside the boundary", "of these, floor above the normal hourly volume of that action", "seven", {7: "seven"}.get(sum(1 for a in have.values() if a["k_30d"] > a["level"]), sum(1 for a in have.values() if a["k_30d"] > a["level"])))
    add("Sec. VII, An adversary inside the boundary", "identities active on fewer than 30 days, without a baseline", "Ten", {10: "Ten"}.get(sum(1 for r in floor.values() if r["active_days"] < 30), sum(1 for r in floor.values() if r["active_days"] < 30)))

    # ---- Finding 2 (targets) and Sec. VII: what is new to an identity is rarely in another identity's history
    rp = RES / "cohort_explore" / "report.json"
    if rp.exists():
        rep = json.loads(rp.read_text())
        ben = rep["B1_benign"]["K0"]              # per identity and kind: test events new to the identity, P or O = another identity had it before, N = nobody
        big = rep["big"]                           # the identities with at least 2,000 test events
        none = sum(1 for s in big if sum(ben[s]["ar"][q] for q in "PON") == 0)
        add("Sec. IV, Finding 2", "identities with at least 2,000 test events", "ten", {10: "ten"}.get(len(big), len(big)))
        add("Sec. IV, Finding 2", "of these, identities that touch no new (action, target) pair in the test part", "seven", {7: "seven"}.get(none, none))
        tot = sum(ben[s]["r"][q] for s in ben for q in "PON")
        other = sum(ben[s]["r"][q] for s in ben for q in "PO")
        add("Sec. VII, One account", "targets an identity first touches in its test part", "156", tot)
        add("Sec. VII, One account", "of these, touched before by another identity", "8", other)
    else:
        UNAVAILABLE.append(("Sec. IV, Finding 2 and Sec. VII, One account", "identities without a new (action, target) pair; targets first touched in the test part and those another identity had touched", "seven; 156; 8", "needs results/cohort_explore/report.json (cohort_explore.py report)"))
    return out


def main():
    rs = rows()
    w = [max(len(r[i]) for r in rs) for i in range(4)]
    for r in rs:
        print("  ".join(r[i].ljust(w[i]) for i in range(4)) + "  " + ("ok" if r[4] else "DIFFERS"))
    bad = sum(1 for r in rs if not r[4])
    print("\n{} rows, {} ok, {} not ok".format(len(rs), len(rs) - bad, bad))
    if UNAVAILABLE:
        print("\nNot recomputable from the files in results/:")
        for where, what, paper, reason in UNAVAILABLE:
            print("  {}: {} (paper: {}). Reason: {}".format(where, what, paper, reason))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
