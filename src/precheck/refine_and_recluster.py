"""
Pre-check 1 v2: Behavioral-signature-based NHI classification +
representation ablation cluster comparison.

Inputs (from extract_principals.py):
  - data/principals.jsonl
  - data/action_matrix.npz
  - data/action_index.json
  - data/principal_index.json

Step A — data-driven classification:
  Human signals (any one ⇒ human):
    1. n_console_creds > 0 (used a console-issued temporary credential)
    2. user_agents_sample contains a browser substring (Mozilla/Chrome/...)
    3. role_name includes '@' (email address)
    4. role_name lowercase ∈ HUMAN_USERNAMES (5 known human IAMUsers)
    5. arn contains 'AWSReservedSSO_AdministratorAccess' (SSO admin sessions)
  Otherwise NHI (provided not AWSService / FederatedUser / SAMLUser etc.).

Step B — representation ablation on the SAME NHI list:
  R1  raw frequency
  R2  log1p frequency, L2-norm                       (current baseline)
  R3  log1p + IDF reweighting (penalize common actions), L2-norm
  R4  R3 ⊕ meta features (active_days, region_count, source_ip_count,
                           n_readonly/n_events, n_console_creds/n_events)

Step C — cluster count for each representation:
  - HDBSCAN min_cluster_size ∈ {2,3,4}
  - Spectral eigengap (cosine kNN graph)
  - Ward hierarchical + silhouette / CH best-k
  - Cluster signatures (top actions, member NHIs) for the eigengap-k
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np
from scipy import sparse
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics import calinski_harabasz_score, silhouette_score
from sklearn.metrics.pairwise import cosine_distances
from sklearn.preprocessing import normalize as l2_normalize

DATA = Path("/path/to/repo/data")
OUT = Path("/path/to/repo/output")

HUMAN_USERNAMES = {"user-04", "user-06", "user-11", "user-05", "user-07"}
SSO_ADMIN_PATTERN = "AWSReservedSSO_AdministratorAccess"
BROWSER_HINTS = ("mozilla", "chrome", "firefox", "safari", "edge", "vivaldi", "opera")


# ---------- Step A: data-driven classification ----------

def classify_v2(p: dict) -> tuple[str, list[str]]:
    """Return (label, reasons). label ∈ {human, nhi, aws-internal, drop}."""
    kind = p["kind"]
    arn = p["arn_sample"] or ""
    role = (p["role_name"] or "")

    if kind == "AWSService":
        return "aws-internal", ["kind=AWSService"]
    if kind in ("FederatedUser", "WebIdentityUser"):
        return "drop", [f"kind={kind}"]
    if kind == "AWSAccount":
        return "drop", ["external account"]

    reasons = []
    is_human = False

    if (p.get("n_console_creds") or 0) > 0:
        reasons.append("console_creds>0")
        is_human = True
    uas = [u.lower() for u in (p.get("user_agents_sample") or [])]
    if any(any(b in u for b in BROWSER_HINTS) for u in uas):
        reasons.append("browser_UA")
        is_human = True
    if "@" in role:
        reasons.append("role_has_@")
        is_human = True
    if role.lower() in HUMAN_USERNAMES:
        reasons.append("known_human_username")
        is_human = True
    if SSO_ADMIN_PATTERN in arn:
        reasons.append("SSO_AdministratorAccess")
        is_human = True
    if kind == "Root":
        reasons.append("kind=Root")
        is_human = True

    if is_human:
        return "human", reasons

    if kind in ("AssumedRole", "IAMUser"):
        return "nhi", ["no human signal"]
    if kind == "SAMLUser" or kind == "IdentityCenterUser":
        return "drop", [f"kind={kind} sole identity"]
    return "drop", [f"kind={kind} unmatched"]


# ---------- Step B: representations ----------

def build_R1(M_nhi):
    """Raw frequency."""
    return np.asarray(M_nhi.todense(), dtype=np.float64)


def build_R2(M_nhi):
    """log1p + L2."""
    Mc = M_nhi.astype(np.float64).copy()
    Mc.data = np.log1p(Mc.data)
    Mc = l2_normalize(Mc, norm="l2", axis=1)
    return np.asarray(Mc.todense())


def build_R3(M_nhi):
    """log1p + IDF + L2.

    IDF over NHIs only — penalises actions that *every NHI uses*
    (DescribeInstances, GetCallerIdentity, ...) so that distinguishing
    actions get more weight.
    """
    n = M_nhi.shape[0]
    df = np.asarray((M_nhi > 0).sum(axis=0)).ravel().astype(np.float64)
    idf = np.log((1.0 + n) / (1.0 + df)) + 1.0
    Mc = M_nhi.astype(np.float64).copy()
    Mc.data = np.log1p(Mc.data)
    # column-scale by idf
    Mc = Mc.multiply(idf)
    Mc = l2_normalize(Mc, norm="l2", axis=1)
    return np.asarray(Mc.todense())


def build_R4(M_nhi, principals):
    """R3 ⊕ meta features (z-scored, scaled to comparable magnitude)."""
    R3 = build_R3(M_nhi)
    meta_rows = []
    for p in principals:
        n = max(p["n_events"], 1)
        meta_rows.append([
            np.log1p(p["active_days"]),
            np.log1p(p["region_count"]),
            np.log1p(p["source_ip_count"]),
            p["n_readonly"] / n,
            (p.get("n_console_creds") or 0) / n,
            np.log1p(p.get("n_distinct_actions") or 0),
            np.log1p(p["event_source_count"]),
        ])
    meta = np.asarray(meta_rows, dtype=np.float64)
    # z-score
    mu, sd = meta.mean(axis=0), meta.std(axis=0)
    sd[sd == 0] = 1.0
    meta_z = (meta - mu) / sd
    # downweight meta vs R3 so neither dominates: R3 already l2-normed (rows ~unit),
    # 7 meta features → scale meta_z by 1/sqrt(7) to keep total norm comparable.
    meta_z = meta_z / np.sqrt(meta_z.shape[1])
    return np.hstack([R3, meta_z])


# ---------- Step C: cluster estimators ----------

def hdbscan_count(X, mcs_grid=(2, 3, 4)):
    try:
        import hdbscan
    except Exception as e:
        return {"error": str(e)}
    out = {}
    for mcs in mcs_grid:
        clu = hdbscan.HDBSCAN(min_cluster_size=mcs, metric="euclidean",
                              cluster_selection_method="eom")
        labels = clu.fit_predict(X)
        out[f"mcs={mcs}"] = {
            "n_clusters": len(set(labels) - {-1}),
            "n_noise": int((labels == -1).sum()),
            "labels": labels.tolist(),
        }
    return out


def spectral_eigengap(X, n_neighbors=8, k_max=20):
    n = X.shape[0]
    if n < 4:
        return {"error": "n<4"}
    nn = min(n_neighbors, max(3, n // 6))
    D = cosine_distances(X)
    np.fill_diagonal(D, np.inf)
    knn = np.argpartition(D, kth=min(nn, n - 1), axis=1)[:, :nn]
    A = np.zeros_like(D)
    for i in range(n):
        for j in knn[i]:
            A[i, j] = 1.0; A[j, i] = 1.0
    deg = A.sum(axis=1); deg[deg == 0] = 1.0
    Dinvsqrt = np.diag(1.0 / np.sqrt(deg))
    L = np.eye(n) - Dinvsqrt @ A @ Dinvsqrt
    eig = np.sort(np.linalg.eigvalsh(L))[: min(k_max, n)]
    gaps = np.diff(eig)
    # ignore the trivial first gap (between near-zero eigenvalues)
    k_star = int(np.argmax(gaps[1:]) + 1) + 1
    return {
        "eigenvalues": [float(x) for x in eig],
        "gaps": [float(x) for x in gaps],
        "k_eigengap": k_star,
        "n_neighbors_used": nn,
    }


def ward_kbest(X, k_grid):
    out = {"by_k": {}}
    for k in k_grid:
        if k >= X.shape[0]:
            break
        clu = AgglomerativeClustering(n_clusters=k, linkage="ward")
        labels = clu.fit_predict(X)
        try:
            sil = float(silhouette_score(X, labels))
        except Exception:
            sil = float("nan")
        try:
            ch = float(calinski_harabasz_score(X, labels))
        except Exception:
            ch = float("nan")
        out["by_k"][int(k)] = {
            "silhouette": sil, "calinski_harabasz": ch,
            "labels": labels.tolist(),
            "sizes": dict(Counter(labels.tolist())),
        }
    if out["by_k"]:
        out["k_best_silhouette"] = max(out["by_k"].items(),
                                       key=lambda kv: kv[1]["silhouette"])[0]
        out["k_best_calinski_harabasz"] = max(out["by_k"].items(),
                                              key=lambda kv: kv[1]["calinski_harabasz"])[0]
    return out


def cluster_signature(labels, principals, M, inv_action, top=8):
    sig = {}
    arr = np.asarray(labels)
    for c in sorted(set(labels)):
        members = np.where(arr == c)[0].tolist()
        if c == -1:
            sig[str(c)] = {
                "noise": True,
                "n_members": len(members),
                "members_sample": [
                    short(principals[i]["principal_key"]) for i in members[:8]
                ],
            }
            continue
        sub = M[members]
        action_totals = np.asarray(sub.sum(axis=0)).ravel()
        order = np.argsort(-action_totals)[:top]
        sig[str(int(c))] = {
            "n_members": len(members),
            "members": [short(principals[i]["principal_key"]) for i in members],
            "top_actions": [
                {"action": inv_action[int(j)], "weight": float(action_totals[j])}
                for j in order if action_totals[j] > 0
            ],
        }
    return sig


def short(arn: str) -> str:
    if ":role/" in arn:
        return arn.split(":role/")[-1]
    if ":user/" in arn:
        return "user/" + arn.split(":user/")[-1]
    return arn


# ---------- main ----------

def main():
    rows = [json.loads(l) for l in open(DATA / "principals.jsonl")]
    M = sparse.load_npz(DATA / "action_matrix.npz")
    action_index = json.loads((DATA / "action_index.json").read_text())
    inv_action = {i: a for a, i in action_index.items()}

    # Classify
    classes = []
    for p in rows:
        c, why = classify_v2(p)
        classes.append((c, why))
    summary = Counter(c for c, _ in classes)
    print(f"v2 classification: {dict(summary)}")

    nhi_idx = [i for i, (c, _) in enumerate(classes) if c == "nhi"]
    nhi_rows = [rows[i] for i in nhi_idx]
    M_nhi = M[nhi_idx]

    # Min event filter
    n_events = np.asarray(M_nhi.sum(axis=1)).ravel()
    keep = n_events >= 50
    nhi_rows = [p for p, k in zip(nhi_rows, keep) if k]
    M_nhi = M_nhi[keep]
    print(f"v2 NHI total={len(nhi_idx)}  after >=50ev filter={len(nhi_rows)}")

    print("\nNHI list (v2):")
    for p in sorted(nhi_rows, key=lambda x: -x["n_events"]):
        nm = (p["role_name"] or short(p["arn_sample"] or p["principal_key"]))[:55]
        print(f"  n={p['n_events']:>9,}  active_d={p['active_days']:>3d}  "
              f"src_ips={p['source_ip_count']:>5d}  top1={p['top_actions'][0][0]:30s}  {nm}")

    # Drop columns that are all zero on the NHI subset
    col_used = np.asarray((M_nhi > 0).sum(axis=0)).ravel() > 0
    M_nhi_t = M_nhi[:, col_used]
    inv_action_t = {i: inv_action[int(j)] for i, j in enumerate(np.where(col_used)[0])}
    print(f"\nfeature matrix after zero-col drop: {M_nhi_t.shape}")

    reps = {}
    reps["R1_freq_raw"] = build_R1(M_nhi_t)
    reps["R2_log_l2"] = build_R2(M_nhi_t)
    reps["R3_log_idf_l2"] = build_R3(M_nhi_t)
    reps["R4_R3_plus_meta"] = build_R4(M_nhi_t, nhi_rows)

    results = {
        "v2_classification_counts": dict(summary),
        "v2_nhi_total": len(nhi_idx),
        "v2_nhi_after_filter": len(nhi_rows),
        "feature_dim_actions": int(M_nhi_t.shape[1]),
        "nhi_list": [
            {
                "principal_key": p["principal_key"],
                "role_name": p["role_name"],
                "kind": p["kind"],
                "n_events": p["n_events"],
                "active_days": p["active_days"],
                "source_ip_count": p["source_ip_count"],
                "region_count": p["region_count"],
                "top1_action": p["top_actions"][0][0] if p["top_actions"] else "",
            }
            for p in nhi_rows
        ],
        "representations": {},
    }

    print("\n=== Cluster count by representation ===")
    print(f"{'rep':22s} {'feat_dim':>8s} {'HDBSCAN(2,3,4)':>16s} {'spectral_k*':>12s} {'sil_k*':>8s} {'CH_k*':>8s}")
    for name, X in reps.items():
        hd = hdbscan_count(X)
        sp = spectral_eigengap(X, n_neighbors=8)
        wd = ward_kbest(X, range(2, min(21, X.shape[0])))
        rep_summary = {
            "feat_dim": int(X.shape[1]),
            "hdbscan": hd,
            "spectral": sp,
            "ward": wd,
        }
        # Signatures for spectral-eigengap-k
        k_nat = sp.get("k_eigengap")
        if k_nat and k_nat < X.shape[0]:
            clu = AgglomerativeClustering(n_clusters=k_nat, linkage="ward")
            lbl = clu.fit_predict(X)
            rep_summary["signatures_at_eigengap_k"] = {
                "k": int(k_nat),
                "clusters": cluster_signature(lbl, nhi_rows, M_nhi_t, inv_action_t),
            }
        results["representations"][name] = rep_summary
        hd_str = ",".join(str(hd[k]["n_clusters"]) for k in hd if "n_clusters" in hd[k])
        print(
            f"{name:22s} {X.shape[1]:>8d} {hd_str:>16s} "
            f"{sp.get('k_eigengap','-'):>12} "
            f"{wd.get('k_best_silhouette','-'):>8} "
            f"{wd.get('k_best_calinski_harabasz','-'):>8}"
        )

    out_path = OUT / "precheck1_v2_clusters.json"
    out_path.write_text(json.dumps(results, indent=2, default=str))
    print(f"\nartifacts: {out_path}")


if __name__ == "__main__":
    main()
