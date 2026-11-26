#!/usr/bin/env python3
"""X7 aggregation on a common basis.

ablate.md averages each variant over the identities that variant judges, and counts 'within 2x budget' after
attribution. Table online (online4.md) counts it before attribution. This script reports every variant
  - over the identities that the full system judges at the same budget (common set),
  - with incidents before attribution, the explained share (same service, 1 h), and identities within 2x the budget
    counted both before and after attribution,
  - detection: mean over identities of the mean over 20 checkpoints (scenarios averaged per identity, as ablate.json).
The uniform rate has no budget. It is reported over the identities it judges, next to the full system at 1/7 and 1 on
the same identities, and with alerts per 30 days per identity against events per day (span from online4.json).
usage: ablate_table.py results/ladder/ablate.json results/ladder/online4.json results/ladder/ablate_common"""
import json, sys
from pathlib import Path
import numpy as np

A = json.loads(Path(sys.argv[1]).read_text()); O = json.loads(Path(sys.argv[2]).read_text()); out = Path(sys.argv[3])
B7 = "0.14285714285714285"; B1 = "1.0"; BUD = {B7: 1.0 / 7.0, B1: 1.0}
VARS = ("full", "act_only", "verbatim", "freq", "merged", "excl")


def res(s, v, b):
    return A[s]["res"].get(f"{v}|{b}")


def agg(ids, v, b, bud):
    inc = ex = 0; ok_b = ok_a = 0; ds = []; dt = []
    for s in ids:
        x = res(s, v, b)
        if x is None: continue
        inc += x["incidents"]; ex += x["explained"]
        if bud is not None:
            if x["incidents"] / x["days"] * 30.0 <= 60.0 * bud: ok_b += 1
            if (x["incidents"] - x["explained"]) / x["days"] * 30.0 <= 60.0 * bud: ok_a += 1
        if x["det_scen"] is not None: ds.append(x["det_scen"])
        if x["det_t1"] is not None: dt.append(x["det_t1"])
    return {"identities": len([s for s in ids if res(s, v, b) is not None]), "incidents": inc, "explained": ex,
            "explained_share": ex / inc if inc else None, "within2b_before": ok_b, "within2b_after": ok_a,
            "scen": float(np.mean(ds)) if ds else None, "scen_n": len(ds), "t1": float(np.mean(dt)) if dt else None, "t1_n": len(dt)}


J = {}; L = []
for b in (B7, B1):
    common = sorted(s for s in A if res(s, "full", b) is not None)
    L.append(f"## budget {BUD[b]:.3f}: common set = {len(common)} identities judged by full")
    L.append("| variant | own judged | incidents | expl. share | within 2b before / after | scen (n) | foreign (n) |")
    L.append("|---|---|---|---|---|---|---|")
    for v in VARS:
        own = sum(1 for s in A if res(s, v, b) is not None); r = agg(common, v, b, BUD[b]); r["own_judged"] = own; J[f"{v}|{b}"] = r
        es = "--" if r["explained_share"] is None else f"{r['explained_share']:.2f}"
        L.append(f"| {v} | {own} | {r['incidents']} | {es} | {r['within2b_before']}/{r['identities']} / {r['within2b_after']}/{r['identities']} | {r['scen']:.3f} ({r['scen_n']}) | {r['t1']:.3f} ({r['t1_n']}) |")
    L.append("")
U = sorted(s for s in A if res(s, "uniform", "None") is not None)
L.append(f"## uniform 0.1% per event: judged {len(U)} identities")
L.append("| system on the uniform set | incidents | expl. share | scen (n) | foreign (n) |"); L.append("|---|---|---|---|---|")
for name, v, b in (("uniform 0.1%", "uniform", "None"), ("full 1/7", "full", B7), ("full 1", "full", B1)):
    r = agg(U, v, b, None); J[f"onU|{name}"] = r
    es = "--" if r["explained_share"] is None else f"{r['explained_share']:.2f}"
    L.append(f"| {name} | {r['incidents']} | {es} | {r['scen']:.3f} ({r['scen_n']}) | {r['t1']:.3f} ({r['t1_n']}) |")
L.append("")
L.append("## per identity: events per day (n / span), alerts per 30 days after attribution, foreign-target detection")
L.append("| identity | events/day | uniform | full 1/7 | full 1 | foreign uniform / 1/7 / 1 |"); L.append("|---|---|---|---|---|---|")
per = {}
for s in sorted(A, key=lambda s: -A[s]["n"]):
    rho = O[s]["n"] / O[s]["span_days"] if s in O and O[s].get("span_days") else None; row = {"rho": rho}
    for name, v, b in (("uniform", "uniform", "None"), ("b1/7", "full", B7), ("b1", "full", B1)):
        x = res(s, v, b)
        row[name] = None if x is None else {"per30_after": (x["incidents"] - x["explained"]) / x["days"] * 30.0,
                                            "per30_before": x["incidents"] / x["days"] * 30.0, "days": x["days"], "t1": x["det_t1"]}
    per[s] = row
    f = lambda k: "--" if row[k] is None else f"{row[k]['per30_after']:.1f}"
    g = lambda k: "--" if row[k] is None or row[k]["t1"] is None else f"{row[k]['t1']:.2f}"
    L.append(f"| {s[:26]} | {'--' if rho is None else f'{rho:.1f}'} | {f('uniform')} | {f('b1/7')} | {f('b1')} | {g('uniform')} / {g('b1/7')} / {g('b1')} |")
J["per_identity"] = per
out.with_suffix(".json").write_text(json.dumps(J, indent=1)); out.with_suffix(".md").write_text("\n".join(L) + "\n"); print("\n".join(L))
