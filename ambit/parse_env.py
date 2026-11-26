"""Parse a public CloudTrail corpus into per-principal normalized event streams.

Environments:
  csgad : CS-GAD release (Marbel et al.), one JSON {"Records": [...]}, 107,116 events
          (github.com/yanir75/GNN-AnomalyDetection, Datasets/attack.json, LFS sha256 2d24a526...)
  flaws : flaws.cloud full release (Summit Route, 2020-10), 20 gz files of {"Records": [...]}

Normalized record = the schema of the paper's extractor (scripts/sub_nhi_extract_all_v2.py):
  {t, a, s, r, e, rp}; resolve_principal_key / get_rinstance / flatten_rp are copied verbatim
  from that extractor (no project import), so identifiers are built exactly as in the paper.

Also emits a CloudTrail-derived trust inventory: for every role ARN, the set of AWS services
observed calling sts:AssumeRole on it (userIdentity.type == AWSService, invokedBy) - the raw
AssumeRole inventory, a stand-in for trust policies.

Run with the interpreter in isolated mode (untrusted input):
  .venv/bin/python -I parse_env.py --env csgad --src data/csgad_dl/attack.json --out data/norm_csgad
  .venv/bin/python -I parse_env.py --env flaws --src data/flaws_raw/flaws_cloudtrail_logs --out data/norm_flaws
"""
import argparse, collections, gzip, json
from pathlib import Path


# ---- verbatim copies from scripts/sub_nhi_extract_all_v2.py --------------------------
def resolve_principal_key(ui, event_source):
    t = ui.get("type", "Unknown") or "Unknown"
    if t == "AssumedRole":
        sc = ui.get("sessionContext") or {}
        si = sc.get("sessionIssuer") or {}
        return si.get("arn") or ui.get("arn") or "AssumedRole:unknown"
    if t == "IAMUser":
        return ui.get("arn") or "IAMUser:unknown"
    if t == "Root":
        return ui.get("arn") or f"Root:{ui.get('accountId','')}"
    if t == "AWSService":
        return f"service:{ui.get('invokedBy') or event_source or 'unknown'}"
    return ui.get("arn") or f"{t}:{ui.get('principalId','')}"


_RP_FIELD_SVC = {
    "bucketName": "s3", "s3BucketName": "s3",
    "instanceId": "ec2", "vpcId": "ec2", "subnetId": "ec2",
    "functionName": "lambda",
    "tableName": "dynamodb",
    "roleName": "iam", "userName": "iam", "policyName": "iam", "groupName": "iam",
    "keyId": "kms",
    "logGroupName": "logs",
    "clusterName": "eks",
    "secretId": "secretsmanager",
    "dBInstanceIdentifier": "rds",
    "repositoryName": "ecr",
}


def get_rinstance(ev):
    es = ev.get("eventSource") or ""
    for res in ev.get("resources") or []:
        arn = res.get("ARN") or res.get("arn") or ""
        if arn.startswith("arn:"):
            parts = arn.split(":")
            if len(parts) < 3 or not parts[2]:
                continue
            svc = parts[2]
            resource_part = ":".join(parts[5:]) if len(parts) >= 6 else ""
            if resource_part:
                return f"{svc}:{resource_part[:48]}"
            return f"{svc}:ARN"
    rp = ev.get("requestParameters")
    if rp and isinstance(rp, dict):
        for field, svc in _RP_FIELD_SVC.items():
            val = rp.get(field)
            if isinstance(val, str) and val and not val.startswith("arn:aws"):
                return f"{svc}:{val[:48]}"
        for val in rp.values():
            if isinstance(val, str) and val.startswith("arn:aws:"):
                parts = val.split(":")
                if len(parts) >= 3 and parts[2]:
                    svc = parts[2]
                    resource_part = ":".join(parts[5:]) if len(parts) >= 6 else ""
                    if resource_part:
                        return f"{svc}:{resource_part[:48]}"
    svc = es.replace(".amazonaws.com", "").split(".")[0][:24]
    return svc or "unknown"


def safe_short(pk):
    return pk.split("/")[-1].replace(":", "_").replace("@", "_")


def flatten_rp(rp):
    if rp is None:
        return {}
    if not isinstance(rp, dict):
        return {"__root__": rp}
    out = {}
    for k, v in rp.items():
        if isinstance(v, dict) and v:
            for ck, cv in v.items():
                out[f"{k}.{ck}"] = cv
        else:
            out[k] = v
    return out
# ---------------------------------------------------------------------------------------


def iter_records(env, src):
    src = Path(src)
    if env == "csgad":
        yield from json.loads(src.read_text(encoding="utf-8"))["Records"]
    else:
        for f in sorted(src.glob("*.json.gz")):
            with gzip.open(f, "rt", encoding="utf-8") as fh:
                yield from json.load(fh)["Records"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", choices=["csgad", "flaws"], required=True)
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=False)   # never overwrite
    buf = collections.defaultdict(list)
    meta = collections.defaultdict(lambda: {"type": collections.Counter(), "ua": collections.Counter(),
                                            "console": 0})
    trust = collections.defaultdict(collections.Counter)   # role arn -> {service: n}
    n = 0
    for ev in iter_records(a.env, a.src):
        n += 1
        ui = ev.get("userIdentity") or {}
        es = ev.get("eventSource") or ""
        t = ev.get("eventTime")
        if not t:
            continue
        pk = resolve_principal_key(ui, es)
        name = ev.get("eventName") or ""
        if name == "AssumeRole" and (ui.get("type") == "AWSService"):
            rp = ev.get("requestParameters") or {}
            ra = rp.get("roleArn") if isinstance(rp, dict) else None
            if isinstance(ra, str):
                trust[ra][ui.get("invokedBy") or "?"] += 1
        buf[pk].append({"t": t, "a": name, "s": es, "r": get_rinstance(ev),
                        "e": ev.get("errorCode") or "", "rp": flatten_rp(ev.get("requestParameters"))})
        m = meta[pk]; m["type"][ui.get("type") or "?"] += 1
        m["ua"][(ev.get("userAgent") or "")[:60]] += 1
        if ui.get("sessionContext", {}).get("attributes", {}).get("mfaAuthenticated") is not None and \
                (ev.get("userAgent") or "").startswith(("console", "signin", "Mozilla")):
            m["console"] += 1
    inv = {}
    shorts = collections.Counter()
    for pk, evs in buf.items():
        evs.sort(key=lambda e: e["t"])
        s = safe_short(pk); shorts[s] += 1
        if shorts[s] > 1:
            s = f"{s}__{shorts[s]}"
        with (out / f"events_{s}.jsonl").open("w") as fh:
            for e in evs:
                fh.write(json.dumps(e) + "\n")
        m = meta[pk]
        inv[s] = {"pk": pk, "n": len(evs), "first": evs[0]["t"], "last": evs[-1]["t"],
                  "n_days": len({e["t"][:10] for e in evs}), "n_actions": len({e["a"] for e in evs}),
                  "n_err": sum(1 for e in evs if e["e"]), "type": m["type"].most_common(1)[0][0],
                  "top_ua": m["ua"].most_common(3), "browser_or_console_events": m["console"],
                  "trust_services": dict(trust.get(pk, {}))}
    (out / "inventory.json").write_text(json.dumps({"env": a.env, "src": str(a.src), "n_records": n,
                                                    "principals": inv,
                                                    "assumerole_by_service": {k: dict(v) for k, v in trust.items()}},
                                                   indent=1))
    print(f"{a.env}: {n} records, {len(inv)} principals -> {out}")


if __name__ == "__main__":
    main()
