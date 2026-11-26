#!/usr/bin/env python3
"""Overlap of the foreign-target sets of ladder_online6.py: per identity, how many events
the original T1 (eventName only) and T1new ((service, eventName)) share, an event being identified by (other identity,
line number in its test file). The two sets are rebuilt with the code of ladder_online6.py (same filters, same draws).
For identities without service-mismatched events the candidate pools are the same, but the bins sort by (identity,
service, name) instead of (identity, name), so the shuffled order and the draw can differ.
Output (raw identity names): {short: {"T1": n, "T1new": n, "shared": n, "T1_mismatch": n}}.
 usage: ladder_online6_overlap.py <out.json>"""
import collections, json, os, random, sys
from multiprocessing import Pool
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import ladder as LD
from ladder_online6 import draw
E = LD.E; D = LD.D; svc = LD.svc
NPROC = int(os.environ.get("NPROC", "6"))


def work(short):
    ev = []
    for sp in ("train", "test"):
        with (D / f"events_{sp}_{short}.jsonl").open() as fh:
            for line in fh: ev.append(E.normalise(json.loads(line)))
    if len(ev) < 100: return short, None
    known = {(e["a"], e["r"]) for e in ev}; acts = {e["a"] for e in ev}
    known_s = {(svc(e), e["a"], e["r"]) for e in ev}; acts_s = {(svc(e), e["a"]) for e in ev}; del ev
    by = collections.defaultdict(list); bys = collections.defaultdict(list)
    for f in sorted(D.glob("events_test_*.jsonl")):
        u = f.name[len("events_test_"):-len(".jsonl")]
        if u == short: continue
        with f.open() as fh:
            for i, line in enumerate(fh):
                if i >= 100000: break
                e = E.normalise(json.loads(line)); e["_k"] = (u, i)
                if e["a"] in acts and (e["a"], e["r"]) not in known and len(by[(u, e["a"])]) < 200: by[(u, e["a"])].append(e)
                s = svc(e)
                if (s, e["a"]) in acts_s and (s, e["a"], e["r"]) not in known_s and len(bys[(u, s, e["a"])]) < 200: bys[(u, s, e["a"])].append(e)
    t1 = draw(by, random.Random(0)); t1n = draw(bys, random.Random(0))
    a = {x["_k"] for x in t1}; b = {x["_k"] for x in t1n}
    r = {"T1": len(t1), "T1new": len(t1n), "shared": len(a & b), "T1_mismatch": sum(1 for x in t1 if (svc(x), x["a"]) not in acts_s)}
    print(short[:3], r, flush=True); return short, r


if __name__ == "__main__":
    shorts = sorted(f.name[len("events_train_"):-len(".jsonl")] for f in D.glob("events_train_*.jsonl"))
    with Pool(NPROC) as p: res = dict(p.imap_unordered(work, sorted(shorts, key=lambda s: -(D / f"events_train_{s}.jsonl").stat().st_size), chunksize=1))
    Path(sys.argv[1]).write_text(json.dumps(res))
