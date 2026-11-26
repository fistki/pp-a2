#!/usr/bin/env python3
"""Slot counts and scores of one action of one identity, from the training part (Figure 5 and Section V-B).

usage: slot_counts.py <identity> <action> [out.json]      e.g. slot_counts.py app-platform-role ListTagsForResource

For every slot s of the action it prints N_s (observations), D_s (distinct identifiers) and the score
-ln((D_s + 1/2) / (N_s + 1)) that an identifier unused in s receives (Equation 2), after the boundary has been built
over the training part of the identity exactly as the scripts of the evaluation build it."""
import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import ladder as LD

short, action = sys.argv[1], sys.argv[2]
B = LD.Boundary(); n = 0; na = 0
with (LD.D / f"events_train_{short}.jsonl").open() as fh:
    for line in fh:
        e = LD.E.normalise(json.loads(line)); a, sl = LD.slots(e); B.update(a, sl); n += 1; na += a == action
rows = []
for slot, N in B.N.items():
    if slot == ("A",) or (len(slot) > 1 and slot[1] == action):
        D = B.Dn[slot]; name = {"A": "(A)", "E": "(E, a)", "T": f"(T, a, {slot[2]})" if slot[0] == "T" else "", "V": f"(V, a, {slot[2]})" if slot[0] == "V" else ""}[slot[0]]
        rows.append({"slot": name, "N": int(N), "D": int(D), "score_of_unused": round(-math.log((D + 0.5) / (N + 1.0)), 2)})
out = {"identity": short, "action": action, "training_events": n, "events_of_action": int(na), "slots": rows}
if len(sys.argv) > 3: Path(sys.argv[3]).write_text(json.dumps(out, indent=1))
print(f"{short}: {n} training events, {na} of {action}")
for r in rows: print(f"  {r['slot']:28s} N={r['N']:>9d}  D={r['D']:>5d}  score={r['score_of_unused']:.2f}")
