#!/usr/bin/env python3
"""First-time events of one identity on raw identifiers, by action and kind of resource (Table I, raw-identifier column).

usage: first_time_events.py <identity> <out.json>      e.g. first_time_events.py app-platform-role results/change/first_time_app-platform-role.json

An event is first-time when it carries an action, or an (action, target) pair, that the identity issues for the first
time after its first 14 days, as in change_attr.py. The target is the released identifier, so every new task or
instance is a new pair. Events are counted by action and by the first two levels of the target (service and type of
resource, which the release keeps as they are), for example ListTagsForResource on ecs:task."""
import collections, json, re, sys
from datetime import datetime
from pathlib import Path
HERE = Path(__file__).resolve().parent; D = HERE.parent / "output" / "sub_nhi_check" / "all_nhi_v2"; BURN = 14 * 86400.0
def ts(x): return datetime.fromisoformat(x[:19] + "+00:00").timestamp()

short, outp = sys.argv[1], sys.argv[2]
sa = set(); sar = set(); t0 = None; by = collections.Counter(); n = 0; new_action = 0
for sp in ("train", "test"):
    with (D / f"events_{sp}_{short}.jsonl").open() as fh:
        for line in fh:
            e = json.loads(line); t = ts(e["t"]); a = e.get("a") or ""; r = e.get("r") or ""
            if t0 is None: t0 = t
            na = a not in sa; nar = (a, r) not in sar
            if na: sa.add(a)
            if nar: sar.add((a, r))
            if (na or nar) and t - t0 > BURN:
                n += 1; new_action += na; by[(a, "/".join(re.split(r"[:/]", r)[:2]))] += 1
out = {"identity": short, "first_time_events": n, "with_a_new_action": int(new_action),
       "by_action_and_resource_type": [[a, k, c] for (a, k), c in by.most_common()]}
Path(outp).write_text(json.dumps(out, indent=1))
print(short, "first-time events", n, "| with a new action", new_action)
for (a, k), c in by.most_common(8): print(f"  {c:6d}  {a}  on  {k}")
