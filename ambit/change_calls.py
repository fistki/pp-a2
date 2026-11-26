#!/usr/bin/env python3
"""AP: cache of change calls (mutating calls by humans or deployment tooling), second resolution.
usage: change_calls.py <out.pkl>   -> sorted list of (epoch seconds, service); no identifiers are stored."""
import calendar, gzip, json, pickle, re, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; RAW = HERE.parent / "data" / "cloudtrail_consolidated.jsonl.gz"; D = HERE.parent / "output" / "sub_nhi_check" / "all_nhi_v2"
DEPLOY = re.compile(r"CodePipeline|CodeBuild|CodeDeploy|CloudFormation", re.I); S = set(f.name[len("events_train_"):-len(".jsonl")] for f in D.glob("events_train_*.jsonl")); out = []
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
        try: t = calendar.timegm(time.strptime((e.get("eventTime") or "")[:19], "%Y-%m-%dT%H:%M:%S"))
        except Exception: continue
        out.append((t, (e.get("eventSource") or "").split(".")[0]))
out.sort(); Path(sys.argv[1]).write_bytes(pickle.dumps(out)); print("change calls", len(out))
