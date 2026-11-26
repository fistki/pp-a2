#!/usr/bin/env python3
"""The injector: places a scenario's attack events into a window of its victim's test stream.

Reduced module. dump_fair_streams.py and negative_control_server.py use two functions of the injector, parse_t and
reinject_trial, which are given here, copied unchanged. In the working tree in which the experiments were run, the
module also scored the windows with a comparison scorer that is not part of this release.
"""
import datetime as dt

import numpy as np


def parse_t(s: str) -> float:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def reinject_trial(test_full_ts, test_full_ev, atk_ev, rel_iets, rng,
                   window_half, jitter):
    """Pick a jittered mid-stream anchor, re-stamp + merge the attack."""
    N = len(test_full_ts)
    # shrink the context window for short streams so a mid-stream anchor exists
    wh = min(window_half, max(20, (N - 10) // 3))
    lo = max(int(0.1 * N), wh)
    hi = min(int(0.6 * N), N - wh)
    if hi <= lo:
        lo, hi = wh, N - wh
    if hi <= lo:
        lo, hi = 1, max(2, N - 1)
    a_idx = rng.randint(lo, hi)
    window_half = wh
    anchor_t = test_full_ts[a_idx]
    # business-hour nudge: snap onto the anchor event's time (already real)
    # window of real normal context around the anchor
    w0, w1 = a_idx - window_half, a_idx + window_half
    win_ev = test_full_ev[w0:w1]
    # re-stamp attack: anchor + cumulative(rel_iet * jitter)
    t = anchor_t + rng.uniform(0, 30)
    restamped = []
    for k, e in enumerate(atk_ev):
        ee = dict(e)
        ee["t"] = dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat().replace("+00:00", "Z")
        restamped.append(ee)
        gap = rel_iets[k] if k < len(rel_iets) else 30.0
        jit = 1.0 + rng.uniform(-jitter, jitter)
        t += max(0.1, gap * jit)
    tagged = [(e, False) for e in win_ev] + [(e, True) for e in restamped]
    tagged.sort(key=lambda x: parse_t(x[0]["t"]))
    merged = [x[0] for x in tagged]
    is_attack = np.array([x[1] for x in tagged], dtype=bool)
    return merged, is_attack
