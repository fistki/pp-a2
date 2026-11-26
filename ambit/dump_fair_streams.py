"""Writes the attack streams: every scenario injected into a window of its victim's test events.

Each trial takes a jittered mid-stream anchor in the victim's test stream, re-stamps the attack events from that
anchor with jittered gaps, and merges them into the window of real events around the anchor (reinject_trial of
diag_reinject.py). The seeds are fixed, so every method is scored on the same streams.

Output: <outdir>/<scenario_id>.json
  { target_nhi, short, scenario_class, n_attack, trials: [ {events:[{a,t,r,e,rp}...], is_attack:[0/1...]} ] }

Usage (from the repository root, after ambit/prepare.py):
  python3 ambit/dump_fair_streams.py --scenarios data/attacks/synthesized_attacks_v7.json --trials 8 --outdir <dir>
"""
from __future__ import annotations
import argparse
import json
import random
from pathlib import Path

import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from lite_frame import E          # event loader, record normaliser, short name of an identity
from diag_reinject import parse_t, reinject_trial


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", default="data/synthesized_attacks_v7.json")
    ap.add_argument("--trials", type=int, default=8)
    ap.add_argument("--window_half", type=int, default=1500)
    ap.add_argument("--jitter", type=float, default=0.3)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--outdir", default="csgad_baseline/results/fair_streams")
    args = ap.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    scen_blob = json.loads(Path(args.scenarios).read_text())
    manifest = {}
    for s in scen_blob["scenarios"]:
        sid = s["scenario_id"]
        short = E.safe_short(s["target_nhi"])
        test_full = [E.normalise(e) for e in E.load_test_events(short)]
        if len(test_full) < 100:
            print(f"  {sid}: SKIP ({len(test_full)} test events)")
            continue
        test_full_ts = [parse_t(e["t"]) for e in test_full]
        atk_ev = [E.normalise(e) for e in s["events"]
                  if str(e.get("phase", "attack") or "attack").startswith("attack")]
        atk_ts = [parse_t(e["t"]) for e in atk_ev]
        rel = [0.0] + [max(0.0, atk_ts[i] - atk_ts[i - 1]) for i in range(1, len(atk_ts))]
        trials = []
        for tr in range(args.trials):
            rng = random.Random(args.seed * 1000 + tr)
            merged, is_attack = reinject_trial(
                test_full_ts, test_full, atk_ev, rel, rng,
                args.window_half, args.jitter)
            trials.append({
                "events": [{"a": e["a"], "t": e["t"], "r": e["r"],
                            "e": e["e"], "rp": e.get("rp", {})} for e in merged],
                "is_attack": [int(b) for b in is_attack],
            })
        rec = {"target_nhi": s["target_nhi"], "short": short,
               "scenario_class": s.get("scenario_class", "?"),
               "n_attack": len(atk_ev), "trials": trials}
        (outdir / f"{sid}.json").write_text(json.dumps(rec))
        manifest[sid] = {"short": short, "scenario_class": rec["scenario_class"],
                         "n_attack": rec["n_attack"], "n_trials": len(trials)}
        print(f"  {sid:20s} [{rec['scenario_class']}] {len(trials)} trials, "
              f"~{len(trials[0]['events'])} ev/trial, "
              f"{sum(trials[0]['is_attack'])} attack")
    (outdir / "manifest.json").write_text(json.dumps(
        {"config": {"trials": args.trials, "jitter": args.jitter,
                    "window_half": args.window_half, "seed": args.seed,
                    "scenarios": args.scenarios},
         "scenarios": manifest}, indent=2))
    print(f"wrote {len(manifest)} scenario streams to {outdir}")


if __name__ == "__main__":
    main()
