"""
Pre-check 1·2 result → NHI cohort 자연 cluster 수 산출.

Steps:
 1. Load action_matrix.npz + principals.jsonl from data/
 2. Apply NHI filter (drop human IAMUsers, SSO human sessions)
 3. log1p + L2 normalize action vectors
 4. 4 unsupervised cluster-count estimators:
      - HDBSCAN (density)
      - Spectral + eigengap (graph)
      - Hierarchical Ward + dendrogram heights
      - K-sweep silhouette / Calinski-Harabasz
 5. Write summary + per-cluster representative actions to output/precheck1_clusters.json
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import eigsh
from sklearn.cluster import AgglomerativeClustering, SpectralClustering
from sklearn.metrics import calinski_harabasz_score, silhouette_score
from sklearn.metrics.pairwise import cosine_distances

DATA = Path("/path/to/repo/data")
OUT = Path("/path/to/repo/output")
OUT.mkdir(parents=True, exist_ok=True)

# Memory-known human users (kept as data, not as truth — applied as a filter
# step that we *log* and that downstream steps could revise)
HUMAN_USERNAMES = {"user-04", "user-06", "user-11", "user-05", "user-07"}
SSO_HUMAN_PATTERN = "AWSReservedSSO_AdministratorAccess"


def load_principals():
    rows = []
    with open(DATA / "principals.jsonl") as f:
        for line in f:
            rows.append(json.loads(line))
    M = sparse.load_npz(DATA / "action_matrix.npz")
    action_index = json.loads((DATA / "action_index.json").read_text())
    inv_action = {i: a for a, i in action_index.items()}
    return rows, M, inv_action


def classify_principal(p: dict) -> str:
    """Return 'human' | 'nhi' | 'service-platform' | 'aws-internal' | 'drop'."""
    kind = p["kind"]
    arn = p["arn_sample"] or ""
    role = (p["role_name"] or "").lower()

    if kind == "AWSService":
        return "aws-internal"

    # SSO human (user-11, user-06, ... assumed via AWSReservedSSO_AdministratorAccess)
    if kind == "AssumedRole" and SSO_HUMAN_PATTERN in arn:
        return "human"

    if kind == "IAMUser":
        # Direct IAM user — could be human or service principal
        un = (p["role_name"] or "").lower()  # role_name field carries userName for IAMUser
        if un in HUMAN_USERNAMES:
            return "human"
        return "nhi"  # IAM user that isn't a known human → treat as NHI

    if kind == "AssumedRole":
        # NHI role — unless the role name *itself* matches a human (rare)
        return "nhi"

    if kind == "Root":
        # Root account — treat as human-equivalent for filtering purposes
        return "human"

    if kind in ("FederatedUser", "WebIdentityUser", "SAMLUser"):
        return "drop"  # not enough volume / orthogonal identity surface

    return "drop"


def normalize(M):
    """log1p + L2 row-normalize."""
    M = M.astype(np.float64).copy()
    M.data = np.log1p(M.data)
    n = np.asarray(np.sqrt(M.multiply(M).sum(axis=1))).ravel()
    n[n == 0] = 1.0
    D = sparse.diags(1.0 / n)
    return D @ M


def hdbscan_count(X_dense, min_cluster_size_grid=(2, 3, 4, 5)):
    try:
        import hdbscan
    except Exception as e:
        return {"error": f"hdbscan import failed: {e}"}
    out = {}
    for mcs in min_cluster_size_grid:
        clu = hdbscan.HDBSCAN(
            min_cluster_size=mcs,
            metric="euclidean",
            cluster_selection_method="eom",
        )
        labels = clu.fit_predict(X_dense)
        n_cluster = len(set(labels) - {-1})
        n_noise = int((labels == -1).sum())
        out[f"min_cluster_size={mcs}"] = {
            "n_clusters": n_cluster,
            "n_noise": n_noise,
            "labels": labels.tolist(),
        }
    return out


def spectral_eigengap(X_dense, n_neighbors=10, k_max=20):
    """Build cosine-affinity graph, compute normalized Laplacian eigenvalues,
    pick the largest eigengap → that's the natural cluster count."""
    n = X_dense.shape[0]
    if n < 4:
        return {"error": "n<4"}
    D = cosine_distances(X_dense)
    # k-NN graph (mutual)
    np.fill_diagonal(D, np.inf)
    knn = np.argpartition(D, kth=min(n_neighbors, n - 1), axis=1)[:, :n_neighbors]
    A = np.zeros_like(D)
    for i in range(n):
        for j in knn[i]:
            A[i, j] = 1.0
            A[j, i] = 1.0
    deg = A.sum(axis=1)
    deg[deg == 0] = 1.0
    Dinvsqrt = np.diag(1.0 / np.sqrt(deg))
    L = np.eye(n) - Dinvsqrt @ A @ Dinvsqrt
    eig = np.sort(np.linalg.eigvalsh(L))[: min(k_max, n)]
    gaps = np.diff(eig)
    k_star = int(np.argmax(gaps[1:]) + 1) + 1  # skip trivial 0 eigenvalue
    return {
        "eigenvalues": eig.tolist(),
        "gaps": gaps.tolist(),
        "k_eigengap": k_star,
    }


def hierarchical_ward(X_dense, k_grid=range(2, 21)):
    out = {"by_k": {}}
    for k in k_grid:
        if k >= X_dense.shape[0]:
            break
        clu = AgglomerativeClustering(n_clusters=k, linkage="ward")
        labels = clu.fit_predict(X_dense)
        try:
            sil = float(silhouette_score(X_dense, labels))
        except Exception:
            sil = float("nan")
        try:
            ch = float(calinski_harabasz_score(X_dense, labels))
        except Exception:
            ch = float("nan")
        out["by_k"][int(k)] = {"silhouette": sil, "calinski_harabasz": ch,
                               "labels": labels.tolist(),
                               "sizes": Counter(labels.tolist())}
    if out["by_k"]:
        best_sil = max(out["by_k"].items(), key=lambda kv: kv[1]["silhouette"])[0]
        best_ch = max(out["by_k"].items(), key=lambda kv: kv[1]["calinski_harabasz"])[0]
        out["k_best_silhouette"] = best_sil
        out["k_best_calinski_harabasz"] = best_ch
    return out


def cluster_signature(labels, principals, M, inv_action, top=10):
    sig = {}
    arr = np.asarray(labels)
    for c in sorted(set(labels)):
        if c == -1:
            members = np.where(arr == c)[0].tolist()
            sig[str(c)] = {
                "n_members": len(members),
                "noise": True,
                "members_sample": [principals[i]["principal_key"] for i in members[:8]],
            }
            continue
        members = np.where(arr == c)[0].tolist()
        sub = M[members]
        action_totals = np.asarray(sub.sum(axis=0)).ravel()
        order = np.argsort(-action_totals)[:top]
        sig[str(int(c))] = {
            "n_members": len(members),
            "members": [principals[i]["principal_key"] for i in members],
            "top_actions": [
                {"action": inv_action[int(j)], "weight": float(action_totals[j])}
                for j in order if action_totals[j] > 0
            ],
        }
    return sig


def main():
    principals_all, M_all, inv_action = load_principals()
    print(f"loaded principals={len(principals_all)}  matrix={M_all.shape}")

    # Classify and filter to NHI only
    labels = []
    for p in principals_all:
        labels.append(classify_principal(p))
    classes = Counter(labels)
    print(f"classification: {dict(classes)}")

    nhi_idx = [i for i, c in enumerate(labels) if c == "nhi"]
    nhi_principals = [principals_all[i] for i in nhi_idx]
    M_nhi = M_all[nhi_idx]
    print(f"NHI count={len(nhi_idx)}  matrix={M_nhi.shape}  "
          f"actions={int((M_nhi.sum(axis=0) > 0).sum())} non-zero")

    # Drop NHIs with very few events — too sparse for clustering
    n_events = np.asarray(M_nhi.sum(axis=1)).ravel()
    keep = n_events >= 50
    nhi_principals = [p for p, k in zip(nhi_principals, keep) if k]
    M_nhi = M_nhi[keep]
    n_kept = len(nhi_principals)
    print(f"after >=50-event filter: NHI={n_kept}  total_events_kept={int(M_nhi.sum())}")

    # log1p + L2 normalize
    Mn = normalize(M_nhi)
    X = np.asarray(Mn.todense())

    # Drop columns that are zero across all kept NHIs
    col_used = (X.sum(axis=0) > 0)
    X = X[:, col_used]
    used_action_ids = np.where(col_used)[0]
    print(f"feature matrix: {X.shape}")

    results = {
        "n_principals_total": len(principals_all),
        "classification_counts": dict(classes),
        "n_nhi_total": len(nhi_idx),
        "n_nhi_after_event_filter": n_kept,
        "feature_dim_after_zero_col_drop": int(X.shape[1]),
    }

    if n_kept >= 4:
        results["hdbscan"] = hdbscan_count(X)
        results["spectral"] = spectral_eigengap(X, n_neighbors=min(10, max(3, n_kept // 6)))
        results["hierarchical"] = hierarchical_ward(X, range(2, min(21, n_kept)))

        # Cluster signatures for the most-supported k
        # Pick k from spectral eigengap as the *natural* number,
        # then dump signatures for k_eigengap, k_best_sil, k_best_ch.
        k_natural = results["spectral"].get("k_eigengap", None)
        signatures = {}
        for source, k in [
            ("spectral_eigengap", k_natural),
            ("silhouette_best", results["hierarchical"].get("k_best_silhouette")),
            ("calinski_best", results["hierarchical"].get("k_best_calinski_harabasz")),
        ]:
            if k is None:
                continue
            clu = AgglomerativeClustering(n_clusters=int(k), linkage="ward")
            lbl = clu.fit_predict(X)
            signatures[source] = {
                "k": int(k),
                "clusters": cluster_signature(lbl, nhi_principals, M_nhi, inv_action, top=10),
            }
        results["cluster_signatures"] = signatures
    else:
        results["error"] = "fewer than 4 NHIs after filtering — cannot cluster"

    # human-friendly summary
    summary_lines = []
    summary_lines.append(f"Total principals: {results['n_principals_total']}")
    summary_lines.append(f"Classification:    {results['classification_counts']}")
    summary_lines.append(f"NHI total:         {results['n_nhi_total']}")
    summary_lines.append(f"NHI after >=50ev:  {results['n_nhi_after_event_filter']}")
    summary_lines.append(f"Feature dim:       {results['feature_dim_after_zero_col_drop']}")
    if "hdbscan" in results:
        for k, v in results["hdbscan"].items():
            if "n_clusters" in v:
                summary_lines.append(
                    f"  HDBSCAN[{k}]: clusters={v['n_clusters']}  noise={v['n_noise']}"
                )
    if "spectral" in results and "k_eigengap" in results["spectral"]:
        summary_lines.append(f"  Spectral eigengap k* = {results['spectral']['k_eigengap']}")
    if "hierarchical" in results and "k_best_silhouette" in results["hierarchical"]:
        summary_lines.append(
            f"  Ward best-silhouette k = {results['hierarchical']['k_best_silhouette']}"
        )
        summary_lines.append(
            f"  Ward best-CH k         = {results['hierarchical']['k_best_calinski_harabasz']}"
        )
    print("\n".join(summary_lines))

    (OUT / "precheck1_clusters.json").write_text(json.dumps(results, indent=2, default=str))
    (OUT / "precheck1_summary.txt").write_text("\n".join(summary_lines))
    print(f"\nartifacts: {OUT/'precheck1_clusters.json'}")


if __name__ == "__main__":
    main()
