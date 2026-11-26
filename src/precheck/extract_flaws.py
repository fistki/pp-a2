"""
flaws.cloud NHI extraction + cluster analysis.

Source: /home/user-06/Workspace/nhi/dataset/flaws-cloud/raws/  (20 × ~100K records)
Format: {"Records": [...]}

Steps:
  1. Stream all 20 raw JSON files, collect per-principal action counts + metadata
  2. Apply v2 behavioral classification (console_creds, browser UA, '@' in role, SSO)
  3. Filter to NHIs (AssumedRole + IAMUser without human signals, >=10 events)
  4. Build action matrix, run R3/R4 cluster estimators
  5. Optionally combine with ueba4 26 NHIs and re-run cluster analysis
  6. Output: data/flaws_principals.jsonl, data/flaws_action_matrix.npz
             output/flaws_clusters.json
"""
from __future__ import annotations

import json
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import sparse
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics import calinski_harabasz_score, silhouette_score
from sklearn.metrics.pairwise import cosine_distances
from sklearn.preprocessing import normalize as l2_normalize

RAWS = Path("/home/user-06/Workspace/nhi/dataset/flaws-cloud/raws")
DATA_OUT = Path("/path/to/repo/data")
OUT = Path("/path/to/repo/output")
V2_RESULTS = OUT / "precheck1_v2_clusters.json"

BROWSER_HINTS = ("mozilla", "chrome", "firefox", "safari", "edge", "vivaldi", "opera")
SSO_ADMIN_PATTERN = "AWSReservedSSO_AdministratorAccess"
MIN_EVENTS = 10


# ---------- principal resolution (same as extract_principals.py) ----------

def resolve_principal_key(ui: dict, event_source: str) -> tuple[str, str, str]:
    t = ui.get("type", "Unknown") or "Unknown"
    if t == "AssumedRole":
        sc = ui.get("sessionContext") or {}
        si = sc.get("sessionIssuer") or {}
        role_arn = si.get("arn") or ui.get("arn") or "AssumedRole:unknown"
        role_name = si.get("userName") or ""
        return role_arn, "AssumedRole", role_name
    if t == "IAMUser":
        return ui.get("arn") or "IAMUser:unknown", "IAMUser", ui.get("userName") or ""
    if t == "Root":
        return ui.get("arn") or f"Root:{ui.get('accountId','')}", "Root", ""
    if t == "AWSService":
        ib = ui.get("invokedBy") or event_source or "unknown"
        return f"service:{ib}", "AWSService", ib
    if t in ("FederatedUser", "WebIdentityUser", "SAMLUser"):
        return ui.get("arn") or f"{t}:unknown", t, ui.get("userName") or ""
    return ui.get("arn") or f"{t}:{ui.get('principalId','')}", t, ""


# ---------- v2 classification ----------

def classify_v2(p: dict) -> tuple[str, list[str]]:
    kind = p["kind"]
    arn = p["arn_sample"] or ""
    role = p["role_name"] or ""
    reasons = []
    is_human = False

    if kind == "AWSService":
        return "aws-internal", ["kind=AWSService"]
    if kind in ("FederatedUser", "WebIdentityUser"):
        return "drop", [f"kind={kind}"]
    if kind == "Root":
        return "human", ["kind=Root"]

    if (p.get("n_console_creds") or 0) > 0:
        reasons.append("console_creds>0"); is_human = True
    uas = [u.lower() for u in (p.get("user_agents_sample") or [])]
    if any(any(b in u for b in BROWSER_HINTS) for u in uas):
        reasons.append("browser_UA"); is_human = True
    if "@" in role:
        reasons.append("role_has_@"); is_human = True
    if SSO_ADMIN_PATTERN in arn:
        reasons.append("SSO_AdministratorAccess"); is_human = True
    if kind == "SAMLUser" or kind == "IdentityCenterUser":
        return "drop", [f"kind={kind}"]

    if is_human:
        return "human", reasons
    if kind in ("AssumedRole", "IAMUser"):
        return "nhi", ["no human signal"]
    return "drop", [f"kind={kind} unmatched"]


# ---------- feature building ----------

def log_idf_l2(M: sparse.spmatrix) -> np.ndarray:
    n = M.shape[0]
    Mc = M.astype(np.float64).copy()
    Mc.data = np.log1p(Mc.data)
    df = np.asarray((M > 0).sum(axis=0)).ravel().astype(np.float64)
    idf = np.log((1.0 + n) / (1.0 + df)) + 1.0
    Mc = Mc.multiply(idf)
    return np.asarray(l2_normalize(Mc, norm="l2", axis=1).todense())


# ---------- cluster estimators ----------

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
    eig = np.sort(np.linalg.eigvalsh(L))[:min(k_max, n)]
    gaps = np.diff(eig)
    k_star = int(np.argmax(gaps[1:]) + 1) + 1
    return {"k_eigengap": k_star, "gaps": [round(g, 4) for g in gaps],
            "eigenvalues": [round(float(e), 4) for e in eig]}


def ward_kbest(X, k_range):
    bests = {}
    for k in k_range:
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
    best_ch  = max(bests.items(), key=lambda kv: kv[1][1])[0]
    return best_sil, best_ch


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
        out[f"mcs={mcs}"] = {"n_clusters": len(set(lbl) - {-1}), "n_noise": int((lbl == -1).sum())}
    return out


def short(arn: str) -> str:
    if ":role/" in arn:
        return arn.split(":role/")[-1][:55]
    if ":user/" in arn:
        return "user/" + arn.split(":user/")[-1][:55]
    return arn[:55]


def cluster_signature(k, X, principals, M, inv_action, top=8):
    lbl = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(X)
    result = {}
    arr = np.asarray(lbl)
    for c in sorted(set(lbl)):
        members = np.where(arr == c)[0].tolist()
        sub = M[members]
        totals = np.asarray(sub.sum(axis=0)).ravel()
        order = np.argsort(-totals)[:top]
        result[str(int(c))] = {
            "n": len(members),
            "members": [short(principals[i]["principal_key"]) for i in members],
            "top_actions": [f"{inv_action[int(j)]}({totals[j]:.0f})" for j in order if totals[j] > 0],
        }
    return result


# ---------- main ----------

def main():
    # ---- 1. Stream all raw files ----
    raw_files = sorted(RAWS.glob("flaws_cloudtrail*.json"))
    print(f"Found {len(raw_files)} raw files")

    p_actions: dict[str, Counter] = defaultdict(Counter)
    p_meta: dict[str, dict] = {}

    t0 = time.time()
    total_events = 0
    for fpath in raw_files:
        data = json.loads(fpath.read_text())
        records = data.get("Records") or []
        for ev in records:
            total_events += 1
            ui = ev.get("userIdentity") or {}
            es = ev.get("eventSource") or ""
            en = ev.get("eventName") or ""
            if not en:
                continue
            pkey, pkind, role_name = resolve_principal_key(ui, es)
            p_actions[pkey][en] += 1
            if pkey not in p_meta:
                p_meta[pkey] = {
                    "kind": pkind, "role_name": role_name,
                    "arn_sample": ui.get("arn") or "",
                    "active_dates": set(), "source_ips": set(),
                    "regions": set(), "event_sources": set(),
                    "user_agents_sample": set(),
                    "n_events": 0, "n_readonly": 0,
                    "n_console_creds": 0,
                    "n_distinct_actions": 0,
                    "region_count": 0, "source_ip_count": 0,
                    "event_source_count": 0,
                }
            m = p_meta[pkey]
            et = ev.get("eventTime") or ""
            if et:
                m["active_dates"].add(et[:10])
            ip = ev.get("sourceIPAddress")
            if ip:
                m["source_ips"].add(ip[:64])
            reg = ev.get("awsRegion")
            if reg:
                m["regions"].add(reg)
            if es:
                m["event_sources"].add(es)
            ua = ev.get("userAgent")
            if ua and len(m["user_agents_sample"]) < 4:
                m["user_agents_sample"].add(ua[:120])
            m["n_events"] += 1
            if ev.get("readOnly") is True:
                m["n_readonly"] += 1
            if ev.get("sessionCredentialFromConsole") in ("true", True):
                m["n_console_creds"] += 1
        print(f"  {fpath.name}: {len(records):,} records  cumulative={total_events:,}  "
              f"principals={len(p_actions)}  elapsed={time.time()-t0:.1f}s")

    print(f"\nTotal events={total_events:,}  principals={len(p_actions)}")

    # Finalize metadata
    for pkey, m in p_meta.items():
        m["active_days"] = len(m["active_dates"])
        m["source_ip_count"] = len(m["source_ips"])
        m["region_count"] = len(m["regions"])
        m["event_source_count"] = len(m["event_sources"])
        m["n_distinct_actions"] = len(p_actions[pkey])
        m["top_actions"] = p_actions[pkey].most_common(20)
        m["principal_key"] = pkey
        m["user_agents_sample"] = list(m["user_agents_sample"])
        del m["active_dates"], m["source_ips"], m["regions"], m["event_sources"]

    # ---- 2. Classify ----
    class_counts = Counter()
    rows = list(p_meta.values())
    for p in rows:
        label, _ = classify_v2(p)
        p["_label"] = label
        class_counts[label] += 1
    print(f"\nClassification: {dict(class_counts)}")

    nhi_rows = [p for p in rows if p["_label"] == "nhi" and p["n_events"] >= MIN_EVENTS]
    print(f"NHI (>={MIN_EVENTS} events): {len(nhi_rows)}")
    for p in sorted(nhi_rows, key=lambda x: -x["n_events"]):
        nm = (p["role_name"] or short(p["principal_key"]))[:50]
        print(f"  n={p['n_events']:>8,}  active_d={p['active_days']:>3d}  "
              f"src_ip={p['source_ip_count']:>4d}  kind={p['kind']:12s}  {nm}")

    if len(nhi_rows) < 4:
        print("Too few NHIs for clustering. Exiting.")
        return

    # ---- 3. Build action matrix ----
    all_actions: set[str] = set()
    for p in nhi_rows:
        all_actions.update(p_actions[p["principal_key"]].keys())
    action_vocab = {a: i for i, a in enumerate(sorted(all_actions))}
    inv_action = {i: a for a, i in action_vocab.items()}
    n_nhi = len(nhi_rows)
    nhi_pk_order = [p["principal_key"] for p in nhi_rows]

    r_list, c_list, v_list = [], [], []
    for ri, p in enumerate(nhi_rows):
        for a, cnt in p_actions[p["principal_key"]].items():
            r_list.append(ri)
            c_list.append(action_vocab[a])
            v_list.append(cnt)
    M = sparse.csr_matrix(
        (np.asarray(v_list, np.int64), (np.asarray(r_list, np.int64), np.asarray(c_list, np.int64))),
        shape=(n_nhi, len(action_vocab)),
    )
    # Drop zero columns
    col_used = np.asarray((M > 0).sum(axis=0)).ravel() > 0
    M = M[:, col_used]
    inv_action_t = {i: inv_action[int(j)] for i, j in enumerate(np.where(col_used)[0])}
    print(f"\nAction matrix: {M.shape}")

    # Save
    sparse.save_npz(DATA_OUT / "flaws_action_matrix.npz", M)
    with open(DATA_OUT / "flaws_principals.jsonl", "w") as f:
        for p in nhi_rows:
            row = {k: v for k, v in p.items() if not k.startswith("_")}
            f.write(json.dumps(row, default=str) + "\n")

    # ---- 4. Cluster analysis: flaws-only ----
    print("\n=== flaws.cloud NHI-only cluster analysis ===")
    X_R3 = log_idf_l2(M)
    k_range = range(2, min(21, n_nhi))

    sp = spectral_eigengap(X_R3, n_neighbors=8)
    sil_k, ch_k = ward_kbest(X_R3, k_range)
    hd = hdbscan_count(X_R3)
    hd_str = ",".join(str(hd[k]["n_clusters"]) for k in hd if "n_clusters" in hd.get(k, {}))
    print(f"flaws NHI={n_nhi}  dim={M.shape[1]}")
    print(f"  HDBSCAN[2,3,4]: {hd_str}")
    print(f"  spectral k*:    {sp.get('k_eigengap','err')}")
    print(f"  sil k*:         {sil_k}   CH k*: {ch_k}")

    flaws_result = {
        "n_nhi": n_nhi,
        "dim": int(M.shape[1]),
        "nhi_list": [{"principal_key": p["principal_key"], "role_name": p["role_name"],
                      "kind": p["kind"], "n_events": p["n_events"],
                      "active_days": p["active_days"], "source_ip_count": p["source_ip_count"],
                      "region_count": p["region_count"]} for p in nhi_rows],
        "hdbscan": hd,
        "spectral": sp,
        "sil_k": sil_k,
        "ch_k": ch_k,
    }

    k_nat = sp.get("k_eigengap")
    if k_nat and k_nat < n_nhi:
        sig = cluster_signature(k_nat, X_R3, nhi_rows, M, inv_action_t)
        flaws_result["signatures_at_k_nat"] = sig
        print(f"\n=== Signatures k={k_nat} ===")
        for cid, c in sig.items():
            print(f"  C{cid} (n={c['n']}): {', '.join(c['members'])}")
            print(f"    actions: {', '.join(c['top_actions'][:4])}")

    # ---- 5. Combined analysis (flaws NHI + ueba4 26 NHI) ----
    print("\n=== Combined flaws + ueba4 cluster analysis ===")
    if not V2_RESULTS.exists():
        print(f"  {V2_RESULTS} not found, skipping combined.")
        out_path = OUT / "flaws_clusters.json"
        out_path.write_text(json.dumps(flaws_result, indent=2, default=str))
        print(f"artifacts: {out_path}")
        return

    v2 = json.loads(V2_RESULTS.read_text())
    ueba4_nhi_list = v2["nhi_list"]
    M_ueba4_full = sparse.load_npz(DATA_OUT / "action_matrix.npz")
    action_index_ueba4 = json.loads((DATA_OUT / "action_index.json").read_text())
    principal_index_ueba4 = json.loads((DATA_OUT / "principal_index.json").read_text())
    nhi_row_idx = [principal_index_ueba4[p["principal_key"]] for p in ueba4_nhi_list]
    M_ueba4 = M_ueba4_full[nhi_row_idx]

    # Build unified action vocabulary (union)
    ueba4_inv = {i: a for a, i in action_index_ueba4.items()}
    # ueba4 actions present in its NHI subset
    col_used_u4 = np.asarray((M_ueba4 > 0).sum(axis=0)).ravel() > 0
    M_ueba4 = M_ueba4[:, col_used_u4]
    ueba4_actions = [ueba4_inv[int(j)] for j in np.where(col_used_u4)[0]]

    # flaws actions (already filtered)
    flaws_actions_list = [inv_action_t[i] for i in range(M.shape[1])]

    # Union vocabulary
    combined_vocab = {a: i for i, a in enumerate(sorted(set(ueba4_actions) | set(flaws_actions_list)))}
    n_combined = len(ueba4_nhi_list) + n_nhi
    n_cols_c = len(combined_vocab)

    def reindex_matrix(M_src, action_list_src, combined_vocab, n_rows, row_offset):
        r2, c2, v2 = [], [], []
        col_map = {old_j: combined_vocab[a] for old_j, a in enumerate(action_list_src)}
        cx = M_src.tocoo()
        for ri, ci, vi in zip(cx.row, cx.col, cx.data):
            if ci in col_map:
                r2.append(ri + row_offset)
                c2.append(col_map[ci])
                v2.append(vi)
        return r2, c2, v2

    r_all, c_all, v_all = [], [], []
    rs, cs, vs = reindex_matrix(M_ueba4, ueba4_actions, combined_vocab, len(ueba4_nhi_list), 0)
    r_all += rs; c_all += cs; v_all += vs
    rs, cs, vs = reindex_matrix(M, flaws_actions_list, combined_vocab, n_nhi, len(ueba4_nhi_list))
    r_all += rs; c_all += cs; v_all += vs

    M_combined = sparse.csr_matrix(
        (np.asarray(v_all, np.int64), (np.asarray(r_all, np.int64), np.asarray(c_all, np.int64))),
        shape=(n_combined, n_cols_c),
    )
    col_used_c = np.asarray((M_combined > 0).sum(axis=0)).ravel() > 0
    M_combined = M_combined[:, col_used_c]
    combined_inv = {i: a for a, i in combined_vocab.items()
                    if combined_vocab[a] < len(col_used_c) and col_used_c[combined_vocab[a]]}
    inv_combined_t = {i: combined_inv.get(int(j), "?")
                      for i, j in enumerate(np.where(col_used_c)[0])}
    print(f"Combined matrix: {M_combined.shape}  (ueba4={len(ueba4_nhi_list)}, flaws={n_nhi})")

    combined_principals = [
        {"principal_key": p["principal_key"], "role_name": p["role_name"],
         "kind": p["kind"], "n_events": p["n_events"], "source": "ueba4"}
        for p in ueba4_nhi_list
    ] + [
        {"principal_key": p["principal_key"], "role_name": p["role_name"],
         "kind": p["kind"], "n_events": p["n_events"], "source": "flaws"}
        for p in nhi_rows
    ]

    X_combined = log_idf_l2(M_combined)
    k_range_c = range(2, min(21, n_combined))
    sp_c = spectral_eigengap(X_combined, n_neighbors=8)
    sil_kc, ch_kc = ward_kbest(X_combined, k_range_c)
    hd_c = hdbscan_count(X_combined)
    hd_str_c = ",".join(str(hd_c[k]["n_clusters"]) for k in hd_c if "n_clusters" in hd_c.get(k, {}))
    print(f"  HDBSCAN[2,3,4]: {hd_str_c}")
    print(f"  spectral k*:    {sp_c.get('k_eigengap','err')}")
    print(f"  sil k*:         {sil_kc}   CH k*: {ch_kc}")

    combined_result = {
        "n_total": n_combined,
        "n_ueba4": len(ueba4_nhi_list),
        "n_flaws": n_nhi,
        "dim": int(M_combined.shape[1]),
        "hdbscan": hd_c,
        "spectral": sp_c,
        "sil_k": sil_kc,
        "ch_k": ch_kc,
    }
    k_nat_c = sp_c.get("k_eigengap")
    if k_nat_c and k_nat_c < n_combined:
        sig_c = cluster_signature(k_nat_c, X_combined, combined_principals, M_combined, inv_combined_t)
        combined_result["signatures_at_k_nat"] = sig_c
        print(f"\n=== Combined signatures k={k_nat_c} ===")
        for cid, c in sig_c.items():
            src_marks = [f"{m['principal_key'][:45]}[{m['source'][0]}]" for m in
                         [combined_principals[i] for i in
                          [int(x) for x in range(len(combined_principals))
                           if AgglomerativeClustering(n_clusters=k_nat_c, linkage="ward").fit_predict(X_combined)[x] == int(cid)]]]
            print(f"  C{cid} (n={c['n']}): actions={', '.join(c['top_actions'][:4])}")
            print(f"    members: {', '.join(c['members'][:6])}")

    final = {"flaws_only": flaws_result, "combined": combined_result}
    out_path = OUT / "flaws_clusters.json"
    out_path.write_text(json.dumps(final, indent=2, default=str))
    print(f"\nartifacts: {out_path}")


if __name__ == "__main__":
    main()
