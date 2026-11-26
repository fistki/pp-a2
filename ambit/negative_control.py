#!/usr/bin/env python3
"""Negative control for the fair-injection procedure.
Reads the scores written by negative_control_server.py (benign events of each continuous-stream identity, in place and
pushed through the attack-injection path in several variants) and the stored Ambit scores of Table III
(results/ladder/dump_<role>.pkl), and reports how often the injected benign events alert.
Thresholds and detection exactly as aggregate_budget.py: per group, the floor(b/3 * calibration days)-th largest calibration
score (first half of the continuous stream); an event alerts when any group score exceeds its threshold. First-seen any-slot
rule as firstseen_rules.py: any group score > 0. Share per benign scenario = mean over trials of the share of its events that
alert; per identity = mean over its scenarios; pooled = mean over the ten identities.
Only public names are written; scenario ids that carry a victim name are shortened.
usage: python3 negative_control.py <scores.pkl> results/ladder results/negative_control"""
import collections, json, pickle, sys
from pathlib import Path
import numpy as np
SC = Path(sys.argv[1]); L = Path(sys.argv[2]); OUT = Path(sys.argv[3]); OUT.mkdir(parents=True, exist_ok=True)
G = ("act", "tgt", "val"); B = (1.0 / 7.0, 1.0, 10.0); BN = {B[0]: "1/7", B[1]: "1", B[2]: "10"}
VAR = ("inplace", "inj", "syn", "syn_step", "f_r", "f_e", "f_rp", "f_rpflat", "syn_flat")
VDESC = {"inplace": "same benign events where they sit in the stream (no injection)",
         "inj": "fair injector only (dump_fair_streams + reinject_trial): own action/rinstance/errorCode/payload, time re-stamped",
         "syn": "synthesizer instantiation of the mirrored scenario's family, then the fair injector",
         "syn_step": "attack_step instantiation for every scenario (rinstance from victim train pool, payload from fleet pool, errorCode/eventSource empty), then the injector",
         "f_r": "only rinstance resampled from the victim train pool (attack_step draw)", "f_e": "only errorCode cleared",
         "f_rp": "only payload replaced by the fleet payload-pool sample (raw, as attack_step)",
         "f_rpflat": "only payload replaced by the same pool sample flattened with the extractor's depth-1 rule",
         "syn_flat": "attack_step instantiation with the pool payload flattened (key format repaired, values still foreign)"}
deid = json.load(open(Path(__file__).resolve().parent / "public_names.json"))["nhis"]   # release: names are already public
res = pickle.loads(SC.read_bytes())
FRAG = ("A-COH-", "PAYS-")
sname = lambda tag, sid: f"{tag}:" + (next((f[:-1] for f in FRAG if sid.startswith(f)), sid))


def thr(cal, k):
    v = np.sort(cal)[::-1]; return v[k] if k < len(v) else -np.inf


def hits(x, th):  # x (m, 3) group scores; th dict or None (first-seen rule)
    return (x > 0).any(1) if th is None else np.stack([x[:, j] > th[g] for j, g in enumerate(G)], 1).any(1)


def grp(x, th):
    return np.stack([x[:, j] > (0 if th is None else th[g]) for j, g in enumerate(G)], 1)


TH = {}; per = {}; checks = {}
for s in sorted(res):
    r = res[s]; d = pickle.loads((L / f"dump_{s}.pkl").read_bytes()); tt = d["tt"]; n = len(tt); h = n // 2
    assert r["n"] == n and r["half"] == h
    cd = max((tt[h - 1] - tt[0]) / 86400.0, 1e-9); TH[s] = {b: {g: thr(d["sc"][g][:h], int(np.floor(b / 3.0 * cd))) for g in G} for b in B}
    TH[s][None] = None
    checks[deid[s]] = {"max_abs_diff_inplace_vs_dump": r["maxdiff_inplace"], "max_abs_diff_attack_vs_dump": r["maxdiff_atk"],
                       "benign_events_scored_per_variant": r["events"], "rinstance_default_draws": r["r_default"],
                       "pay_struct_events": r["ps_events"], "pay_struct_no_own_pair_fallback": r["ps_fallback"],
                       "max_abs_diff_injector_only_vs_inplace": float(max(np.max(np.abs(t["inj"][0] - t["inplace"][0])) for lst in r["trials"].values() for t in lst))}
keyB = lambda b: "firstseen" if b is None else BN[b]
OPS = list(B) + [None]
# ---- shares per identity / pooled
out = {"per_identity": {}, "pooled_mean_over_identities": {}, "event_pooled": {}}
ev_tot = collections.Counter(); ev_hit = collections.Counter()
for s in sorted(res, key=lambda x: deid[x]):
    r = res[s]; nm = deid[s]; row = {"scenarios": [], "alert_share": {v: {} for v in VAR}}
    for (tag, sid), lst in sorted(r["trials"].items()):
        row["scenarios"].append({"scenario": sname(tag, sid), "family": lst[0]["family"], "length": len(lst[0]["actions"]),
                                 "alert_share": {v: {keyB(b): float(np.mean([hits(t[v][0], TH[s][b]).mean() for t in lst])) for b in OPS} for v in VAR}})
        for v in VAR:
            for b in OPS:
                for t in lst: ev_tot[(v, b)] += len(t[v][0]); ev_hit[(v, b)] += int(hits(t[v][0], TH[s][b]).sum())
    for v in VAR:
        for b in OPS: row["alert_share"][v][keyB(b)] = float(np.mean([x["alert_share"][v][keyB(b)] for x in row["scenarios"]]))
    row["n_benign_scenarios"] = len(row["scenarios"]); row["n_trials_each"] = len(next(iter(r["trials"].values())))
    row["thresholds"] = {BN[b]: {g: float(TH[s][b][g]) for g in G} for b in B}
    out["per_identity"][nm] = row
for v in VAR:
    out["pooled_mean_over_identities"][v] = {keyB(b): float(np.mean([out["per_identity"][nm]["alert_share"][v][keyB(b)] for nm in out["per_identity"]])) for b in OPS}
    out["event_pooled"][v] = {keyB(b): ev_hit[(v, b)] / ev_tot[(v, b)] for b in OPS}
# ---- slot groups of alerting events (pooled over identities, event counts)
sg = {}
for v in ("inplace", "inj", "syn", "syn_step", "syn_flat"):
    sg[v] = {}
    for b in OPS:
        pat = collections.Counter(); fires = collections.Counter(); stat = collections.Counter(); na = 0; per_id = {}
        for s in sorted(res):
            ni = 0; nv = 0
            for lst in res[s]["trials"].values():
                for t in lst:
                    x, st = t[v]; F = grp(x, TH[s][b]); al = F.any(1)
                    for i in np.flatnonzero(al):
                        na += 1; ni += 1; pat["+".join(g for j, g in enumerate(G) if F[i, j])] += 1
                        for j, g in enumerate(G):
                            if F[i, j]: fires[g] += 1; stat[f"{g}:{st[i][j][0]}:{st[i][j][1]}"] += 1
                        nv += int(F[i, 2])
            per_id[deid[s]] = {"alerting_events": ni, "share_with_val_group_firing": (nv / ni) if ni else None}
        sg[v][keyB(b)] = {"alerting_events": na, "pattern_counts": dict(pat.most_common()),
                          "group_fires_share": {g: (fires[g] / na if na else None) for g in G},
                          "firing_slot_kind_status_counts": dict(stat.most_common()), "per_identity": per_id}
out["slot_groups"] = sg
# ---- real Table III attack events: original vs pool payloads flattened vs payload group ignored
cf = {"per_scenario": {}, "mean": {}}; npool = nchg = nall = 0
for s in sorted(res):
    for (tag, sid), lst in sorted(res[s]["atk_cf"].items()):
        lst = [t for t in lst if len(t["orig"][0])]
        if not lst: continue
        row = {"victim": deid[s]}
        for b in OPS:
            th = TH[s][b]
            row[keyB(b)] = {"orig": float(np.mean([hits(t["orig"][0], th).mean() for t in lst])),
                            "pool_payload_flattened": float(np.mean([hits(t["flat"][0], th).mean() for t in lst])),
                            "val_group_ignored": float(np.mean([grp(t["orig"][0], th)[:, :2].any(1).mean() for t in lst]))}
        row["share_events_payload_is_pool_sample"] = float(np.mean([t["in_pool"].mean() for t in lst]))
        row["share_events_act_and_tgt_score_zero"] = float(np.mean([(t["orig"][0][:, :2] == 0).all(1).mean() for t in lst]))
        bl = res[s]["trials"].get((tag, sid))   # the benign control mirroring this scenario (same length and family)
        row["benign_control"] = {keyB(b): {v: float(np.mean([hits(t[v][0], TH[s][b]).mean() for t in bl])) for v in ("inplace", "syn", "syn_flat")} for b in OPS}
        row["share_events_changed_by_flattening"] = float(np.mean([t["changed"].mean() for t in lst]))
        for t in lst: npool += int(t["in_pool"].sum()); nchg += int(t["changed"].sum()); nall += len(t["in_pool"])
        cf["per_scenario"][f"{sname(tag, sid)}|{deid[s]}"] = row
for b in OPS:
    cf["mean"][keyB(b)] = {k: float(np.mean([r_[keyB(b)][k] for r_ in cf["per_scenario"].values()])) for k in ("orig", "pool_payload_flattened", "val_group_ignored")}
    cf["mean"][keyB(b)].update({f"benign_control_{v}": float(np.mean([r_["benign_control"][keyB(b)][v] for r_ in cf["per_scenario"].values()])) for v in ("inplace", "syn", "syn_flat")})
cf["n_scenarios"] = len(cf["per_scenario"]); cf["attack_events_total"] = nall; cf["attack_events_payload_pool_sample"] = npool; cf["attack_events_changed_by_flattening"] = nchg
out["attack_counterfactual"] = cf
# ---- instantiation check on the stored scenario JSONs
ic = collections.defaultdict(collections.Counter)
for s in res:
    for (tag, sid), c in res[s]["inst_check"].items():
        for k, v in c.items(): ic[tag][k] += v
out["instantiation_check_scenario_json"] = {k: dict(v) for k, v in ic.items()}
out["checks"] = checks; out["variants"] = VDESC
out["design"] = {"identities": len(res), "trials_per_benign_scenario": 8, "budgets": ["1/7", "1", "10"],
                 "benign_scenarios": "one per real Table VI scenario of the identity, same length; lengths 10/20/30/40 for the identity without scenarios",
                 "source": "contiguous run of the identity's own events in the evaluation half of its continuous stream; start drawn with reinject_trial's anchor rule (uniform in [0.1, 0.6] of the evaluation half, kept a window away from the ends)",
                 "injection": "diag_reinject.reinject_trial with the seed of the real trial of the same index (42*1000+trial), window 1500, jitter 0.3, own relative gaps; output written and re-read in the fair-stream format {a,t,r,e,rp}",
                 "scoring": "training boundary rebuilt with ladder_dump.Boundary (in-place and real attack scores reproduce dump_*.pkl exactly)",
                 "threshold": "aggregate_budget.py: per group floor(b/3 * calibration days)-th largest calibration score; first-seen any-slot rule: any group score > 0",
                 "aggregation": "per scenario mean over trials of the alerting share; per identity mean over scenarios; pooled mean over identities"}
(OUT / "negative_control.json").write_text(json.dumps(out, indent=1))
# ---- md
P = lambda x: "--" if x is None else f"{x:.3f}"
md = ["# Negative control: the victim's own benign events through the attack-injection path", "",
      "Generated by `negative_control.py` from `negative_control_server.py` scores (2026-11-20). Numbers are shares of benign events that alert.", "",
      "Design as run: for each of the ten continuous-stream identities, one benign scenario per Table VI scenario of that identity "
      "(same length; lengths 10/20/30/40 for the identity without scenarios), 8 trials each. A trial takes a contiguous run of the "
      "identity's own events from the evaluation half, starting at a position drawn with reinject_trial's anchor rule applied to the "
      "evaluation half, and injects it with reinject_trial using the seed of the real trial of the same index (window 1500, jitter 0.3, "
      "the run's own gaps); events are written and re-read in the fair-stream format and scored with the training boundary "
      "(ladder_dump.Boundary). The fair injector (dump_fair_streams.py) does not create identifiers or request values: those come from the "
      "scenario synthesizer upstream (src/attacks/synthesize_attacks_v5.py attack_step / chain_fl_replay; synthesize_pay_struct.py), "
      "so the synthesizer's instantiation is applied in the `syn*` and `f_*` variants. Thresholds as aggregate_budget.py; at these "
      "identities the per-group thresholds give identical alerts at the three budgets, so the three budget columns coincide.", "",
      "## Pooled (mean over the ten identities)", "", "| variant | b=1/7 | b=1 | b=10 | first-seen any slot |", "|---|---|---|---|---|"]
for v in VAR: md.append(f"| {v}: {VDESC[v]} | " + " | ".join(P(out['pooled_mean_over_identities'][v][k]) for k in ("1/7", "1", "10", "firstseen")) + " |")
md += ["", "## Per identity (in place / fair injector only / injector + synthesizer instantiation)", "",
       "| identity | scenarios (lengths) | b=1/7 | b=1 | b=10 | first-seen any slot |", "|---|---|---|---|---|---|"]
for nm, row in out["per_identity"].items():
    a = row["alert_share"]; ls = ",".join(str(x["length"]) for x in row["scenarios"])
    md.append(f"| {nm} | {row['n_benign_scenarios']} ({ls}) | " + " | ".join(" / ".join(P(a[v][k]) for v in ("inplace", "inj", "syn")) for k in ("1/7", "1", "10", "firstseen")) + " |")
md += ["", "## Which field: one change at a time (pooled mean over identities)", "", "| variant | b=1/7 | b=1 | b=10 | first-seen |", "|---|---|---|---|---|"]
for v in ("inplace", "f_r", "f_e", "f_rp", "f_rpflat", "syn_step", "syn_flat"): md.append(f"| {v} | " + " | ".join(P(out['pooled_mean_over_identities'][v][k]) for k in ("1/7", "1", "10", "firstseen")) + " |")
md += ["", "## Slot groups of alerting injected benign events (syn variant, events pooled over identities)", ""]
for k in ("1/7", "1", "10", "firstseen"):
    x = sg["syn"][k]; md.append(f"- {k}: {x['alerting_events']} alerting events; group fires share " + ", ".join(f"{g} {P(x['group_fires_share'][g])}" for g in G) + "; patterns " + ", ".join(f"{p} {c}" for p, c in x["pattern_counts"].items())
              + "; slot giving the firing group's score (group:kind:status) " + ", ".join(f"{p} {c}" for p, c in x["firing_slot_kind_status_counts"].items()))
md.append("- status: new_slot = (action, key) never seen in training (e.g. a raw nested key the extractor would have flattened); new_ident = known key, value never seen")
md += ["", "## Real Table VI attack events: original / pool payloads flattened / payload group ignored (mean over scenarios)", ""]
for k in ("1/7", "1", "10", "firstseen"):
    x = cf["mean"][k]; md.append(f"- {k}: " + " / ".join(P(x[c]) for c in ("orig", "pool_payload_flattened", "val_group_ignored")))
md.append(f"- {cf['n_scenarios']} scenarios; attack event instances (all trials) {nall}, payload an exact fleet-pool sample {npool}, changed by flattening {nchg}")
md += ["- mean over the same scenarios of the matched benign control (in place / syn / syn_flat): " + "; ".join(f"{k} " + " / ".join(P(cf['mean'][k][f'benign_control_{v}']) for v in ("inplace", "syn", "syn_flat")) for k in ("1/7", "1", "10", "firstseen")),
       "", "### Per scenario at b=1: attack orig / attack pool payloads flattened / attack payload group ignored ; matched benign control in place / syn ; share of attack events with act and tgt score 0 ; share with a pool payload", "",
       "| scenario | victim | attack | benign control | act,tgt = 0 | pool payload |", "|---|---|---|---|---|---|"]
for k, r_ in cf["per_scenario"].items():
    sc_, vic = k.split("|"); md.append(f"| {sc_} | {vic} | {P(r_['1']['orig'])} / {P(r_['1']['pool_payload_flattened'])} / {P(r_['1']['val_group_ignored'])} | {P(r_['benign_control']['1']['inplace'])} / {P(r_['benign_control']['1']['syn'])} | {P(r_['share_events_act_and_tgt_score_zero'])} | {P(r_['share_events_payload_is_pool_sample'])} |")
md += ["", "## Checks", "", f"- max |in-place score - dump_*.pkl score| over identities: {max(c['max_abs_diff_inplace_vs_dump'] for c in checks.values())}",
       f"- max |real attack score - dump_*.pkl atk score|: {max(c['max_abs_diff_attack_vs_dump'] for c in checks.values())}",
       f"- max |injector-only score - in-place score|: {max(c['max_abs_diff_injector_only_vs_inplace'] for c in checks.values())}",
       "- instantiation check on the stored scenario JSONs (attack events of the Table VI scenarios of these identities): " + "; ".join(f"{t}: " + ", ".join(f"{k} {v}" for k, v in c.items()) for t, c in out["instantiation_check_scenario_json"].items())]
(OUT / "negative_control.md").write_text("\n".join(md) + "\n"); print("\n".join(md))
