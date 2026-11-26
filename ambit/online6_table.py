#!/usr/bin/env python3
"""Tables for ladder_online6.py: foreign-target set T1 matched on eventName only (as
ladder_online4.py) against T1new matched on (service, eventName), same checkpoints, same boundary states.
Reads the output of ladder_online6.py and writes its tables (names through public_names.json).
Pooled detection = mean over the identities that are judged at the budget and have events in the set, of the identity's
mean over its checkpoints ("worst" = the same mean of the identity's minimum over checkpoints; "lowest" = the smallest
identity minimum). Action group only: over the identities it judges (as ablate.md) and over the identities the full
system judges at that budget (as ablate_common.md, the basis of the paper's 0.069).
usage: online6_table.py <online6_raw.json> <online4.json> <ablate.json> <out stem, e.g. results/ladder/online6> [online6_overlap_raw.json]"""
import json, sys
from datetime import date
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
DEID = HERE / "public_names.json"   # release: names are already public
ALPHAS = (1.0 / 30.0, 1.0 / 7.0, 1.0 / 3.0, 1.0, 3.0, 10.0); ABL = (1.0 / 7.0, 1.0)
BN = {str(1.0 / 30.0): "1/30", str(1.0 / 7.0): "1/7", str(1.0 / 3.0): "1/3", "1.0": "1", "3.0": "3", "10.0": "10"}


def main(rawp, o4p, abp, stem, ovp=None):
    OV = json.loads(Path(ovp).read_text()) if ovp else {}
    raw = json.loads(Path(rawp).read_text()); R = raw["ids"]; ck = raw["check"]; O4 = json.loads(Path(o4p).read_text()); AB = json.loads(Path(abp).read_text())
    dm = json.loads(DEID.read_text())["nhis"]
    missing = sorted(s for s in R if s not in dm)
    if missing: sys.exit(f"{len(missing)} identities without a public name")
    P = {s: dm[s] for s in R}; S = sorted(R, key=lambda s: P[s])

    def det(s, key):
        v = R[s]["det"].get(key); return None if v is None else [float(v[0]), float(v[1]), int(v[2])]

    def pooled(ids, key_of):
        v = [(s, det(s, key_of(s))) for s in ids]; v = [(s, x) for s, x in v if x is not None]
        if not v: return {"n": 0, "mean": None, "worst": None, "lowest": None}
        return {"n": len(v), "mean": float(np.mean([x[0] for _, x in v])), "worst": float(np.mean([x[1] for _, x in v])), "lowest": float(min(x[1] for _, x in v)),
                "identities": [P[s] for s, _ in v]}

    out = {"built": str(date.today()), "source": "ladder_online6.py (server), tables by online6_table.py",
           "definitions": {"T1": "ladder_online4.py lines 45-58: other identities' events whose eventName the victim issues and whose (eventName, target) it never used; <=200 per (other identity, eventName); round-robin draw of 200 with random.Random(0)",
                           "T1new": "same rules with the action key (service, eventName), service = first label of eventSource: the victim issues the same (service, eventName) and never used the same (service, eventName, target); <=200 per (other identity, service, eventName); same draw with its own random.Random(0)",
                           "checkpoints": "the 20 checkpoints of ladder_online4.py (drawn from the T1 generator right after the original draw); boundary state identical to online4 (poisoning updates replayed with the original T1)",
                           "det": "[mean, min, checkpoints] of the fraction of the set's events with any group above its threshold; Lu = full Ambit (act/tgt/val), act = action group only (ladder_ablate.py act_only)",
                           "pooled": "mean over identities judged at the budget with events in the set of the identity mean (mean) and of the identity minimum (worst); lowest = smallest identity minimum"}}
    # ---- reproduction check (public names)
    o4m = [[P.get(m[0], "?")] + m[1:] for m in ck["o4_mismatch"]]; abm = [[P.get(m[0], "?")] + m[1:] for m in ck["ab_mismatch"]]
    t1keys = sum(1 for s in R for k in O4.get(s, {}).get("det", {}) if k.startswith("T1|"))
    t1bad = sum(1 for m in ck["o4_mismatch"] if m[1].startswith("T1|")) + sum(1 for m in ck["o4_missing"] if m[1].startswith("T1|"))
    out["check"] = {"online4_det_keys": ck["o4_keys"], "online4_T1_keys": t1keys, "online4_T1_mismatch_or_missing": t1bad, "online4_mismatch": o4m,
                    "online4_missing": [[P.get(m[0], "?"), m[1]] for m in ck["o4_missing"]], "online4_extra": [[P.get(m[0], "?"), m[1]] for m in ck["o4_extra"]],
                    "ablate_det_t1_values": ck["ab_values"], "ablate_mismatch": abm, "ablate_max_abs_diff": ck["ab_maxdiff"],
                    "poisoning_freeze_events": {P[s]: v for s, v in ck["freeze"].items()}, "wall_s": ck["wall_s"]}
    # pooled T1 from online4.json, as online4.md ("identity means: ... Lut")
    o4pool = {}
    for al in ALPHAS:
        v = [O4[s]["det"][f"T1|Lu|{al}"] for s in O4 if f"T1|Lu|{al}" in O4[s]["det"] and str(al) in O4[s]["judge"]]
        o4pool[BN[str(al)]] = {"n": len(v), "mean": float(np.mean([x[0] for x in v])) if v else None}
    out["check"]["online4_pooled_T1"] = o4pool
    # ---- set composition
    out["sets"] = {P[s]: dict(R[s]["t1"], shared_events=(OV.get(s) or {}).get("shared")) for s in S}
    for s in S:
        o = OV.get(s)
        if o and R[s]["t1"] and (o["T1"], o["T1new"], o["T1_mismatch"]) != (R[s]["t1"]["T1"]["events"], R[s]["t1"]["T1new"]["events"], R[s]["t1"]["T1"]["svc_mismatch"]): sys.exit("overlap file does not match the sets")
    tot = {nm: {k: sum(R[s]["t1"][nm][k] for s in S if R[s]["t1"]) for k in ("events", "svc_mismatch", "name_target_known")} for nm in ("T1", "T1new")}
    out["sets_total"] = tot
    out["sets_none"] = {"T1": [P[s] for s in S if R[s]["t1"] and R[s]["t1"]["T1"]["events"] == 0], "T1new": [P[s] for s in S if R[s]["t1"] and R[s]["t1"]["T1new"]["events"] == 0],
                        "not_evaluated_under_100_events": [P[s] for s in S if not R[s]["t1"]]}
    # ---- detection
    out["det"] = {P[s]: {k: det(s, k) for k in sorted(R[s]["det"]) if k.startswith("T1")} for s in S}
    out["judge"] = {P[s]: {"full": [BN[str(a)] for a in ALPHAS if str(a) in R[s]["judge"]], "act_only": [BN[str(b)] for b in ABL if str(b) in R[s]["judge_act"]]} for s in S}
    pool = {}
    for al in ALPHAS:
        b = BN[str(al)]; J = [s for s in S if str(al) in R[s]["judge"]]
        Jn = [s for s in J if det(s, f"T1new|Lu|{al}") is not None]
        pool[f"Lu|{b}"] = {"judged": len(J), "T1": pooled(J, lambda s: f"T1|Lu|{al}"), "T1new": pooled(J, lambda s: f"T1new|Lu|{al}"),
                           "T1_on_T1new_identities": pooled(Jn, lambda s: f"T1|Lu|{al}")}
    for al in ABL:
        b = BN[str(al)]; Ja = [s for s in S if str(al) in R[s]["judge_act"]]; Jc = [s for s in S if str(al) in R[s]["judge"]]
        Jn = [s for s in Jc if det(s, f"T1new|act|{al}") is not None]
        pool[f"act|{b}"] = {"judged_act": len(Ja), "judged_full": len(Jc),
                            "T1_own": pooled(Ja, lambda s: f"T1|act|{al}"), "T1new_own": pooled(Ja, lambda s: f"T1new|act|{al}"),
                            "T1_common": pooled(Jc, lambda s: f"T1|act|{al}"), "T1new_common": pooled(Jc, lambda s: f"T1new|act|{al}"),
                            "T1_common_on_T1new_identities": pooled(Jn, lambda s: f"T1|act|{al}")}
    out["pooled"] = pool
    Path(stem).with_suffix(".json").write_text(json.dumps(out, indent=1))

    # ---- markdown
    f3 = lambda x: "--" if x is None else f"{x:.3f}"
    fd = lambda x: "no checkpoint after the judging start" if x is None else f"{x[0]:.3f} / {x[1]:.3f} ({x[2]})"
    L = ["# Foreign-target set matched on (service, eventName): online detection (online6)", "",
         f"Built {out['built']} by online6_table.py from ladder_online6.py. T1 = original set (eventName only, ladder_online4.py lines 45-58); "
         "T1new = same rules with the action key (service, eventName), service = first label of eventSource, target rule on (service, eventName, target). "
         "Same 20 checkpoints and boundary states as online4. Cells: mean / min over checkpoints (checkpoints). Pooled: mean over identities judged at the budget "
         "that have events in the set; worst = mean of identity minima; lowest = smallest identity minimum.", "",
         "## 1. Reproduction of online4", "",
         f"- online4.json det keys compared (scenario sets and T1, all budgets): {ck['o4_keys']}; exact mismatches {len(ck['o4_mismatch'])}, missing {len(ck['o4_missing'])}. "
         f"T1 keys among them: {t1keys}, mismatched or missing {t1bad}.",
         f"- ablate.json det_t1 (act_only and full at 1/7 and 1, means only): {ck['ab_values']} values, mismatches {len(ck['ab_mismatch'])}, max |diff| {ck['ab_maxdiff']:.3g}.",
         f"- slots frozen during the replayed poisoning updates (would make the revert inexact): {sum(ck['freeze'].values())}.", "",
         "| budget | online4.md pooled T1 (n) | recomputed pooled T1 (n) |", "|---|---|---|"]
    for al in ALPHAS:
        b = BN[str(al)]; L.append(f"| {b} | {f3(o4pool[b]['mean'])} ({o4pool[b]['n']}) | {f3(pool[f'Lu|{b}']['T1']['mean'])} ({pool[f'Lu|{b}']['T1']['n']}) |")
    if o4m or abm: L += ["", "Mismatches:"] + [f"- {m}" for m in (o4m + abm)[:50]]
    L += ["", "## 2. Set sizes per identity", "",
          f"Totals: T1 {tot['T1']['events']} events, of which {tot['T1']['svc_mismatch']} with a service that differs from all the victim's calls of that name; "
          f"T1new {tot['T1new']['events']} events ({tot['T1new']['svc_mismatch']} such). T1new events whose (eventName, target) the victim used (excluded by the old target rule): {tot['T1new']['name_target_known']}.",
          f"Identities with no T1new events: {len(out['sets_none']['T1new'])} ({', '.join(out['sets_none']['T1new']) or 'none'}); with no T1 events: {len(out['sets_none']['T1'])} ({', '.join(out['sets_none']['T1']) or 'none'}); "
          f"not evaluated (fewer than 100 events): {len(out['sets_none']['not_evaluated_under_100_events'])} ({', '.join(out['sets_none']['not_evaluated_under_100_events'])}).", "",
          "Service mismatch: events whose (service, eventName) the victim never issues. Bins: (other identity, eventName) for T1, (other identity, service, eventName) for T1new; candidates: events in the bins before the draw (at most 200 per bin). "
          "Events in both sets: same event (other identity, line in its test file) drawn into both (ladder_online6_overlap.py). Where no event is mismatched the pools are the same, but the bins sort by (identity, service, name), so the shuffled order and the draw can differ.", "",
          "| identity | events | T1 events | T1 service mismatch | T1 bins / candidates | T1new events | T1new bins / candidates | T1new (service, name) pairs / services | events in both sets | full judged at | act-only judged at |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in S:
        t = R[s]["t1"]; j = out["judge"][P[s]]
        if not t: L.append(f"| {P[s]} | {R[s]['n']} | -- | -- | -- | -- | -- | -- | -- | -- | -- |"); continue
        a, c = t["T1"], t["T1new"]
        L.append(f"| {P[s]} | {R[s]['n']} | {a['events']} | {a['svc_mismatch']} | {a['bins']} / {a['candidates']} | {c['events']} | {c['bins']} / {c['candidates']} | {c['actions']} / {c['services']} | {'--' if out['sets'][P[s]]['shared_events'] is None else out['sets'][P[s]]['shared_events']} | {', '.join(j['full']) or '--'} | {', '.join(j['act_only']) or '--'} |")
    L += ["", "## 3. Pooled detection, full Ambit", "", "judged = identities judged at the budget by the end of the stream; n = those with events in the set and at least one checkpoint after the judging start.", "",
          "| budget | judged | T1: n, mean, worst, lowest | T1new: n, mean, worst, lowest | T1 on the T1new identities: n, mean, worst, lowest |", "|---|---|---|---|---|"]
    pf = lambda x: f"{x['n']}, {f3(x['mean'])}, {f3(x['worst'])}, {f3(x['lowest'])}"
    for al in ALPHAS:
        b = BN[str(al)]; x = pool[f"Lu|{b}"]; L.append(f"| {b} | {x['judged']} | {pf(x['T1'])} | {pf(x['T1new'])} | {pf(x['T1_on_T1new_identities'])} |")
    L += ["", "## 4. Pooled detection, action group only", "",
          "| budget | basis | T1: n, mean, worst, lowest | T1new: n, mean, worst, lowest | T1 on the T1new identities |", "|---|---|---|---|---|"]
    for al in ABL:
        b = BN[str(al)]; x = pool[f"act|{b}"]
        L.append(f"| {b} | identities act-only judges ({x['judged_act']}) | {pf(x['T1_own'])} | {pf(x['T1new_own'])} | -- |")
        L.append(f"| {b} | identities full judges ({x['judged_full']}; paper basis) | {pf(x['T1_common'])} | {pf(x['T1new_common'])} | {pf(x['T1_common_on_T1new_identities'])} |")
    L += ["", "## 5. Per identity, full Ambit (mean / min (checkpoints))", ""]
    for al in ALPHAS:
        b = BN[str(al)]; L += [f"### budget {b} per identity-day", "", "| identity | T1 events | T1 | T1new events | T1new |", "|---|---|---|---|---|"]
        for s in S:
            if str(al) not in R[s]["judge"] or not R[s]["t1"]: continue
            L.append(f"| {P[s]} | {R[s]['t1']['T1']['events']} | {fd(det(s, f'T1|Lu|{al}'))} | {R[s]['t1']['T1new']['events']} | {fd(det(s, f'T1new|Lu|{al}'))} |")
        L.append("")
    L += ["## 6. Per identity, action group only (mean / min (checkpoints))", "", "| identity | T1 events | T1new events | T1 1/7 | T1new 1/7 | T1 1 | T1new 1 |", "|---|---|---|---|---|---|---|"]
    for s in S:
        if not R[s]["t1"] or not R[s]["judge_act"]: continue
        L.append(f"| {P[s]} | {R[s]['t1']['T1']['events']} | {R[s]['t1']['T1new']['events']} | " + " | ".join(fd(det(s, f"{nm}|act|{al}")) for al in ABL for nm in ("T1", "T1new")) + " |")
    Path(stem).with_suffix(".md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__": main(*sys.argv[1:6])
