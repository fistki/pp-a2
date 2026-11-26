#!/usr/bin/env python3
"""Y: rate of actions new to the identity in normal test months. usage: novel_rate.py <out.json>"""
import collections, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); OUT = sys.argv[1]; sys.argv = [sys.argv[0]]
import lite_frame as F
L = F.L; E = F.E
out = {}
for p in sorted(L.DATA.glob("events_train_*.jsonl")):
    short = p.stem.replace("events_train_", ""); tr = collections.Counter()
    with p.open() as fh:
        for line in fh: tr[E.normalise(json.loads(line)).get("a") or ""] += 1
    q = L.DATA / f"events_test_{short}.jsonl"
    if not q.exists(): continue
    n = 0; new = collections.Counter(); days = set(); newdays = set()
    with q.open() as fh:
        for line in fh:
            e = E.normalise(json.loads(line)); a = e.get("a") or ""; d = str(e.get("t"))[:10]; n += 1; days.add(d)
            if a not in tr: new[a] += 1; newdays.add(d)
    out[short] = {"n_train": sum(tr.values()), "vocab_train": len(tr), "n_test": n, "new_events": sum(new.values()), "new_distinct": len(new), "test_days": len(days), "new_days": len(newdays)}
    print(short, out[short], flush=True)
Path(OUT).write_text(json.dumps(out, indent=1)); print("done")
