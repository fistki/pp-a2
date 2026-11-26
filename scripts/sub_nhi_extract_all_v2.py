"""
v2 single-pass extraction preserving requestParameters payload (depth-1 flattened).

Output:
    output/sub_nhi_check/all_nhi_v2/events_{train,test}_<short>.jsonl
    output/sub_nhi_check/all_nhi_v2/summary.json

Record schema:
    {t, a, s, r, e, rp}
        rp is the depth-1-flattened requestParameters dict.
        Nested dicts at depth=1 have child keys merged with "<parent>.<child>".
        Lists / scalars at any depth stay as the value type.
        Empty / null / non-dict requestParameters become {} (or {"__root__": ...}).

Backward-compat note: legacy schema (5 fields without "rp") is in the sibling
all_nhi/ dir.
"""
import json
from pathlib import Path
from collections import defaultdict

ROOT = Path("/path/to/repo")
RAW = ROOT / "data" / "cloudtrail_consolidated.jsonl"
SPLITS = ROOT / "data" / "per_nhi_splits.json"
OUT_DIR = ROOT / "output" / "sub_nhi_check" / "all_nhi_v2"
OUT_DIR.mkdir(parents=True, exist_ok=True)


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


def main():
    splits = json.loads(SPLITS.read_text())["splits"]
    normal = [pk for pk, v in splits.items() if v["status"] == "normal"]
    print(f"Targets (normal): {len(normal)}")
    pk_train_months = {pk: set(splits[pk]["train_months"]) for pk in normal}
    pk_test_months  = {pk: set(splits[pk]["test_months"])  for pk in normal}
    pk_set = set(normal)

    train_buf = defaultdict(list)
    test_buf  = defaultdict(list)
    n_seen = 0
    n_train = 0
    n_test = 0
    rp_train_nonempty = 0

    with RAW.open() as f:
        for line in f:
            n_seen += 1
            if n_seen % 1_000_000 == 0:
                print(f"  scanned {n_seen:>10,}  train_kept={n_train:>9,}  "
                      f"test_kept={n_test:>8,}  rp_train_ne={rp_train_nonempty:>9,}",
                      flush=True)
            try:
                ev = json.loads(line)
            except Exception:
                continue
            ui = ev.get("userIdentity") or {}
            es = ev.get("eventSource") or ""
            pk = resolve_principal_key(ui, es)
            if pk not in pk_set:
                continue
            t = ev.get("eventTime")
            if not t:
                continue
            month = t[:7]
            in_train = month in pk_train_months[pk]
            in_test  = month in pk_test_months[pk]
            if not (in_train or in_test):
                continue
            rp_flat = flatten_rp(ev.get("requestParameters"))
            rec = {
                "t": t, "a": ev.get("eventName") or "",
                "s": es, "r": get_rinstance(ev),
                "e": ev.get("errorCode") or "",
                "rp": rp_flat,
            }
            if in_train:
                train_buf[pk].append(rec)
                n_train += 1
                if rp_flat:
                    rp_train_nonempty += 1
            elif in_test:
                test_buf[pk].append(rec)
                n_test += 1

    print(f"\nTotal scanned: {n_seen:,}")
    print(f"Train kept   : {n_train:,}  "
          f"(rp non-empty: {rp_train_nonempty:,} = "
          f"{100*rp_train_nonempty/max(n_train,1):.1f}%)")
    print(f"Test  kept   : {n_test:,}\n")

    summary = []
    for pk in normal:
        short = safe_short(pk)
        tr = train_buf[pk]; tr.sort(key=lambda x: x["t"])
        te = test_buf[pk];  te.sort(key=lambda x: x["t"])
        (OUT_DIR / f"events_train_{short}.jsonl").write_text(
            "\n".join(json.dumps(r) for r in tr) + ("\n" if tr else ""))
        (OUT_DIR / f"events_test_{short}.jsonl").write_text(
            "\n".join(json.dumps(r) for r in te) + ("\n" if te else ""))
        n_act_tr = len(set(r["a"] for r in tr))
        n_rp_tr  = sum(1 for r in tr if r["rp"])
        summary.append({
            "pk": pk, "short": short,
            "n_train": len(tr), "n_test": len(te),
            "n_actions_train": n_act_tr,
            "n_train_with_rp": n_rp_tr,
        })
        print(f"  {short:50s}  tr={len(tr):>10,}  te={len(te):>10,}  "
              f"acts={n_act_tr:>4}  rp_tr={n_rp_tr:>10,}")

    (OUT_DIR / "summary.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
