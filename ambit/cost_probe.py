#!/usr/bin/env python3
"""X8: per-event processing time and boundary state size of the fixed configuration. usage: cost_probe.py <out.json>"""
import json, math, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import ladder as LD
out = {}
for short in ("app-platform-role", "service-role-ecs", "admin-sso-role", "secaudit-role-b", "ecs-task-exec-role", "marketplace-lambda-role"):
    ev = []
    with (LD.D / f"events_train_{short}.jsonl").open() as fh:
        for i, line in enumerate(fh):
            if i >= 300000: break
            ev.append(LD.E.normalise(json.loads(line)))
    B = LD.Boundary(); tim = []
    for k, e in enumerate(ev):
        t0 = time.perf_counter(); B.score(e); a, sl = LD.slots(e); B.update(a, sl); tim.append(time.perf_counter() - t0)
    ids = sum(len(c) for c in B.cnt.values() if c)
    out[short] = {"events": len(ev), "slots": len(B.N), "stored_identifiers": ids, "frozen_slots": sum(1 for c in B.cnt.values() if c is None), "us_per_event_median": float(np.median(tim) * 1e6), "us_per_event_p99": float(np.quantile(tim, 0.99) * 1e6)}
    print(short, out[short], flush=True)
Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
