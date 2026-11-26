"""
Pre-check 3: IAM policy analysis for NHI roles.

Goals:
  1. Map each CloudTrail NHI → attached policies → allowed action set
  2. Permission vs behavior gap (granted but never used)
  3. Privilege escalation risk flags (PassRole, Create/AttachPolicy, etc.)
  4. Cross-check AccessDenied from CloudTrail vs policy gaps
  5. Cluster cohort → policy similarity (§4 validation: same IaC origin → same permissions?)

Output: output/precheck3_iam.json
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path("/path/to/repo/data")
OUT  = Path("/path/to/repo/output")

# Privilege escalation action patterns
PRIVESC_PATTERNS = [
    "iam:PassRole",
    "iam:CreatePolicyVersion", "iam:SetDefaultPolicyVersion",
    "iam:AttachUserPolicy", "iam:AttachRolePolicy", "iam:AttachGroupPolicy",
    "iam:PutUserPolicy", "iam:PutRolePolicy", "iam:PutGroupPolicy",
    "iam:CreateLoginProfile", "iam:UpdateLoginProfile",
    "iam:CreateAccessKey",
    "sts:AssumeRole",
    "iam:UpdateAssumeRolePolicy",
    "ec2:RunInstances",  # can be used to launch privileged instances
    "lambda:CreateFunction", "lambda:InvokeFunction",  # code execution
    "cloudformation:CreateStack",  # can provision arbitrary resources
]

def expand_action(action: str, all_actions: set[str]) -> set[str]:
    """Expand wildcard action like 's3:*' or '*' to matching actions."""
    if action == "*":
        return all_actions.copy()
    if action.endswith(":*"):
        svc = action[:-2].lower()
        return {a for a in all_actions if a.lower().startswith(svc + ":")}
    if "*" in action or "?" in action:
        pattern = re.compile(
            "^" + re.escape(action).replace(r"\*", ".*").replace(r"\?", ".") + "$",
            re.IGNORECASE,
        )
        return {a for a in all_actions if pattern.match(a)}
    return {action}


def collect_inline_statements(policy_doc: dict) -> list[dict]:
    stmts = policy_doc.get("Statement") or []
    if isinstance(stmts, dict):
        stmts = [stmts]
    return stmts


def get_allowed_actions(role: dict, managed_policies: dict[str, dict],
                         all_actions: set[str]) -> tuple[set[str], set[str]]:
    """Return (allowed_actions, denied_actions) for a role."""
    allowed, denied = set(), set()

    def process_statements(stmts):
        for stmt in stmts:
            effect = stmt.get("Effect", "Allow")
            actions = stmt.get("Action") or []
            if isinstance(actions, str):
                actions = [actions]
            expanded = set()
            for a in actions:
                expanded |= expand_action(a, all_actions)
            if effect == "Allow":
                allowed.update(expanded)
            else:
                denied.update(expanded)

    # Inline policies on the role
    for ip in role.get("RolePolicyList") or []:
        doc = ip.get("PolicyDocument") or {}
        process_statements(collect_inline_statements(doc))

    # Attached managed policies
    for amp in role.get("AttachedManagedPolicies") or []:
        parn = amp.get("PolicyArn","")
        pdoc = managed_policies.get(parn, {})
        process_statements(collect_inline_statements(pdoc))

    return allowed - denied, denied


def main():
    iam = json.load(open(DATA / "iam_auth_details.json"))
    v2  = json.loads((OUT / "precheck1_v2_clusters.json").read_text())
    pc2 = json.loads((OUT / "precheck2_silver_labels.json").read_text())

    # Build managed policy ARN → default version document
    managed_policies: dict[str, dict] = {}
    for pol in iam.get("Policies") or []:
        arn = pol.get("Arn","")
        versions = pol.get("PolicyVersionList") or []
        for v in versions:
            if v.get("IsDefaultVersion"):
                managed_policies[arn] = v.get("PolicyDocument") or {}
                break

    # All actions seen in our CloudTrail (union of known actions)
    action_index = json.loads((DATA / "action_index.json").read_text())
    all_actions = set(action_index.keys())

    # Build role name → role detail
    role_by_name: dict[str, dict] = {r["RoleName"]: r for r in iam.get("RoleDetailList") or []}

    # NHI list from pre-check 1
    nhi_list = v2["nhi_list"]

    # AccessDenied counts from pre-check 2
    denied_map: dict[str, dict] = {}
    for row in pc2.get("ueba4_access_denied") or []:
        denied_map[row["principal"]] = row

    # R3 cluster assignment (k=4 from R4)
    # Re-derive from precheck1 R4 signatures
    r4_sig = (v2.get("representations",{})
                .get("R4_R3_plus_meta",{})
                .get("signatures_at_eigengap_k",{})
                .get("clusters",{}))
    member_to_cluster: dict[str, int] = {}
    for cid, c in r4_sig.items():
        for m in c.get("members") or []:
            member_to_cluster[m] = int(cid)

    print(f"{'Role':40s} {'cluster':>7} {'allowed':>7} {'used':>6} {'unused%':>8} {'privesc':>7} {'denied':>7}")
    print("-" * 95)

    results = []
    for p in nhi_list:
        rname = p["role_name"] or ""
        role  = role_by_name.get(rname)
        if role is None:
            # Try suffix match (service-linked roles have path prefixes)
            matches = [r for n, r in role_by_name.items() if n == rname]
            role = matches[0] if matches else None

        cluster = member_to_cluster.get(rname, -1)

        if role is None:
            results.append({
                "principal": rname,
                "cluster": cluster,
                "n_events": p["n_events"],
                "iam_found": False,
            })
            print(f"  {rname:38s} {cluster:>7}  [IAM record not found]")
            continue

        allowed, _denied_set = get_allowed_actions(role, managed_policies, all_actions)

        # Actions actually used (from CloudTrail)
        # top_actions gives (action, count) — we need full action set
        # Use action_index + nhi action row from action_matrix
        used_actions = {a for a, _ in (p.get("top_actions_full") or [])}

        # Privesc flags
        privesc_granted = [a for a in PRIVESC_PATTERNS if a in allowed or
                           any(expand_action(x, all_actions) & {a} for x in allowed)]
        has_privesc = len(privesc_granted) > 0

        # Attached policy names
        policy_names = [amp["PolicyName"] for amp in (role.get("AttachedManagedPolicies") or [])]
        inline_names  = [ip["PolicyName"] for ip in (role.get("RolePolicyList") or [])]

        # AccessDenied info
        denied_info = denied_map.get(rname, {})
        n_denied = denied_info.get("n_denied", 0)

        # Permission gap
        n_allowed = len(allowed)
        # We don't have per-role full action usage, use n_distinct_actions as proxy
        n_used_proxy = p.get("n_distinct_actions", len(p.get("top_actions", [])))
        unused_pct = max(0.0, 1.0 - n_used_proxy / max(n_allowed, 1)) * 100 if n_allowed > 0 else float("nan")

        results.append({
            "principal": rname,
            "cluster": cluster,
            "n_events": p["n_events"],
            "iam_found": True,
            "n_allowed_actions": n_allowed,
            "n_used_proxy": n_used_proxy,
            "unused_pct": round(unused_pct, 1),
            "has_privesc": has_privesc,
            "privesc_grants": privesc_granted[:10],
            "n_denied": n_denied,
            "attached_policies": policy_names,
            "inline_policies": inline_names,
            "has_administrator_access": "AdministratorAccess" in policy_names or
                                        any("AdministratorAccess" in p for p in policy_names),
        })

        flag = "✓PRIVESC" if has_privesc else "       "
        print(f"  {rname:38s} {cluster:>7} {n_allowed:>7} {n_used_proxy:>6} {unused_pct:>7.0f}%  {flag} {n_denied:>7,}")

    # ── Cluster cohort policy similarity ──────────────────────────────────────
    print("\n=== Policy cohort similarity by R4 cluster ===\n")
    cluster_policies: dict[int, list[set[str]]] = defaultdict(list)
    for r in results:
        if r.get("iam_found") and r["cluster"] >= 0:
            cluster_policies[r["cluster"]].append(set(r["attached_policies"] + r["inline_policies"]))

    cohort_sim = {}
    for c, policy_sets in sorted(cluster_policies.items()):
        if len(policy_sets) < 2:
            cohort_sim[c] = {"n": len(policy_sets), "note": "too few"}
            continue
        # Pairwise Jaccard similarity
        pairs, total_sim = 0, 0.0
        for i in range(len(policy_sets)):
            for j in range(i+1, len(policy_sets)):
                inter = len(policy_sets[i] & policy_sets[j])
                union = len(policy_sets[i] | policy_sets[j])
                total_sim += inter / union if union > 0 else 0
                pairs += 1
        avg_sim = total_sim / pairs if pairs > 0 else 0
        # Shared policies across ALL in cluster
        common = set.intersection(*policy_sets) if policy_sets else set()
        cohort_sim[c] = {
            "n": len(policy_sets),
            "avg_jaccard": round(avg_sim, 3),
            "common_policies": sorted(common),
        }
        print(f"  Cluster {c} (n={len(policy_sets)}): avg Jaccard={avg_sim:.3f}  "
              f"common={sorted(common) or '(none)'}")

    # ── Privilege escalation summary ─────────────────────────────────────────
    print("\n=== Privilege escalation risk summary ===\n")
    privesc_roles = [r for r in results if r.get("has_privesc")]
    admin_roles   = [r for r in results if r.get("has_administrator_access")]
    print(f"  AdministratorAccess policy: {[r['principal'] for r in admin_roles]}")
    print(f"  Roles with privesc actions ({len(privesc_roles)}):")
    for r in privesc_roles:
        print(f"    {r['principal']:40s}  cluster={r['cluster']}  grants={r['privesc_grants'][:4]}")

    # ── §4 validation ─────────────────────────────────────────────────────────
    print("\n=== §4 IaC origin → same-cluster policy coherence ===\n")
    for c in sorted(cohort_sim):
        cs = cohort_sim[c]
        if cs.get("avg_jaccard") is not None:
            verdict = "HIGH" if cs["avg_jaccard"] > 0.3 else "LOW"
            print(f"  Cluster {c}: Jaccard={cs.get('avg_jaccard','?')}  "
                  f"cohort_policy_coherence={verdict}")
            if cs["common_policies"]:
                print(f"    shared policies: {cs['common_policies'][:5]}")

    out = {
        "roles": results,
        "cohort_policy_similarity": cohort_sim,
        "privesc_role_count": len(privesc_roles),
        "admin_access_roles": [r["principal"] for r in admin_roles],
    }
    (OUT / "precheck3_iam.json").write_text(json.dumps(out, indent=2, default=str))
    print(f"\nartifacts: {OUT / 'precheck3_iam.json'}")


if __name__ == "__main__":
    main()
