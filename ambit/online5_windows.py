#!/usr/bin/env python3
"""Sliding-window budget compliance from the incidents recorded by ladder_online5.py (before attribution: no change-call explanation).
Per identity and budget b (alerts per identity-day):
  1. realised incidents per day over the judged span (first judged event to last event) and its ratio to b
  2. windows of 7 and 30 days, step 1 day, from the judged start, fully inside the judged span (start + L days <= last event);
     an incident counts in a window when its start (first crossing) lies in [window start, window start + L days);
     share of windows with count > b*L and > 2b*L (exact rational comparison), worst window count and its ratio to b*L;
     identities judged for less than L days get no window and are listed separately
  3. crossings per incident (median, max), incident duration = last crossing - first crossing (median, max)
  4. pooled per budget: identities with every 30-day window within 2b*30 / within b*30, share of identity-windows within 2b / b
  coverage per budget: judged identity-days / identity-days from each identity's first to last event
Names are de-identified with the "nhis" map; times are shifted to the released timeline (raw epoch - time_shift_seconds).
usage: online5_windows.py <online5_raw.json> <public_names.json> <out_dir>   (writes online5.json, online5_windows.md)"""
import json, sys
from fractions import Fraction
from pathlib import Path
import numpy as np
LABEL = {"0.03333333333333333": "1/30", "0.14285714285714285": "1/7", "0.3333333333333333": "1/3", "1.0": "1", "3.0": "3", "10.0": "10"}
ORDER = list(LABEL)
LENS = (7, 30); DAY = 86400


def frac(al): return Fraction(float(al)).limit_denominator(1000)


def metrics(rec, al):
    b = frac(al); T0, T1 = rec["t0"], rec["t1"]; span = T1 - T0; days = max(span / DAY, 1e-9); inc = np.array(rec["incidents"], np.int64).reshape(-1, 3)
    st = np.sort(inc[:, 0]); n = len(inc); m = {"judged_days": span / DAY, "incidents": n, "per_day": n / days, "ratio_to_b": n / days / float(b), "per30": n / days * 30.0, "avg_within_2b": bool(n / days * 30.0 <= 60.0 * float(al)), "crossings": len(rec["cross"])}
    for L in LENS:
        if span < L * DAY: m[f"w{L}"] = None; continue
        Kw = (span - L * DAY) // DAY + 1; ws = T0 + DAY * np.arange(Kw, dtype=np.int64); c = np.searchsorted(st, ws + L * DAY, "left") - np.searchsorted(st, ws, "left")
        lim = b * L; over_b = int(sum(1 for x in c if Fraction(int(x)) > lim)); over_2b = int(sum(1 for x in c if Fraction(int(x)) > 2 * lim))
        m[f"w{L}"] = {"windows": int(Kw), "over_b": over_b, "over_2b": over_2b, "share_over_b": over_b / Kw, "share_over_2b": over_2b / Kw, "worst": int(c.max()), "worst_ratio": float(Fraction(int(c.max())) / lim), "worst_start_day": float((ws[int(np.argmax(c))] - T0) / DAY)}
    if n:
        k = inc[:, 2]; du = inc[:, 1] - inc[:, 0]
        m.update({"cross_per_inc_median": float(np.median(k)), "cross_per_inc_max": int(k.max()), "dur_s_median": float(np.median(du)), "dur_s_max": int(du.max())})
    else: m.update({"cross_per_inc_median": None, "cross_per_inc_max": None, "dur_s_median": None, "dur_s_max": None})
    return m


def f3(x): return "--" if x is None else f"{x:.3f}"
def fmin(x): return "--" if x is None else f"{x / 60.0:.1f}"
def fk(x): return "--" if x is None else (f"{int(x)}" if float(x).is_integer() else f"{x}")


def main(rawp, mapp, outd):
    raw = json.loads(Path(rawp).read_text()); mp = json.loads(Path(mapp).read_text()); nm = mp["nhis"]; sh = int(mp["time_shift_seconds"]); ids = raw["ids"]
    miss = [s for s in ids if s not in nm]
    if miss: sys.exit(f"{len(miss)} identities without a de-identified name; nothing written")
    out = {"about": "ladder_online5.py records + online5_windows.py metrics; incidents before attribution; times are epoch seconds on the released (shifted) timeline",
           "budgets_alerts_per_identity_day": [LABEL[k] for k in ORDER], "window_rule": "windows of L days, step 1 day, from the judged start, fully inside the judged span; incident counted by its first crossing in [start, start + L days)",
           "cross_groups_bitmask": {"act": 1, "tgt": 2, "val": 4}, "ids": {}, "pooled": {}, "coverage": {}}
    ck = raw["check"]; out["check"] = {k: v for k, v in ck.items() if k not in ("mismatch", "only_here", "only_ref")}
    out["check"]["mismatch"] = [[nm[x[0]]] + x[1:] for x in ck["mismatch"]]; out["check"]["only_here"] = [nm[s] for s in ck["only_here"]]; out["check"]["only_ref"] = [nm.get(s, "?") for s in ck["only_ref"]]
    for s, r in ids.items():
        o = {"n": r["n"], "n_train": r["n_train"], "span_days": r["span_days"], "t_first": None if r["t_first"] is None else r["t_first"] - sh, "t_last": None if r["t_last"] is None else r["t_last"] - sh, "budgets": {}}
        for al in ORDER:
            if al not in r["rec"]: continue
            rec = r["rec"][al]; j = r["judge"][al]
            o["budgets"][LABEL[al]] = {"judged": {"t0": rec["t0"] - sh, "t1": rec["t1"] - sh, "days": j["days"], "start_event": j["start_event"], "start_day": j["start_day"]}, "metrics": metrics(rec, al),
                                       "incidents": [[a - sh, b - sh, c] for a, b, c in rec["incidents"]], "cross": [[t - sh, g] for t, g in rec["cross"]]}
        out["ids"][nm[s]] = o
    D = out["ids"]; S = sorted(D); total_all = sum((D[s]["t_last"] - D[s]["t_first"]) / DAY for s in S if D[s]["t_first"] is not None); S100 = [s for s in S if D[s]["n"] >= 100]; total_100 = sum((D[s]["t_last"] - D[s]["t_first"]) / DAY for s in S100)
    for al in ORDER:
        lb = LABEL[al]; J = [s for s in S if lb in D[s]["budgets"]]; M = {s: D[s]["budgets"][lb]["metrics"] for s in J}; jd = sum(M[s]["judged_days"] for s in J)
        out["coverage"][lb] = {"judged_identities": len(J), "identities": len(S), "judged_identity_days": jd, "identity_days_all": total_all, "share_all": jd / total_all, "identities_100": len(S100), "identity_days_100": total_100, "share_100": jd / total_100,
                               "per_identity": {s: (M[s]["judged_days"] / ((D[s]["t_last"] - D[s]["t_first"]) / DAY) if s in M else 0.0) for s in S100}}
        P = {"judged": len(J), "incidents": sum(M[s]["incidents"] for s in J), "judged_days": jd, "avg_within_2b": sum(M[s]["avg_within_2b"] for s in J), "ratio_le_1": sum(M[s]["ratio_to_b"] <= 1.0 for s in J), "ratio_le_2": sum(M[s]["ratio_to_b"] <= 2.0 for s in J)}
        P["pooled_per_day"] = P["incidents"] / jd if jd else None; P["pooled_ratio_to_b"] = P["pooled_per_day"] / float(frac(al)) if jd else None
        allk = np.concatenate([np.array(D[s]["budgets"][lb]["incidents"], np.int64).reshape(-1, 3) for s in J]) if J else np.zeros((0, 3), np.int64)
        P.update({"cross_per_inc_median": float(np.median(allk[:, 2])) if len(allk) else None, "cross_per_inc_max": int(allk[:, 2].max()) if len(allk) else None, "dur_s_median": float(np.median(allk[:, 1] - allk[:, 0])) if len(allk) else None, "dur_s_max": int((allk[:, 1] - allk[:, 0]).max()) if len(allk) else None})
        for L in LENS:
            W = [s for s in J if M[s][f"w{L}"] is not None]; tw = sum(M[s][f"w{L}"]["windows"] for s in W); o2 = sum(M[s][f"w{L}"]["over_2b"] for s in W); o1 = sum(M[s][f"w{L}"]["over_b"] for s in W)
            P[f"w{L}"] = {"identities_with_windows": len(W), "no_window": [s for s in J if M[s][f"w{L}"] is None], "every_window_within_2b": sum(M[s][f"w{L}"]["over_2b"] == 0 for s in W), "every_window_within_b": sum(M[s][f"w{L}"]["over_b"] == 0 for s in W),
                          "avg_within_2b_among_these": sum(M[s]["avg_within_2b"] for s in W), "windows": tw, "windows_within_2b": tw - o2, "windows_within_b": tw - o1, "share_within_2b": (tw - o2) / tw if tw else None, "share_within_b": (tw - o1) / tw if tw else None}
        out["pooled"][lb] = P
    # ---- markdown
    ck = out["check"]; L_ = ["# Budget compliance over sliding windows (online run of ladder_online4.py, incidents before attribution)", "",
          "Source: ladder_online5.py (server, benign stream of the online run, attack checkpoints skipped) and online5_windows.py. Budgets b in alerts per identity-day. "
          "Windows of 7 and 30 days step 1 day from the identity's judged start, fully inside the judged span (judged start to last event); an incident counts in the window holding its first crossing. "
          "'> b' means more incidents in the window than b times its length (exact comparison); 'within 2b' means at most 2b times the length. Incidents are counted before attribution. Names de-identified.", "",
          f"Reproduction check against online4.json: {ck['identities']} identities, {ck['budgets']} (identity, budget) pairs, {ck['fields']} fields compared (n, span, judge start/days/events, crossing events, incidents, per30, any/svc attribution counts, by-group, test-period counts); mismatches {len(ck['mismatch'])}.", ""]
    L_ += ["## Judged coverage", "", f"| b | judged identities | judged identity-days | share of identity-days, all {len(S)} identities | share, {len(S100)} identities with >= 100 events |", "|---|---|---|---|---|"]
    for al in ORDER:
        c = out["coverage"][LABEL[al]]; L_.append(f"| {LABEL[al]} | {c['judged_identities']}/{c['identities']} | {c['judged_identity_days']:.1f} | {c['share_all']:.3f} ({c['judged_identity_days']:.1f}/{c['identity_days_all']:.1f}) | {c['share_100']:.3f} ({c['judged_identity_days']:.1f}/{c['identity_days_100']:.1f}) |")
    L_ += ["", "## Pooled per budget, 30-day windows", "", "| b | judged | with a 30-d window | every 30-d window within 2b | every 30-d window within b | identity-windows within 2b | identity-windows within b | average criterion (per 30 d <= 2b), all judged / with a window | judged < 30 d (no window) |", "|---|---|---|---|---|---|---|---|---|"]
    for al in ORDER:
        P = out["pooled"][LABEL[al]]; w = P["w30"]
        L_.append(f"| {LABEL[al]} | {P['judged']} | {w['identities_with_windows']} | {w['every_window_within_2b']} | {w['every_window_within_b']} | {w['windows_within_2b']}/{w['windows']} ({f3(w['share_within_2b'])}) | {w['windows_within_b']}/{w['windows']} ({f3(w['share_within_b'])}) | {P['avg_within_2b']} / {w['avg_within_2b_among_these']} | {', '.join(w['no_window']) or '--'} |")
    L_ += ["", "## Pooled per budget, 7-day windows", "", "| b | with a 7-d window | every 7-d window within 2b | every 7-d window within b | identity-windows within 2b | identity-windows within b | judged < 7 d (no window) |", "|---|---|---|---|---|---|---|"]
    for al in ORDER:
        P = out["pooled"][LABEL[al]]; w = P["w7"]
        L_.append(f"| {LABEL[al]} | {w['identities_with_windows']} | {w['every_window_within_2b']} | {w['every_window_within_b']} | {w['windows_within_2b']}/{w['windows']} ({f3(w['share_within_2b'])}) | {w['windows_within_b']}/{w['windows']} ({f3(w['share_within_b'])}) | {', '.join(w['no_window']) or '--'} |")
    L_ += ["", "## Pooled per budget, realised rate and incident shape", "", "| b | incidents | judged identity-days | pooled incidents per day (ratio to b) | identities with realised ratio <= 1 / <= 2 | crossings per incident median / max | duration median / max (min) |", "|---|---|---|---|---|---|---|"]
    for al in ORDER:
        P = out["pooled"][LABEL[al]]
        L_.append(f"| {LABEL[al]} | {P['incidents']} | {P['judged_days']:.1f} | {f3(P['pooled_per_day'])} ({f3(P['pooled_ratio_to_b'])}) | {P['ratio_le_1']} / {P['ratio_le_2']} of {P['judged']} | {fk(P['cross_per_inc_median'])} / {fk(P['cross_per_inc_max'])} | {fmin(P['dur_s_median'])} / {fmin(P['dur_s_max'])} |")
    for al in ORDER:
        lb = LABEL[al]; J = [s for s in S if lb in D[s]["budgets"]]
        L_ += ["", f"## Per identity, b = {lb} ({len(J)} judged)", "", "| identity | judged days | incidents | per day (ratio to b) | 7-d windows: n, > b, > 2b, worst (ratio) | 30-d windows: n, > b, > 2b, worst (ratio) | crossings per incident med / max | duration med / max (min) |", "|---|---|---|---|---|---|---|---|"]
        for s in J:
            m = D[s]["budgets"][lb]["metrics"]
            def wc(x): return "no window" if x is None else f"{x['windows']}, {x['over_b']} ({x['share_over_b']:.3f}), {x['over_2b']} ({x['share_over_2b']:.3f}), {x['worst']} ({x['worst_ratio']:.2f})"
            L_.append(f"| {s} | {m['judged_days']:.1f} | {m['incidents']} | {m['per_day']:.3f} ({m['ratio_to_b']:.2f}) | {wc(m['w7'])} | {wc(m['w30'])} | {fk(m['cross_per_inc_median'])} / {fk(m['cross_per_inc_max'])} | {fmin(m['dur_s_median'])} / {fmin(m['dur_s_max'])} |")
    L_ += ["", "## Judged share of each identity's first-to-last-event span", "", "| identity | span days | " + " | ".join(LABEL[a] for a in ORDER) + " |", "|---|---|" + "---|" * len(ORDER)]
    for s in S100: L_.append(f"| {s} | {(D[s]['t_last'] - D[s]['t_first']) / DAY:.1f} | " + " | ".join(f"{out['coverage'][LABEL[a]]['per_identity'][s]:.3f}" for a in ORDER) + " |")
    L_ += ["", "Identities with fewer than 100 events (never judged): " + ", ".join(f"{s} ({D[s]['n']} events, {(D[s]['t_last'] - D[s]['t_first']) / DAY:.1f} d)" for s in S if D[s]["n"] < 100), ""]
    txt = "\n".join(L_); js = json.dumps(out)
    leak = [k for k in nm if nm[k] != k and (k in txt or k in js)]   # release: a name that is its own public name is no leak
    if leak: sys.exit(f"raw name found in output ({len(leak)}); nothing written")
    Path(outd, "online5.json").write_text(js); Path(outd, "online5_windows.md").write_text(txt); print(txt)


if __name__ == "__main__": main(*sys.argv[1:4])
