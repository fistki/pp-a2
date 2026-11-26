"""Generates the B-RATE scenarios: rate deviation on a regular-baseline NHI (secaudit-role).

Each scenario injects the NHI's own top actions and resource instances in normal proportions at an elevated
cadence, so that only the timing deviates. KDE renaturalization is skipped because the cadence is the mechanism.
The four scenarios differ in the number of events and in the inter-event time.

Output: data/synthesized_attacks_brate_proto.json
"""
from __future__ import annotations
import json
import random
import sys
from datetime import timedelta
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from synthesize_attacks_v5 import (  # type: ignore
    load_splits, load_monthly, load_train_pool, safe_short,
    generate_cover_events, sample_rinstance, make_event,
    random_insertion_t, finalize_scenario, KDE_RENATURALIZE_SKIP, ROOT,
)

# Rate-deviation GRADIENT on one regular-baseline target
# (secaudit-role: CV 0.39, p10 IET 103s, median 179s): a gradient of
# attack STRENGTHS on one target, not a target sweep. Each: NHI's own top
# actions/rinsts in normal proportions.
PK = "arn:aws:iam::000000000524:role/secaudit-role"
# (scenario_id, n_attack, iet_seconds, jitter_frac, note)
GRADIENT = [
    ("B-RATE-burst",      30, 2.5, 0.4, "~70x normal rate"),
    ("B-RATE-fast",       30, 10.0, 0.4, "~18x normal rate"),
    ("B-RATE-sustained",  30, 30.0, 0.4, "~6x normal rate, sustained"),
    ("B-RATE-subtle",     25, 90.0, 0.3, "~2x normal rate"),
]


def chain_b_rate(target_pk, pool, rng, insertion_t, n_attack, iet, jitter_frac):
    """NHI's own top actions (normal proportions, in-vocab rinsts) at an elevated cadence."""
    short = safe_short(target_pk)
    cover = generate_cover_events(target_pk, short, pool, rng,
                                  insertion_t - timedelta(hours=12),
                                  duration_days=0.5, n_events_target=80)
    acts = sorted(((a, sum(c for _, c in cands)) for a, cands in pool.items() if cands),
                  key=lambda x: -x[1])[:8]
    if not acts:
        return cover, []
    actions = [a for a, _ in acts]
    weights = [float(c) for _, c in acts]
    events = []
    t = insertion_t
    for _ in range(n_attack):
        a = rng.choices(actions, weights=weights, k=1)[0]
        rinst, in_train = sample_rinstance(a, pool, rng)
        events.append(make_event(a, rinst, t, "attack_burst", in_train,
                                  mitre_id="T1499", eventSource=""))
        jit = iet * jitter_frac
        t += timedelta(seconds=max(0.5, iet + rng.uniform(-jit, jit)))
    return cover, events


def main():
    splits = load_splits()
    monthly = load_monthly()
    rng = random.Random(42)
    pool = load_train_pool(PK, monthly, splits)
    scenarios = []
    for sid, n_attack, iet, jit, note in GRADIENT:
        KDE_RENATURALIZE_SKIP.add(sid)   # cadence IS the mechanism
        if not pool:
            print(f"{sid}: no train pool for {safe_short(PK)}, skip")
            continue
        it = random_insertion_t(PK, rng)
        cover, attack = chain_b_rate(PK, pool, rng, it, n_attack, iet, jit)
        scen = finalize_scenario(sid, PK, "WR",
                                 "rate-deviation (cadence on regular-baseline NHI)",
                                 "T1499", cover, attack, it, "B",
                                 pool=pool, rng=rng)
        scen["scenario_class"] = "B"
        scen["design_note"] = note
        scenarios.append(scen)
        print(f"{sid:<18} n_attack={scen.get('n_attack')} "
              f"dur={scen.get('attack_duration_seconds')}s  ({note})")
    out = {"version": "brate-proto",
           "source": "B-class redesign prototype: rate-deviation on regular NHIs",
           "kde_renaturalize_skipped": sorted(KDE_RENATURALIZE_SKIP),
           "scenarios": scenarios}
    p = ROOT / "data" / "synthesized_attacks_brate_proto.json"
    p.write_text(json.dumps(out, indent=2))
    print(f"wrote {p}  ({len(scenarios)} scenarios)")


if __name__ == "__main__":
    main()
