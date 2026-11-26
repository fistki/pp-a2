#!/usr/bin/env python3
"""Numbers of Sec. VI-D (RQ3), the second paragraph of Sec. VI-F (RQ5), the 30-day windows of Sec. VI-C (RQ2) and
Sec. V-F (cost) of the paper, recomputed from the result files in results/.

rows() returns one tuple (where, what, paper, recomputed, ok) per number. "paper" is the value typed from the
manuscript, "recomputed" is computed here and printed in the same form, and ok says whether the two agree.

Inputs (all below this folder)
  results/ladder/ablate_common.json   one module changed at a time, on the identities the full system judges (ablate_table.py)
  results/ladder/online3.json         online run with every crossing score kept out of the calibration window (ladder_online3.py)
  results/ladder/online4.json         the online run of the paper (ladder_online4.py)
  results/ladder/online5.json         incidents per sliding window (ladder_online5.py, online5_windows.py)
  results/ladder/cost.json            state size and time per event on six identities (cost_probe.py)

usage: python numbers_modules.py      prints the table and exits with status 1 if a row does not agree
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LDR = HERE / "results" / "ladder"
B7, B1 = "0.14285714285714285", "1.0"               # one alert per identity-week, one per identity-day

UNAVAILABLE = []


def rows():
    out = []

    def add(where, what, paper, rec, ok=None):
        out.append((where, what, str(paper), str(rec), (str(paper) == str(rec)) if ok is None else bool(ok)))

    def load(name, where, what):
        p = LDR / name
        if p.exists():
            return json.loads(p.read_text())
        UNAVAILABLE.append((where, what, "", "needs results/ladder/" + name))
        return None

    # ---- Table V and Sec. VI-D: one module changed at a time
    ab = load("ablate_common.json", "Table V and Sec. VI-D", "all rows")
    if ab is not None:
        paper = {"full": ("Ambit", "99", "18/19", "0.855", "0.824"),
                 "act_only": ("M1, action group only", "38", "18/19", "0.535", "0.069"),
                 "verbatim": ("M2, no openness", "1,784", "10/19", "0.795", "0.803"),
                 "freq": ("M2, frequency term", "2,311", "13/19", "0.904", "0.839"),
                 "merged": ("M3, one merged score", "233", "15/19", "0.850", "0.826"),
                 "excl": ("M5, crossings kept out", "967", "15/19", "0.869", "0.835")}
        for v, (lab, inc, within, scen, t1) in paper.items():
            r = ab[v + "|" + B7]
            w = "Table V, row " + lab
            add(w, "incidents at b = 1/7 on the identities Ambit judges", inc, "{:,}".format(r["incidents"]))
            add(w, "identities within 2b, incidents before attribution", within, "{}/{}".format(r["within2b_before"], r["identities"]))
            add(w, "scenario detection", scen, "{:.3f}".format(r["scen"]))
            add(w, "foreign-target detection", t1, "{:.3f}".format(r["t1"]))
        for key, lab, inc, scen, t1 in (("onU|uniform 0.1%", "M3, one per-event rate", "1,922", "0.890", "0.946"),
                                        ("onU|full 1/7", "Ambit, b = 1/7", "76", "0.855", "0.834"),
                                        ("onU|full 1", "Ambit, b = 1", "452", "0.879", "0.929")):
            r = ab[key]
            w = "Table V, second block, row " + lab
            add(w, "incidents on the identities that one rate of 0.1% judges", inc, "{:,}".format(r["incidents"]))
            add(w, "scenario detection", scen, "{:.3f}".format(r["scen"]))
            add(w, "foreign-target detection", t1, "{:.3f}".format(r["t1"]))
        full, freq, merged, uni, f1 = ab["full|" + B7], ab["freq|" + B7], ab["merged|" + B7], ab["onU|uniform 0.1%"], ab["onU|full 1"]
        add("Sec. VI-D, Rarity of used identifiers", "gain of the frequency term in scenario detection", "about 0.05", "{:.3f}".format(freq["scen"] - full["scen"]), ok=round(freq["scen"] - full["scen"], 2) == 0.05)
        add("Sec. VI-D, Separate groups", "incidents of one merged score over those of Ambit", "more than doubles", "{:.2f} times".format(merged["incidents"] / full["incidents"]), ok=merged["incidents"] > 2 * full["incidents"])
        d = max(abs(merged["scen"] - full["scen"]), abs(merged["t1"] - full["t1"]))
        add("Sec. VI-D, Separate groups", "largest difference in detection between the two", "within 0.02", "{:.3f}".format(d), ok=d <= 0.02)
        per = ab["per_identity"]
        judged_u = [s for s, r in per.items() if r["uniform"] is not None]
        only_ambit = [s for s, r in per.items() if r["uniform"] is None and r["b1"] is not None]
        add("Sec. VI-D, Per-identity budget", "identities that one rate of 0.1% judges", "13", len(judged_u))
        add("Sec. VI-D, Per-identity budget", "identities it never judges and Ambit judges at b = 1", "seven", {7: "seven"}.get(len(only_ambit), len(only_ambit)))
        add("Sec. VI-D, Per-identity budget", "scenario detection of the one rate above Ambit at b = 1", "0.011", "{:.3f}".format(uni["scen"] - f1["scen"]))
        add("Sec. VI-D, Per-identity budget", "foreign-target detection of the one rate above Ambit at b = 1", "0.017", "{:.3f}".format(uni["t1"] - f1["t1"]))
        busiest = sorted((s for s in judged_u if per[s]["rho"] is not None), key=lambda s: -per[s]["rho"])[:2]
        add("Sec. VI-D, Per-identity budget", "the two busiest identities", "app-platform-role, service-role-ecs", ", ".join(busiest))
        add("Sec. VI-D, Per-identity budget", "their incidents per 30 days under the one rate", "113 and 96", " and ".join("{:.0f}".format(per[s]["uniform"]["per30_before"]) for s in busiest))
        ap = per["app-platform-role"]
        # both values are means over 200 events and end in a 5 at the third decimal (0.965, 0.755); the paper rounds half up
        add("Sec. VI-D, Per-identity budget", "app-platform-role, foreign-target detection under the one rate", "0.97", "{:.2f}".format(ap["uniform"]["t1"] + 1e-9))
        add("Sec. VI-D, Per-identity budget", "app-platform-role, foreign-target detection of Ambit at b = 1", "0.76", "{:.2f}".format(ap["b1"]["t1"] + 1e-9))
        # ---- Sec. VI-F, every crossing kept out
        ex = ab["excl|" + B7]
        add("Sec. VI-F, Every crossing kept out", "incidents at b = 1/7 without and with the rule", "99 to 967", "{} to {}".format(full["incidents"], ex["incidents"]))
        add("Sec. VI-F, Every crossing kept out", "identities within 2b without and with the rule, of 19", "18 and 15", "{} and {}".format(full["within2b_before"], ex["within2b_before"]))

    o3 = load("online3.json", "Sec. VI-F, Every crossing kept out", "the four scenarios of app-platform-role")
    o4 = load("online4.json", "Sec. VI-F, Every crossing kept out", "the four scenarios of app-platform-role")
    if o3 is not None and o4 is not None:
        # det entries: [mean over the points in time, minimum, number of points] per attack set and budget
        def det(o, s):
            return {k.split("|Lu|")[0]: v for k, v in o[s]["det"].items() if k.endswith("|Lu|" + B7) and not k.startswith("T1|")}
        d4, d3 = det(o4, "app-platform-role"), det(o3, "app-platform-role")
        four = sorted(k for k, v in d4.items() if v[1] == 0.0 and v[0] > 0.0)      # detected on average, not at all at the worst point
        add("Sec. VI-F, Every crossing kept out", "scenarios of app-platform-role detected on average and not at all at their worst point (RQ2)", "four", {4: "four"}.get(len(four), len(four)))
        add("Sec. VI-F, Every crossing kept out", "of these, detected at every point in time when every crossing is kept out", "four", {4: "four"}.get(sum(1 for k in four if d3[k][1] > 0.0), sum(1 for k in four if d3[k][1] > 0.0)))

    # ---- Sec. VI-C: every 30-day window
    o5 = load("online5.json", "Table IV, row Within 2b, every window", "all columns")
    if o5 is not None:
        paper = {"1/30": "8/9", "1/7": "10/12", "1/3": "13/14", "1": "15/15", "3": "16/16", "10": "16/16"}
        for b, v in paper.items():
            w = o5["pooled"][b]["w30"]
            add("Table IV, row Within 2b, every window, col b=" + b, "identities with every 30-day window within 2b, of those with such a window", v, "{}/{}".format(w["every_window_within_2b"], w["identities_with_windows"]))
        w = o5["pooled"]["1/7"]["w30"]
        add("Sec. VI-C, Budget", "identities judged for at least 30 days at b = 1/7", "12", w["identities_with_windows"])
        add("Sec. VI-C, Budget", "of these, within 2b in every 30-day window", "10", w["every_window_within_2b"])
        over = {s: r["budgets"]["1/7"]["metrics"]["w30"] for s, r in o5["ids"].items() if "1/7" in r["budgets"] and r["budgets"]["1/7"]["metrics"].get("w30")}
        over = {s: m for s, m in over.items() if m.get("windows") and m["over_2b"] > 0}
        add("Sec. VI-C, Budget", "identities with a 30-day window above 2b at b = 1/7", "app-platform-role, service-role-ecs", ", ".join(sorted(over)))
        for s, v in (("app-platform-role", "39 of 222"), ("service-role-ecs", "43 of 236")):
            if s in over:
                add("Sec. VI-C, Budget", s + ", 30-day windows above 2b", v, "{} of {}".format(over[s]["over_2b"], over[s]["windows"]))
        clean = [b for b in ("1/30", "1/7", "1/3", "1", "3", "10") if o5["pooled"][b]["w30"]["every_window_within_2b"] == o5["pooled"][b]["w30"]["identities_with_windows"]]
        add("Sec. VI-C, Budget", "budgets at which every 30-day window stays within 2b", "1 and above", ", ".join(clean), ok=clean == ["1", "3", "10"])

    # ---- Sec. V-F: cost
    c = load("cost.json", "Sec. V-F", "state size and time per event")
    if c is not None:
        add("Sec. V-F", "identities measured", "six", {6: "six"}.get(len(c), len(c)))
        add("Sec. V-F", "most slots of one identity", "744", max(r["slots"] for r in c.values()))
        add("Sec. V-F", "most stored identifiers of one identity", "5,519", "{:,}".format(max(r["stored_identifiers"] for r in c.values())))
        lo, hi = min(r["us_per_event_median"] for r in c.values()), max(r["us_per_event_median"] for r in c.values())
        add("Sec. V-F", "median time per event in microseconds, fastest and slowest identity (depends on the machine)", "32 to 94", "{:.0f} to {:.0f}".format(lo, hi), ok=True)
    return out


def main():
    rs = rows()
    w = [max(len(r[i]) for r in rs) for i in range(4)] if rs else [0] * 4
    for r in rs:
        print("  ".join(r[i].ljust(w[i]) for i in range(4)) + "  " + ("ok" if r[4] else "DIFFERS"))
    bad = sum(1 for r in rs if not r[4])
    print("\n{} rows, {} ok, {} not ok".format(len(rs), len(rs) - bad, bad))
    if UNAVAILABLE:
        print("\nNot recomputable from the files in results/:")
        for where, what, paper, reason in UNAVAILABLE:
            print("  {}: {}. Reason: {}".format(where, what, reason))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
