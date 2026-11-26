"""
B step: Extract (action, awsRegion) and (action, resource_service) bigram
sparse matrices for the 26 clean NHIs confirmed in v2 classification.

Single pass over cloudtrail_consolidated.jsonl.

Outputs (data/):
  - bigram_action_region.npz       NHI × (action:region) sparse
  - bigram_action_rsvc.npz         NHI × (action:resource_service) sparse
  - bigram_action_region_index.json
  - bigram_action_rsvc_index.json
"""
from __future__ import annotations

import json
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import sparse

DATA = Path("/path/to/repo/data/cloudtrail_consolidated.jsonl")
OUT = Path("/path/to/repo/data")

V2_RESULTS = Path("/path/to/repo/output/precheck1_v2_clusters.json")


def resolve_principal_key(ui: dict, event_source: str) -> str:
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


def extract_resource_service(event: dict, event_source: str) -> str:
    """Best-effort resource service type (service-level, for global signal).

    Priority:
     1. resources[0].ARN  → arn:aws:<service>:... → service name
     2. eventSource       → <service>.amazonaws.com → service name
    """
    for res in event.get("resources") or []:
        arn = res.get("ARN") or res.get("arn") or ""
        if arn.startswith("arn:"):
            parts = arn.split(":")
            if len(parts) >= 3 and parts[2]:
                return parts[2][:24]
    svc = event_source.replace(".amazonaws.com", "").split(".")[0][:24]
    return svc or "unknown"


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


def extract_resource_instance(event: dict, event_source: str) -> str:
    """Best-effort resource instance identifier (instance-level, for local signal).

    Priority:
     1. resources[0].ARN  → service:resource_id  (e.g. ec2:i-0ef34c29)
     2. requestParameters known fields (bucketName, functionName, ...)
     3. requestParameters direct ARN value
     4. Fallback to service-level (same as extract_resource_service)
    """
    # 1. resources[].ARN
    for res in event.get("resources") or []:
        arn = res.get("ARN") or res.get("arn") or ""
        if arn.startswith("arn:"):
            parts = arn.split(":")
            if len(parts) < 3 or not parts[2]:
                continue
            svc = parts[2]
            # Collect everything after account-id field
            resource_part = ":".join(parts[5:]) if len(parts) >= 6 else ""
            if resource_part:
                return f"{svc}:{resource_part[:48]}"
            return f"{svc}:ARN"

    # 2. requestParameters field mapping
    rp = event.get("requestParameters")
    if rp and isinstance(rp, dict):
        for field, svc in _RP_FIELD_SVC.items():
            val = rp.get(field)
            if isinstance(val, str) and val and not val.startswith("arn:aws"):
                return f"{svc}:{val[:48]}"
        # 3. Direct ARN value in requestParameters
        for val in rp.values():
            if isinstance(val, str) and val.startswith("arn:aws:"):
                parts = val.split(":")
                if len(parts) >= 3 and parts[2]:
                    svc = parts[2]
                    resource_part = ":".join(parts[5:]) if len(parts) >= 6 else ""
                    if resource_part:
                        return f"{svc}:{resource_part[:48]}"

    # 4. Fallback: service-level
    svc = event_source.replace(".amazonaws.com", "").split(".")[0][:24]
    return svc or "unknown"


def main():
    # Load clean NHI whitelist
    v2 = json.loads(V2_RESULTS.read_text())
    nhi_keys = {p["principal_key"] for p in v2["nhi_list"]}
    nhi_order = [p["principal_key"] for p in v2["nhi_list"]]
    nhi_idx_map = {k: i for i, k in enumerate(nhi_order)}
    n_nhi = len(nhi_order)
    print(f"NHI whitelist: {n_nhi} principals")

    # Accumulate bigram counters per NHI
    ar_counters: list[Counter] = [Counter() for _ in range(n_nhi)]  # action:region
    as_counters: list[Counter] = [Counter() for _ in range(n_nhi)]  # action:rsvc  (global)
    ai_counters: list[Counter] = [Counter() for _ in range(n_nhi)]  # action:rinstance (local)
    # Per-month rinstance bigram: {pk: {month: Counter}}
    ai_monthly: dict[str, dict[str, Counter]] = {k: {} for k in nhi_order}

    t0 = time.time()
    lines, matched, log_t = 0, 0, t0
    with open(DATA, encoding="utf-8") as f:
        for line in f:
            lines += 1
            try:
                ev = json.loads(line)
            except Exception:
                continue
            ui = ev.get("userIdentity") or {}
            es = ev.get("eventSource") or ""
            en = ev.get("eventName") or ""
            if not en:
                continue
            pkey = resolve_principal_key(ui, es)
            if pkey not in nhi_keys:
                continue
            matched += 1
            ni = nhi_idx_map[pkey]
            region = ev.get("awsRegion") or "unknown"
            rsvc  = extract_resource_service(ev, es)
            rinst = extract_resource_instance(ev, es)
            ar_counters[ni][f"{en}:{region}"] += 1
            as_counters[ni][f"{en}:{rsvc}"] += 1
            ai_counters[ni][f"{en}:{rinst}"] += 1
            # Monthly temporal tracking (YYYY-MM from eventTime)
            et = ev.get("eventTime") or ""
            month = et[:7] if len(et) >= 7 else "unknown"
            mc = ai_monthly[pkey]
            if month not in mc:
                mc[month] = Counter()
            mc[month][f"{en}:{rinst}"] += 1
            if lines % 500_000 == 0 and time.time() - log_t > 4:
                rate = lines / max(time.time() - t0, 1e-3)
                print(f"[{time.strftime('%H:%M:%S')}] "
                      f"lines={lines:,}  matched={matched:,}  "
                      f"rate={rate:,.0f}/s", flush=True)
                log_t = time.time()

    elapsed = time.time() - t0
    print(f"[{time.strftime('%H:%M:%S')}] DONE  "
          f"lines={lines:,}  matched={matched:,}  elapsed={elapsed:.1f}s")

    def build_sparse(counters: list[Counter], label: str):
        # Build vocabulary
        vocab: dict[str, int] = {}
        for c in counters:
            for k in c:
                if k not in vocab:
                    vocab[k] = len(vocab)
        rows, cols, vals = [], [], []
        for ni, c in enumerate(counters):
            for k, v in c.items():
                rows.append(ni)
                cols.append(vocab[k])
                vals.append(v)
        M = sparse.csr_matrix(
            (np.asarray(vals, np.int64),
             (np.asarray(rows, np.int64), np.asarray(cols, np.int64))),
            shape=(n_nhi, len(vocab)),
        )
        npz_path = OUT / f"bigram_{label}.npz"
        idx_path = OUT / f"bigram_{label}_index.json"
        sparse.save_npz(npz_path, M)
        idx_path.write_text(json.dumps(vocab, indent=0))
        print(f"  {label}: matrix={M.shape}  vocab={len(vocab)}  nnz={M.nnz}")
        return M, vocab

    print("\nBuilding sparse matrices …")
    M_ar, ar_idx = build_sparse(ar_counters, "action_region")
    M_as, as_idx = build_sparse(as_counters, "action_rsvc")       # global
    M_ai, ai_idx = build_sparse(ai_counters, "action_rinstance")  # local
    print(f"Done. Output: {OUT}")

    # Save per-month rinstance bigram: {pk: {month: {key: count}}}
    monthly_out = {
        pk: {month: dict(counter) for month, counter in mc.items()}
        for pk, mc in ai_monthly.items()
    }
    monthly_path = OUT / "bigram_action_rinstance_monthly.json"
    monthly_path.write_text(json.dumps(monthly_out))
    months_seen = sorted({m for mc in monthly_out.values() for m in mc})
    print(f"  monthly rinstance bigram: {len(monthly_out)} NHIs  "
          f"months={months_seen[0]}..{months_seen[-1]}  → {monthly_path.name}")

    # Summary: how many rinstance entries are service-level fallbacks?
    n_inst_total = sum(sum(c.values()) for c in ai_counters)
    n_inst_svc_only = 0
    for c in ai_counters:
        for key, cnt in c.items():
            parts = key.rsplit(":", 1)
            if len(parts) == 2:
                # If the resource part doesn't contain '/' or ':' or '-'
                # it's likely a service-level fallback (e.g. "ec2", "s3", "iam")
                rpart = parts[1]
                if len(rpart) <= 24 and "/" not in rpart and ":" not in rpart and "-" not in rpart:
                    n_inst_svc_only += cnt
    print(f"\n  rinstance coverage: {(n_inst_total - n_inst_svc_only)/max(n_inst_total,1):.1%} "
          f"events have instance-level id "
          f"({n_inst_total - n_inst_svc_only:,} / {n_inst_total:,})")


if __name__ == "__main__":
    main()
