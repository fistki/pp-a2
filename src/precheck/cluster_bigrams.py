"""
B step — cluster comparison with enriched representations:

R3   = log1p + IDF + L2              (action-only, from refine_and_recluster.py)
R3_ar = R3 concat (action:region) IDF L2
R3_rs = R3 concat (action:resource_service) IDF L2
R3_full = R3 concat both bigrams IDF L2
R4_full = R3_full concat meta features

Same 26 NHIs, same cluster estimators, compare k* across representations.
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
V2_RESULTS = OUT / "precheck1_v2_clusters.json"


def log_idf_l2(M: sparse.spmatrix) -> np.ndarray:
    n = M.shape[0]
    Mc = M.astype(np.float64).copy()
    Mc.data = np.log1p(Mc.data)
    df = np.asarray((M > 0).sum(axis=0)).ravel().astype(np.float64)
    idf = np.log((1.0 + n) / (1.0 + df)) + 1.0
    Mc = Mc.multiply(idf)
    Mc = l2_normalize(Mc, norm="l2", axis=1)
    return np.asarray(Mc.todense())


def hdbscan_count(X, mcs_grid=(2, 3, 4)):
    try:
        import hdbscan
    except Exception as e:
        return {"error": str(e)}
    out = {}
    for mcs in mcs_grid:
        clu = hdbscan.HDBSCAN(min_cluster_size=mcs, metric="euclidean",
                               cluster_selection_method="eom")
        lbl = clu.fit_predict(X)
        out[f"mcs={mcs}"] = {
            "n_clusters": len(set(lbl) - {-1}),
            "n_noise": int((lbl == -1).sum()),
        }
    return out


def spectral_eigengap(X, n_neighbors=8, k_max=20):
    n = X.shape[0]
    if n < 4:
        return {"error": "n<4"}
    nn = min(n_neighbors, max(3, n // 5))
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
    k_star = int(np.argmax(gaps[1:]) + 1) + 1
    return {"k_eigengap": k_star, "gaps": [round(g, 4) for g in gaps]}


def ward_kbest(X, k_grid):
    bests = {}
    for k in k_grid:
        if k >= X.shape[0]:
            break
        lbl = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(X)
        try:
            sil = float(silhouette_score(X, lbl))
        except Exception:
            sil = float("nan")
        try:
            ch = float(calinski_harabasz_score(X, lbl))
        except Exception:
            ch = float("nan")
        bests[int(k)] = (sil, ch)
    if not bests:
        return None, None
    best_sil = max(bests.items(), key=lambda kv: kv[1][0])[0]
    best_ch = max(bests.items(), key=lambda kv: kv[1][1])[0]
    return best_sil, best_ch


def short(arn: str) -> str:
    if ":role/" in arn:
        return arn.split(":role/")[-1][:55]
    if ":user/" in arn:
        return "user/" + arn.split(":user/")[-1][:55]
    return arn[:55]


def cluster_signature(k, X, principals, M_action, inv_action, top=8):
    lbl = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(X)
    arr = np.asarray(lbl)
    result = {}
    for c in sorted(set(lbl)):
        members = np.where(arr == c)[0].tolist()
        sub = M_action[members]
        totals = np.asarray(sub.sum(axis=0)).ravel()
        order = np.argsort(-totals)[:top]
        result[str(int(c))] = {
            "n": len(members),
            "members": [short(principals[i]["principal_key"]) for i in members],
            "top_actions": [
                f"{inv_action[int(j)]}({totals[j]:.0f})"
                for j in order if totals[j] > 0
            ],
        }
    return result


def main():
    v2 = json.loads(V2_RESULTS.read_text())
    principals = v2["nhi_list"]   # 26 NHIs in order

    # Base action matrix (same 26 NHIs, zero-col already dropped in v2 → but we
    # can just reload full and filter by principal_index)
    M_action_full = sparse.load_npz(DATA / "action_matrix.npz")
    action_index = json.loads((DATA / "action_index.json").read_text())
    inv_action = {i: a for a, i in action_index.items()}
    principal_index = json.loads((DATA / "principal_index.json").read_text())

    # Map 26 NHI principal_keys to row indices in action_matrix
    nhi_row_idx = [principal_index[p["principal_key"]] for p in principals]
    M_action = M_action_full[nhi_row_idx]

    # Drop zero columns
    col_used = np.asarray((M_action > 0).sum(axis=0)).ravel() > 0
    M_action = M_action[:, col_used]
    inv_action_t = {i: inv_action[int(j)] for i, j in enumerate(np.where(col_used)[0])}
    print(f"action matrix: {M_action.shape}")

    # Bigram matrices (rows already ordered as nhi_list, from extract_bigrams.py)
    M_ar = sparse.load_npz(DATA / "bigram_action_region.npz")
    M_rs = sparse.load_npz(DATA / "bigram_action_rsvc.npz")
    print(f"action×region: {M_ar.shape}  action×rsvc: {M_rs.shape}")

    # Meta features (same as refine_and_recluster.py)
    def meta_matrix(ps):
        rows = []
        for p in ps:
            n = max(p["n_events"], 1)
            rows.append([
                np.log1p(p["active_days"]),
                np.log1p(p["region_count"]),
                np.log1p(p["source_ip_count"]),
                # n_readonly / n_events requires reloading principals.jsonl
                # Use what v2 nhi_list has
                np.log1p(p.get("active_days", 1)),
            ])
        arr = np.asarray(rows, dtype=np.float64)
        mu, sd = arr.mean(0), arr.std(0)
        sd[sd == 0] = 1.0
        arr = (arr - mu) / sd / np.sqrt(arr.shape[1])
        return arr

    # Also load richer meta from principals.jsonl
    full_principals = {
        r["principal_key"]: r
        for line in open(DATA / "principals.jsonl")
        for r in [json.loads(line)]
    }
    p_rich = [full_principals[p["principal_key"]] for p in principals]
    meta_rows = []
    for p in p_rich:
        n = max(p["n_events"], 1)
        meta_rows.append([
            np.log1p(p["active_days"]),
            np.log1p(p["region_count"]),
            np.log1p(p["source_ip_count"]),
            p["n_readonly"] / n,
            np.log1p(p["n_distinct_actions"]),
            np.log1p(p["event_source_count"]),
        ])
    meta = np.asarray(meta_rows, dtype=np.float64)
    mu, sd = meta.mean(0), meta.std(0); sd[sd == 0] = 1.0
    meta_z = (meta - mu) / sd / np.sqrt(meta.shape[1])

    # Build representations
    X_R3      = log_idf_l2(M_action)                              # baseline
    X_R3_ar   = np.hstack([X_R3, log_idf_l2(M_ar)])              # + action×region
    X_R3_rs   = np.hstack([X_R3, log_idf_l2(M_rs)])              # + action×rsvc
    X_R3_full = np.hstack([X_R3, log_idf_l2(M_ar), log_idf_l2(M_rs)])  # both
    X_R4_full = np.hstack([X_R3_full, meta_z])                   # + meta

    reps = {
        "R3_action_only":      (X_R3,      635),
        "R3+action×region":    (X_R3_ar,   None),
        "R3+action×rsvc":      (X_R3_rs,   None),
        "R3+both_bigrams":     (X_R3_full, None),
        "R4+both+meta":        (X_R4_full, None),
    }
    for k, (X, _) in reps.items():
        reps[k] = (X, int(X.shape[1]))

    k_range = range(2, min(21, len(principals)))
    print(f"\n{'repr':26s} {'dim':>6s}  HDBSCAN[2,3,4]  spectral k*   sil k*   CH k*")
    all_results = {}
    for name, (X, dim) in reps.items():
        hd = hdbscan_count(X)
        sp = spectral_eigengap(X, n_neighbors=8)
        sil_k, ch_k = ward_kbest(X, k_range)
        hd_str = ",".join(str(hd[k]["n_clusters"]) for k in hd if "n_clusters" in hd.get(k, {}))
        sp_k = sp.get("k_eigengap", "err")
        print(f"{name:26s} {dim:>6d}  {hd_str:>14s}  {str(sp_k):>10s}   {str(sil_k):>6s}   {str(ch_k):>6s}")
        all_results[name] = {"dim": dim, "hdbscan": hd, "spectral": sp,
                             "sil_k": sil_k, "ch_k": ch_k}

    # Detailed signature for the best representation (R3+both_bigrams) at its spectral k*
    print("\n=== Signatures for R3+both_bigrams at spectral k* ===\n")
    X_best = X_R3_full
    k_nat = all_results["R3+both_bigrams"]["spectral"].get("k_eigengap")
    if k_nat and k_nat < len(principals):
        sig = cluster_signature(k_nat, X_best, principals, M_action, inv_action_t)
        for cid, c in sig.items():
            print(f"C{cid} (n={c['n']})")
            for m in c["members"]:
                print(f"  - {m}")
            print(f"  actions: {', '.join(c['top_actions'][:5])}")
            print()

    out_path = OUT / "precheck1_bigrams.json"
    out_path.write_text(json.dumps(all_results, indent=2, default=str))
    print(f"artifacts: {out_path}")


if __name__ == "__main__":
    main()
