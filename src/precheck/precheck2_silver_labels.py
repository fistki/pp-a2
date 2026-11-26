"""
Pre-check 2: Silver label extraction feasibility.

Question: Can we create labeled anomalous NHI behavior from available data?

Three candidate sources:
  A) flaws.cloud CTF — known attack sequences (Level5/Level6 documented challenges)
  B) Our CloudTrail — AccessDenied anomaly concentration per NHI, GuardDuty event presence
  C) Cross-NHI cohort deviation — NHIs whose action vector is distant from their own cluster centroid

Output: output/precheck2_silver_labels.json
"""
from __future__ import annotations

import json
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import sparse
from sklearn.cluster import AgglomerativeClustering
from sklearn.preprocessing import normalize as l2_normalize

DATA = Path("/path/to/repo/data")
OUT  = Path("/path/to/repo/output")

# ── A: flaws.cloud attack pattern analysis ──────────────────────────────────

# Known CTF attack API signatures (from public flaws.cloud writeups)
IAM_RECON_ACTIONS = {
    "ListPolicies", "GetPolicy", "GetPolicyVersion", "ListPolicyVersions",
    "ListAttachedUserPolicies", "ListAttachedRolePolicies",
    "ListEntitiesForPolicy", "ListRolePolicies", "GetRolePolicy",
    "GenerateCredentialReport", "GetCredentialReport",
    "ListUsers", "ListRoles", "ListGroups",
}
DATA_EXFIL_RECON = {
    "DescribeSnapshotAttribute", "GetSnapshotBlock", "ListSnapshotBlocks",
    "GetBucketPolicy", "GetBucketAcl", "GetObjectAcl",
    "DescribeDBSnapshotAttributes",
}
PRIVESC_ACTIONS = {
    "CreatePolicyVersion", "SetDefaultPolicyVersion",
    "AttachUserPolicy", "AttachRolePolicy",
    "PutUserPolicy", "PutRolePolicy",
    "CreateLoginProfile", "UpdateLoginProfile",
    "CreateAccessKey", "UpdateAccessKey",
    "PassRole",
}
RECON_GENERAL = {
    "GetCallerIdentity", "ListBuckets", "DescribeInstances",
    "ListFunctions202224", "GetStages", "DescribeLoadBalancers",
    "ListDistributions",
}


def score_attack_pattern(top_actions_list: list[tuple[str, int]]) -> dict:
    actions = {a for a, _ in top_actions_list}
    counts = dict(top_actions_list)
    iam_recon   = actions & IAM_RECON_ACTIONS
    data_exfil  = actions & DATA_EXFIL_RECON
    privesc     = actions & PRIVESC_ACTIONS
    recon       = actions & RECON_GENERAL

    score = len(iam_recon) * 3 + len(data_exfil) * 4 + len(privesc) * 5 + len(recon) * 1
    return {
        "attack_score": score,
        "iam_recon":  sorted(iam_recon),
        "data_exfil": sorted(data_exfil),
        "privesc":    sorted(privesc),
        "recon":      sorted(recon),
    }


def analyze_flaws():
    print("=== A: flaws.cloud silver label candidates ===\n")
    principals = [json.loads(l) for l in open(DATA / "flaws_principals.jsonl")]
    results = []
    for p in principals:
        pat = score_attack_pattern(p["top_actions"])
        if pat["attack_score"] > 0:
            results.append({
                "principal": p["role_name"] or p["principal_key"].split("/")[-1],
                "kind": p["kind"],
                "n_events": p["n_events"],
                "active_days": p["active_days"],
                **pat,
            })
    results.sort(key=lambda x: -x["attack_score"])
    for r in results:
        print(f"  [{r['attack_score']:>3d}] {r['principal']:30s} ({r['kind']}, {r['n_events']:,}ev)")
        if r["privesc"]:   print(f"        PRIVESC:    {r['privesc']}")
        if r["data_exfil"]:print(f"        DATA_EXFIL: {r['data_exfil']}")
        if r["iam_recon"]: print(f"        IAM_RECON:  {r['iam_recon'][:5]}")
        if r["recon"]:     print(f"        RECON:      {r['recon'][:5]}")
    print()
    return results


# ── B: our CloudTrail — per-NHI AccessDenied + error concentration ───────────

def analyze_access_denied():
    print("=== B: ueba4 CloudTrail — per-NHI AccessDenied / error analysis ===\n")
    v2 = json.loads((OUT / "precheck1_v2_clusters.json").read_text())
    nhi_keys = {p["principal_key"] for p in v2["nhi_list"]}

    def resolve_key(ui, es):
        t = ui.get("type","")
        if t == "AssumedRole":
            sc = ui.get("sessionContext") or {}
            si = sc.get("sessionIssuer") or {}
            return si.get("arn") or ui.get("arn") or ""
        if t == "IAMUser":
            return ui.get("arn") or ""
        return ""

    # per-NHI: total events, errors, AccessDenied, GuardDuty presence
    nhi_total   = defaultdict(int)
    nhi_denied  = defaultdict(int)
    nhi_errors  = defaultdict(int)
    nhi_denied_actions = defaultdict(Counter)
    guadduty_events = []
    sechub_events   = []

    t0 = time.time()
    lines = 0
    for line in open(DATA / "cloudtrail_consolidated.jsonl"):
        lines += 1
        try:
            e = json.loads(line)
        except:
            continue
        es = e.get("eventSource","")
        if "guardduty" in es:
            guadduty_events.append(e.get("eventName",""))
        if "securityhub" in es:
            sechub_events.append(e.get("eventName",""))

        ui = e.get("userIdentity") or {}
        pkey = resolve_key(ui, es)
        if pkey not in nhi_keys:
            continue

        nhi_total[pkey] += 1
        ec = e.get("errorCode","")
        if ec:
            nhi_errors[pkey] += 1
            if ec == "AccessDenied":
                nhi_denied[pkey] += 1
                nhi_denied_actions[pkey][e.get("eventName","")] += 1

    elapsed = time.time() - t0
    print(f"  Scanned {lines:,} lines in {elapsed:.1f}s")
    print(f"  GuardDuty event types seen: {Counter(guadduty_events).most_common(10)}")
    print(f"  SecurityHub event types seen: {Counter(sechub_events).most_common(10)}")
    print()

    # NHIs ranked by AccessDenied rate
    rows = []
    for p in v2["nhi_list"]:
        pk = p["principal_key"]
        tot = nhi_total[pk] or 1
        denied = nhi_denied[pk]
        errors = nhi_errors[pk]
        rows.append({
            "principal": p["role_name"] or pk.split("/")[-1],
            "n_events": tot,
            "n_errors": errors,
            "n_denied": denied,
            "denied_rate": denied / tot,
            "error_rate":  errors / tot,
            "top_denied_actions": nhi_denied_actions[pk].most_common(5),
        })
    rows.sort(key=lambda x: -x["denied_rate"])
    print(f"  {'principal':35s} {'events':>8s} {'denied':>7s} {'rate':>7s}  top denied actions")
    for r in rows[:15]:
        da = ", ".join(f"{a}({n})" for a, n in r["top_denied_actions"][:3])
        print(f"  {r['principal']:35s} {r['n_events']:>8,} {r['n_denied']:>7,} {r['denied_rate']:>6.1%}  {da}")
    print()

    return rows, {"guardduty": Counter(guadduty_events).most_common(20),
                  "securityhub": Counter(sechub_events).most_common(20)}


# ── C: cohort deviation — NHIs far from cluster centroid (R3 space) ──────────

def analyze_cohort_deviation():
    print("=== C: cohort deviation in R3 space (within-cluster outliers) ===\n")
    v2 = json.loads((OUT / "precheck1_v2_clusters.json").read_text())
    nhi_list = v2["nhi_list"]
    M_full = sparse.load_npz(DATA / "action_matrix.npz")
    pidx   = json.loads((DATA / "principal_index.json").read_text())
    aidx   = json.loads((DATA / "action_index.json").read_text())
    inv_action = {i: a for a, i in aidx.items()}

    nhi_rows = [pidx[p["principal_key"]] for p in nhi_list]
    M = M_full[nhi_rows]
    col_used = np.asarray((M > 0).sum(axis=0)).ravel() > 0
    M = M[:, col_used]

    # R3
    n = M.shape[0]
    Mc = M.astype(float).copy()
    Mc.data = np.log1p(Mc.data)
    df = np.asarray((M > 0).sum(axis=0)).ravel().astype(float)
    idf = np.log((1.0 + n) / (1.0 + df)) + 1.0
    Mc = Mc.multiply(idf)
    X = np.asarray(l2_normalize(Mc, norm="l2", axis=1).todense())

    # Use best k (spectral gave 2, R4 gave 4 — use 4 for finer structure)
    k = 4
    lbl = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(X)

    results = []
    for c in range(k):
        members = np.where(np.asarray(lbl) == c)[0]
        if len(members) < 2:
            continue
        centroid = X[members].mean(axis=0)
        dists = np.linalg.norm(X[members] - centroid, axis=1)
        for i, dist in zip(members, dists):
            p = nhi_list[i]
            results.append({
                "principal": p["role_name"] or p["principal_key"].split("/")[-1],
                "cluster": int(c),
                "dist_to_centroid": float(dist),
                "n_events": p["n_events"],
                "active_days": p["active_days"],
            })

    results.sort(key=lambda x: -x["dist_to_centroid"])
    print(f"  {'principal':35s} {'cluster':>7s} {'dist':>8s}  {'events':>8s}")
    for r in results[:15]:
        print(f"  {r['principal']:35s} {r['cluster']:>7d} {r['dist_to_centroid']:>8.4f}  {r['n_events']:>8,}")
    print()
    return results


def main():
    flaws_labels   = analyze_flaws()
    denied_rows, gd_info = analyze_access_denied()
    deviation_rows = analyze_cohort_deviation()

    # ── Summary: silver label feasibility ──
    print("=== Pre-check 2 Summary: silver label feasibility ===\n")

    high_score = [r for r in flaws_labels if r["attack_score"] >= 5]
    high_denied = [r for r in denied_rows if r["denied_rate"] > 0.01 and r["n_denied"] > 5]
    high_dev    = [r for r in deviation_rows if r["dist_to_centroid"] > 0.5]

    print(f"  A) flaws.cloud attack candidates (score>=5):  {len(high_score)} principals")
    for r in high_score:
        print(f"     {r['principal']:30s}  score={r['attack_score']}  "
              f"privesc={bool(r['privesc'])}  exfil={bool(r['data_exfil'])}")

    print(f"\n  B) ueba4 AccessDenied outliers (rate>1%, n>5):  {len(high_denied)} NHIs")
    for r in high_denied:
        print(f"     {r['principal']:30s}  denied_rate={r['denied_rate']:.1%}  n={r['n_denied']}")

    print(f"\n  C) R3 cohort outliers (dist>0.5):  {len(high_dev)} NHIs")
    for r in high_dev:
        print(f"     {r['principal']:30s}  cluster={r['cluster']}  dist={r['dist_to_centroid']:.4f}")

    has_flaws   = len(high_score) >= 2
    has_denied  = len(high_denied) >= 1
    has_cohort  = len(high_dev) >= 1

    print(f"""
Verdict:
  A) flaws.cloud CTF silver labels: {'✓ USABLE' if has_flaws else '✗ insufficient'}
     → {len(high_score)} principals with documented attack action patterns
     → IAM recon + data exfil sequences are present and labeled

  B) AccessDenied anomaly labels (ueba4): {'✓ candidates exist' if has_denied else '✗ none'}
     → Useful as weak negative-to-positive transition signal

  C) Cohort deviation labels: {'✓ outliers exist' if has_cohort else '✗ none'}
     → Within-cluster outliers can serve as unsupervised anomaly proxies

Overall feasibility: {'HIGH' if has_flaws else 'MEDIUM' if (has_denied or has_cohort) else 'LOW'}
Strategy: Use flaws.cloud CTF sequences as positive labels + cohort deviation as unsupervised signal.
""")

    result = {
        "flaws_attack_candidates": flaws_labels,
        "ueba4_access_denied": denied_rows,
        "ueba4_guardduty_events": gd_info["guardduty"],
        "ueba4_securityhub_events": gd_info["securityhub"],
        "cohort_deviation": deviation_rows,
    }
    (OUT / "precheck2_silver_labels.json").write_text(
        json.dumps(result, indent=2, default=str))
    print(f"artifacts: {OUT / 'precheck2_silver_labels.json'}")


if __name__ == "__main__":
    main()
