"""
Extract TEST-period CloudTrail events for the target NHIs in TARGET_NHIS,
using test_months from per_nhi_splits.json.
"""
import json
import re
from pathlib import Path
from collections import defaultdict

ROOT = Path("/path/to/repo")
RAW = ROOT / "data" / "cloudtrail_consolidated.jsonl"
SPLITS = ROOT / "data" / "per_nhi_splits.json"
OUT_DIR = ROOT / "output" / "sub_nhi_check"
OUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET_NHIS = [
    "arn:aws:iam::000000000524:role/app-platform-role",
    "arn:aws:iam::000000000524:role/aws-service-role/autoscaling.amazonaws.com/service-role-autoscaling",
]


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
        ib = ui.get("invokedBy") or event_source or "unknown"
        return f"service:{ib}"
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
    """Canonical extractor — matches src/precheck/extract_bigrams.py."""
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


def main():
    splits = json.loads(SPLITS.read_text())["splits"]
    test_months_by_nhi = {pk: set(splits[pk]["test_months"]) for pk in TARGET_NHIS if pk in splits}
    print("Test months per NHI:")
    for pk, tm in test_months_by_nhi.items():
        print(f"  {pk.split('/')[-1]}: {sorted(tm)}")

    events_by_nhi = defaultdict(list)
    n_seen = n_kept = 0
    with RAW.open() as f:
        for line in f:
            n_seen += 1
            if n_seen % 1_000_000 == 0:
                print(f"  scanned {n_seen:,}, kept {n_kept:,}")
            try:
                ev = json.loads(line)
            except Exception:
                continue
            ui = ev.get("userIdentity") or {}
            es = ev.get("eventSource") or ""
            pk = resolve_principal_key(ui, es)
            if pk not in test_months_by_nhi:
                continue
            t = ev.get("eventTime")
            if not t:
                continue
            month = t[:7]
            if month not in test_months_by_nhi[pk]:
                continue
            events_by_nhi[pk].append({
                "t": t, "a": ev.get("eventName") or "",
                "s": es, "r": get_rinstance(ev),
                "e": ev.get("errorCode") or "",
            })
            n_kept += 1

    print(f"Total scanned: {n_seen:,}, test events kept: {n_kept:,}")
    for pk in TARGET_NHIS:
        evs = events_by_nhi.get(pk, [])
        evs.sort(key=lambda x: x["t"])
        short = pk.split("/")[-1]
        out = OUT_DIR / f"events_test_{short}.jsonl"
        with out.open("w") as f:
            for r in evs:
                f.write(json.dumps(r) + "\n")
        print(f"  {short}: {len(evs):,} test events")


if __name__ == "__main__":
    main()
