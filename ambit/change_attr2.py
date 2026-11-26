#!/usr/bin/env python3
"""AO-2 (resource kinds instead of one-off identifiers; post hoc sensitivity) of AO (X1): census of benign boundary-crossing incidents and attribution to mutating calls of humans / deployment tooling.
 usage: change_attr.py <out.json>   (aggregates and role/event names only)"""
import calendar, collections, gzip, json, re, sys, time
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; D = HERE.parent / "output" / "sub_nhi_check" / "all_nhi_v2"; RAW = HERE.parent / "data" / "cloudtrail_consolidated.jsonl.gz"
KIND = re.compile(r"[0-9a-f]{8,}|\d{6,}"); BURN = 14 * 86400.0; DEPLOY = re.compile(r"CodePipeline|CodeBuild|CodeDeploy|CloudFormation", re.I)
def ts(s): return datetime.fromisoformat(s[:19] + "+00:00").timestamp()


def scan(short):
    sa = set(); sar = set(); ev = []; hours = set(); t0 = None
    for sp in ("train", "test"):
        with (D / f"events_{sp}_{short}.jsonl").open() as fh, (HERE.parent / "data" / "kinds" / f"kinds_{sp}_{short}.txt").open() as kh:
            for line, kk in zip(fh, kh, strict=True):   # release: kind index from data/kinds (computed on the original identifiers, see README)
                e = json.loads(line); t = ts(e["t"]); a = e.get("a") or ""; r = int(kk); s = (e.get("s") or "").split(".")[0]
                if t0 is None: t0 = t
                hours.add(int(t // 3600)); na = a not in sa; nar = (a, r) not in sar
                if na: sa.add(a)
                if nar: sar.add((a, r))
                if (na or nar) and t - t0 > BURN: ev.append((t, "action" if na else "pair", s, a))
    ev.sort(); inc = []
    for x in ev:
        if inc and x[0] - inc[-1]["last"] <= 3600: inc[-1]["last"] = x[0]; inc[-1]["n"] += 1; inc[-1]["svc"].add(x[2]); inc[-1]["kinds"].add(x[1]); inc[-1]["acts"].add(x[3])
        else: inc.append({"t": x[0], "last": x[0], "n": 1, "svc": {x[2]}, "kinds": {x[1]}, "acts": {x[3]}})
    print(short, len(ev), len(inc), flush=True); return short, inc, sorted(hours)


def main(outp):
    shorts = sorted(f.name[len("events_train_"):-len(".jsonl")] for f in D.glob("events_train_*.jsonl"))
    with Pool(8) as p: res = p.map(scan, sorted(shorts, key=lambda s: -(D / f"events_train_{s}.jsonl").stat().st_size), chunksize=1)
    S = set(shorts); chg = collections.defaultdict(set); who = collections.Counter(); what = collections.Counter(); n = 0   # chg[hour] = set of services changed
    with gzip.open(RAW, "rt") as fh:
        for line in fh:
            if '"readOnly": false' not in line and '"readOnly":false' not in line: continue
            try: e = json.loads(line)
            except Exception: continue
            if e.get("readOnly") is not False: continue
            ui = e.get("userIdentity") or {}; ty = ui.get("type") or ""; role = (((ui.get("sessionContext") or {}).get("sessionIssuer") or {}).get("arn") or "").split("/")[-1]
            if role in S or any(role.startswith(s_) or s_.startswith(role) for s_ in S if role): continue
            human = ty in ("IAMUser", "Root") or str(e.get("sessionCredentialFromConsole")).lower() == "true"; tool = bool(role and DEPLOY.search(role)) or (ui.get("invokedBy") or "") == "cloudformation.amazonaws.com"
            if not (human or tool): continue
            try: h = calendar.timegm(time.strptime((e.get("eventTime") or "")[:13], "%Y-%m-%dT%H")) // 3600
            except Exception: continue
            svc = (e.get("eventSource") or "").split(".")[0]; chg[h].add(svc); n += 1; who["human:" + ty if human else "tool:" + role[:30]] += 1; what[svc + ":" + (e.get("eventName") or "")] += 1
    print("change calls", n, "hours with change", len(chg), flush=True)
    def near(h): return (h in chg) or ((h - 1) in chg)
    def near_svc(h, svcs): return bool((chg.get(h, set()) | chg.get(h - 1, set())) & svcs)
    out = {"change_calls": n, "change_hours": len(chg), "who": who.most_common(8), "what": what.most_common(20), "ids": {}}; tot = collections.Counter(); L = []
    for short, inc, hours in res:
        if not hours: continue
        ex = [near(int(i["t"] // 3600)) for i in inc]; exs = [near_svc(int(i["t"] // 3600), i["svc"]) for i in inc]; expo = float(np.mean([near(h) for h in hours]))
        acts = collections.Counter(a for i, e_ in zip(inc, ex) if not e_ for a in i["acts"]).most_common(6)
        out["ids"][short] = {"incidents": len(inc), "events": int(sum(i["n"] for i in inc)), "new_action_incidents": int(sum(1 for i in inc if "action" in i["kinds"])), "explained": float(np.mean(ex)) if inc else None, "explained_same_service": float(np.mean(exs)) if inc else None, "exposure": expo, "active_hours": len(hours), "unexplained_actions": acts}
        tot["inc"] += len(inc); tot["ex"] += sum(ex); tot["exs"] += sum(exs); tot["hours"] += len(hours); tot["expo"] += sum(near(h) for h in hours)
    out["pooled"] = {"incidents": tot["inc"], "explained": tot["ex"] / max(tot["inc"], 1), "explained_same_service": tot["exs"] / max(tot["inc"], 1), "exposure": tot["expo"] / max(tot["hours"], 1)}
    Path(outp).write_text(json.dumps(out, indent=1))
    L += [f"change calls {n}; hours with a change call {len(chg)}; by: {who.most_common(6)}", f"top change calls: {what.most_common(12)}", "", "| identity | incidents (new-action) | boundary events | explained | explained, same service | exposure | unexplained: actions |", "|---|---|---|---|---|---|---|"]
    f = lambda v: "--" if v is None else f"{v:.2f}"
    for s, r in sorted(out["ids"].items(), key=lambda x: -x[1]["incidents"]): L.append(f"| {s[:28]} | {r['incidents']} ({r['new_action_incidents']}) | {r['events']} | {f(r['explained'])} | {f(r['explained_same_service'])} | {r['exposure']:.2f} | {[a for a, _ in r['unexplained_actions']][:5]} |")
    L += ["", f"pooled: {out['pooled']}"]; Path(outp).with_suffix(".md").write_text("\n".join(L)); print("\n".join(L))


if __name__ == "__main__": main(sys.argv[1])
