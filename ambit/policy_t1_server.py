#!/usr/bin/env python3
"""Helper for policy_check.py.
(1) Rebuilds the foreign-target set T1 of each identity exactly as ladder_online4.py lines 45-58 (same data, same filters,
    same random.Random(0) draw), and keeps only (eventName, eventSource, other identity) of each T1 event.
(2) Counts, per identity, its own events by (eventName, eventSource, success = empty error code) over train and test.
The output holds raw identity names; policy_check.py converts them to public names and never writes the raw ones.
(3) With --fair, writes instead the attack events of every trial of the scored fair streams (eventName and error code, stream order).
usage: python3 policy_t1_server.py <out.json>
                                         python3 policy_t1_server.py --fair <out.json>"""
import collections, json, random, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import idorder   # release: bins sort in the order of the original identity names (see idorder.py)
D = Path("output/sub_nhi_check/all_nhi_v2")


def norm(e):   # the fields of the record normaliser (lite_frame.E.normalise) that T1 uses, plus the error code
    return {"a": e.get("a") or e.get("action") or "", "r": e.get("r") or e.get("rinstance") or "", "s": e.get("s") or e.get("eventSource") or "",
            "e": e.get("e") or e.get("errorCode") or ""}


def work(short):
    rng = random.Random(0); known = set(); acts = set(); own = collections.Counter(); n = 0
    for sp in ("train", "test"):
        with (D / f"events_{sp}_{short}.jsonl").open() as fh:
            for line in fh:
                e = norm(json.loads(line)); known.add((e["a"], e["r"])); acts.add(e["a"]); own[(e["a"], e["s"], e["e"] == "")] += 1; n += 1
    own_l = [[a, s, ok, c] for (a, s, ok), c in own.items()]
    if n < 100: return short, {"n": n, "t1": None, "own": own_l}
    by = collections.defaultdict(list)
    for f in sorted(D.glob("events_test_*.jsonl")):
        u = f.name[len("events_test_"):-len(".jsonl")]
        if u == short: continue
        with f.open() as fh:
            for i, line in enumerate(fh):
                if i >= 100000: break
                e = norm(json.loads(line))
                if e["a"] in acts and (e["a"], e["r"]) not in known and len(by[(u, e["a"])]) < 200: by[(u, e["a"])].append(dict(e, u=u))
    t1 = []; keys = sorted(by, key=idorder.key); rng.shuffle(keys); i = 0
    while keys and len(t1) < 200 and i < 4000:
        k = keys[i % len(keys)]; i += 1
        if by[k]: t1.append(by[k].pop(rng.randrange(len(by[k]))))
    return short, {"n": n, "t1": [[e["a"], e["s"], e["u"], e["e"]] for e in t1], "own": own_l}


def fair(outp):
    """--fair: the attack events of every trial of the scored fair streams, as (eventName, error code) in stream order"""
    out = {}
    for tag, d in (("v5", "fair_streams_v5"), ("v7", "fair_streams"), ("pay_struct", "fair_streams_pay_struct")):
        for f in sorted((Path("csgad_baseline/results") / d).glob("*.json")):
            if f.name == "manifest.json": continue
            b = json.loads(f.read_text())
            out[f"{tag}|{f.stem}"] = {"short": b["short"], "trials": [[[e["a"], e.get("e") or ""] for e, x in zip(tr["events"], tr["is_attack"]) if x] for tr in b["trials"]]}
    Path(outp).write_text(json.dumps(out)); print(len(out), "fair-stream scenarios")


if __name__ == "__main__":
    if sys.argv[1] == "--fair": fair(sys.argv[2]); sys.exit(0)
    shorts = sorted(f.name[len("events_train_"):-len(".jsonl")] for f in D.glob("events_train_*.jsonl"))
    with Pool(6) as p: res = dict(p.map(work, sorted(shorts, key=lambda s: -(D / f"events_train_{s}.jsonl").stat().st_size), chunksize=1))
    Path(sys.argv[1]).write_text(json.dumps(res)); print({s: (r["n"], None if r["t1"] is None else len(r["t1"])) for s, r in res.items()})
