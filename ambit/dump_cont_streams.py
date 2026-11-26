#!/usr/bin/env python3
"""AA (E3): attack-free continuous test streams in the --fairstreams format, so the unchanged baseline evaluators can score them.
 usage: dump_cont_streams.py <out_dir> <scenario_json_out>
Every event carries is_attack=True because the evaluators dump only the scores of is_attack events (in order); the flag is not used for scoring."""
import json, pickle, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import lite_frame as F
L = F.L; E = F.E
import __main__; __main__.NHIStats = L.NHIStats
MIN_N = 2000; CAP = 150000; BLOCK = 3000
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
stats = pickle.loads((HERE / "results" / "lite" / "lite_stats.pkl").read_bytes()); scen = []; man = {}
for short in sorted(stats):
    try: tf = [E.normalise(e) for e in E.load_test_events(short)]
    except Exception as ex: print("skip", short, ex, flush=True); continue
    if len(tf) < MIN_N: print("skip short", short, len(tf), flush=True); continue
    ev = tf[:CAP]; nb = int(np.ceil(len(ev) / BLOCK)); cuts = np.array_split(np.arange(len(ev)), nb)
    trials = [{"events": [ev[i] for i in c], "is_attack": [True] * len(c)} for c in cuts]
    sid = f"CONT-{short}"
    (out / f"{sid}.json").write_text(json.dumps({"target_nhi": short, "short": short, "scenario_class": "cont", "n_attack": len(ev), "trials": trials}))
    scen.append({"scenario_id": sid, "target_nhi": short, "target_nhi_name": short, "attack_class": "none", "scenario_class": "cont",
                 "events": [{"phase": "attack", "a": ev[0].get("a") or "", "t": ev[0]["t"]}]})
    man[sid] = {"short": short, "n_test": len(tf), "n_use": len(ev), "blocks": [len(c) for c in cuts]}
    print(sid, len(tf), len(ev), nb, flush=True)
(out / "manifest.json").write_text(json.dumps(man, indent=1))
Path(sys.argv[2]).write_text(json.dumps({"scenarios": scen}))
