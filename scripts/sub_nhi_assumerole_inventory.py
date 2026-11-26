"""
AssumeRole / PassRole / GetSessionToken inventory.

Single pass over cloudtrail_consolidated.jsonl. Counts:
  - eventName distribution among delegation events
  - (source_principal → target_role) pairs
  - per-NHI delegation in/out degree
  - whether 29 normal NHIs participate as source or target
"""
import json
import time
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path("/path/to/repo")
RAW = ROOT / "data" / "cloudtrail_consolidated.jsonl"
SPLITS = ROOT / "data" / "per_nhi_splits.json"
OUT_DIR = ROOT / "output" / "sub_nhi_check" / "all_nhi"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Events of interest for delegation graph
# AssumeRole / AssumeRoleWithSAML / AssumeRoleWithWebIdentity → STS
# PassRole → IAM (granting role to a service)
# GetSessionToken (less interesting, but tracked)
DELEGATION_EVENTS = {
    "AssumeRole", "AssumeRoleWithSAML", "AssumeRoleWithWebIdentity",
    "PassRole", "iam:PassRole",
}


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


def extract_target_role(ev, event_name):
    """Best-effort extraction of the target role being assumed/passed."""
    rp = ev.get("requestParameters") or {}
    if event_name in ("AssumeRole", "AssumeRoleWithSAML", "AssumeRoleWithWebIdentity"):
        # roleArn in requestParameters
        for k in ("roleArn", "RoleArn"):
            if rp.get(k):
                return rp[k]
    if event_name == "PassRole":
        for k in ("roleArn", "RoleArn", "roleName", "RoleName"):
            if rp.get(k):
                return rp[k]
    # also check resources[]
    for r in ev.get("resources") or []:
        arn = r.get("ARN") or ""
        if ":role/" in arn:
            return arn
    return None


def main():
    splits = json.loads(SPLITS.read_text())["splits"]
    normal_pk_set = {pk for pk, v in splits.items() if v["status"] == "normal"}

    n_seen = 0
    n_delegation = 0
    eventname_dist = Counter()
    source_to_target = Counter()  # (source_pkey, target_role_arn) → count
    source_dist = Counter()
    target_dist = Counter()
    by_event_name = defaultdict(Counter)

    t0 = time.time()
    with RAW.open() as f:
        for line in f:
            n_seen += 1
            if n_seen % 2_000_000 == 0:
                print(f"  scanned {n_seen:,} delegation_kept={n_delegation:,}")
            try:
                ev = json.loads(line)
            except Exception:
                continue
            en = ev.get("eventName") or ""
            if en not in DELEGATION_EVENTS:
                continue
            n_delegation += 1
            eventname_dist[en] += 1

            ui = ev.get("userIdentity") or {}
            es = ev.get("eventSource") or ""
            src = resolve_principal_key(ui, es)
            tgt = extract_target_role(ev, en)
            source_dist[src] += 1
            if tgt:
                target_dist[tgt] += 1
                source_to_target[(src, tgt)] += 1
                by_event_name[en][(src, tgt)] += 1

    elapsed = time.time() - t0
    print(f"\nTotal scanned: {n_seen:,} in {elapsed:.0f}s")
    print(f"Delegation events: {n_delegation:,}")
    print(f"Event name distribution:")
    for en, c in eventname_dist.most_common():
        print(f"  {en}: {c:,}")

    # Top 20 (src, tgt) pairs
    print(f"\nTop 20 (source → target) pairs:")
    for (src, tgt), c in source_to_target.most_common(20):
        s_short = src.split("/")[-1] if "/" in src else src
        t_short = tgt.split("/")[-1] if "/" in tgt else tgt
        print(f"  {c:>8d}  {s_short[:40]:40s} → {t_short[:50]}")

    # NHI participation: how many of 22 normal NHIs appear as source / target?
    src_set = set(source_dist.keys())
    tgt_set = set(target_dist.keys())
    nhis_as_src = normal_pk_set & src_set
    nhis_as_tgt = normal_pk_set & tgt_set

    # Also: the normal NHIs may show up as targets via different ARN forms (e.g.,
    # service-linked role ARN). Check by comparing role names.
    normal_short_names = {pk.split("/")[-1] for pk in normal_pk_set}
    tgt_short_names = {t.split("/")[-1] for t in tgt_set if "/" in t}
    name_match = normal_short_names & tgt_short_names

    print(f"\nNHI participation:")
    print(f"  22 normal NHIs as src principal: {len(nhis_as_src)}")
    print(f"  22 normal NHIs as target role (exact ARN match): {len(nhis_as_tgt)}")
    print(f"  22 normal NHIs as target role (short-name match): {len(name_match)}")
    if name_match:
        for n in sorted(name_match):
            print(f"     · {n}")

    # Summarize unique target roles + unique sources
    print(f"\nUnique sources: {len(source_dist):,}")
    print(f"Unique targets: {len(target_dist):,}")
    print(f"Unique (src, tgt) edges: {len(source_to_target):,}")

    # Save ALL edges (not just top-20) for clustering use
    # Key by short-name for easy NHI lookup
    edges_by_target = defaultdict(list)
    for (s, t), c in source_to_target.items():
        t_short = t.rsplit("/", 1)[-1] if "/" in t else t
        edges_by_target[t_short].append({"source": s, "count": int(c)})
    # sort by count
    for t_short in edges_by_target:
        edges_by_target[t_short].sort(key=lambda x: -x["count"])

    out = {
        "n_total_events_scanned": n_seen,
        "n_delegation_events":    n_delegation,
        "eventname_distribution": dict(eventname_dist),
        "n_unique_sources":       len(source_dist),
        "n_unique_targets":       len(target_dist),
        "n_unique_edges":         len(source_to_target),
        "top_20_edges": [
            {"source": s, "target": t, "count": int(c)}
            for (s, t), c in source_to_target.most_common(20)
        ],
        "edges_by_target_short_name": dict(edges_by_target),
        "normal_nhis_as_src":     len(nhis_as_src),
        "normal_nhis_as_tgt_exact": len(nhis_as_tgt),
        "normal_nhis_as_tgt_name":  sorted(list(name_match)),
    }
    (OUT_DIR / "assumerole_inventory.json").write_text(json.dumps(out, indent=2))
    print(f"\nSaved: {OUT_DIR / 'assumerole_inventory.json'}")


if __name__ == "__main__":
    main()
