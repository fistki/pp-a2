"""
Pre-check 1+2: Extract distinct principals × event_name from raw CloudTrail.

Single streaming pass over data/cloudtrail_consolidated.jsonl.
Collects:
  - per-principal action frequency (sparse)
  - per-principal metadata (type, first/last seen, source IP set, region set, AssumeRole signals)
  - global stats (type distribution, principal-arn shapes)

NHI vs human classification is applied AFTER aggregation so the rule can be
revised without re-reading 8GB.

Principal identity key (resolution priority):
  1. userIdentity.sessionContext.sessionIssuer.arn   (AssumedRole — true NHI/role)
  2. userIdentity.arn                                (IAMUser, Root)
  3. userIdentity.invokedBy or "AWSService:" + eventSource (AWSService)
  4. fall back to type:principalId

Outputs (all under /path/to/repo/data/):
  - principals.parquet          : per-principal aggregate row
  - action_matrix.npz           : sparse CSR (principals × actions), with row/col indices
  - principal_index.json        : principal_key -> row_idx
  - action_index.json           : event_name -> col_idx
  - profile.json                : global counters / type distribution
"""
from __future__ import annotations

import gzip
import io
import json
import os
import sys
import time
from collections import defaultdict, Counter
from pathlib import Path

DATA = Path("/path/to/repo/data/cloudtrail_consolidated.jsonl")
OUT = Path("/path/to/repo/data")
OUT.mkdir(parents=True, exist_ok=True)

# ---------- principal key resolution ----------

def resolve_principal_key(ui: dict, event_source: str) -> tuple[str, str, str]:
    """Return (principal_key, principal_kind, role_name_if_any).

    principal_kind ∈ {"IAMUser","Root","AssumedRole","AWSService","FederatedUser",
                       "WebIdentityUser","SAMLUser","Unknown"}
    principal_key is the *stable identity*:
      - AssumedRole  → sessionIssuer.arn (the role itself, NOT per-session ARN)
      - IAMUser      → ui.arn
      - Root         → ui.arn (or accountId)
      - AWSService   → "service:" + (invokedBy or eventSource)
      - others       → ui.arn or type:principalId
    """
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


# ---------- aggregator ----------

class Aggregator:
    __slots__ = (
        "principals", "actions",
        "p_actions", "p_meta",
        "type_counts", "n_events", "n_assume_role",
        "n_skipped",
    )

    def __init__(self):
        # principal_key -> col_idx (we're storing rows by principal eventually)
        self.principals: dict[str, int] = {}
        self.actions: dict[str, int] = {}
        # principal_key -> Counter(action -> count)
        self.p_actions: dict[str, Counter] = defaultdict(Counter)
        # principal_key -> dict of metadata
        self.p_meta: dict[str, dict] = {}
        self.type_counts: Counter = Counter()
        self.n_events = 0
        self.n_assume_role = 0
        self.n_skipped = 0

    def add(self, ev: dict):
        self.n_events += 1
        ui = ev.get("userIdentity") or {}
        es = ev.get("eventSource") or ""
        en = ev.get("eventName") or ""
        if not en:
            self.n_skipped += 1
            return

        pkey, pkind, role_name = resolve_principal_key(ui, es)
        self.type_counts[pkind] += 1
        if en in ("AssumeRole", "AssumeRoleWithSAML", "AssumeRoleWithWebIdentity"):
            self.n_assume_role += 1

        self.p_actions[pkey][en] += 1
        if pkey not in self.p_meta:
            self.p_meta[pkey] = {
                "kind": pkind,
                "role_name": role_name,
                "arn_sample": ui.get("arn") or "",
                "principal_id_sample": ui.get("principalId") or "",
                "account_id": ui.get("accountId") or "",
                "first_event": ev.get("eventTime") or "",
                "last_event": ev.get("eventTime") or "",
                "active_dates": set(),
                "source_ips": set(),
                "regions": set(),
                "event_sources": set(),
                "user_agents_sample": set(),
                "n_events": 0,
                "n_readonly": 0,
                "n_mgmt": 0,
                "n_data": 0,
                "n_console_creds": 0,
            }
        m = self.p_meta[pkey]
        et = ev.get("eventTime") or ""
        if et:
            if et < m["first_event"] or not m["first_event"]:
                m["first_event"] = et
            if et > m["last_event"]:
                m["last_event"] = et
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
        ec = ev.get("eventCategory") or ""
        if ec == "Management":
            m["n_mgmt"] += 1
        elif ec == "Data":
            m["n_data"] += 1
        if ev.get("sessionCredentialFromConsole") in ("true", True):
            m["n_console_creds"] += 1


# ---------- main ----------

def main():
    agg = Aggregator()
    t0 = time.time()
    last_log = t0
    lines = 0
    parse_err = 0

    print(f"[{time.strftime('%H:%M:%S')}] streaming {DATA}", flush=True)
    with open(DATA, "r", encoding="utf-8") as f:
        for line in f:
            lines += 1
            try:
                ev = json.loads(line)
            except Exception:
                parse_err += 1
                continue
            agg.add(ev)
            if lines % 200_000 == 0:
                now = time.time()
                rate = lines / max(now - t0, 1e-3)
                if now - last_log > 5:
                    print(
                        f"[{time.strftime('%H:%M:%S')}] "
                        f"lines={lines:,}  events={agg.n_events:,}  "
                        f"principals={len(agg.p_actions):,}  "
                        f"types={dict(agg.type_counts.most_common(6))}  "
                        f"rate={rate:,.0f}/s",
                        flush=True,
                    )
                    last_log = now

    elapsed = time.time() - t0
    print(
        f"[{time.strftime('%H:%M:%S')}] DONE  lines={lines:,}  events={agg.n_events:,}  "
        f"parse_err={parse_err:,}  principals={len(agg.p_actions):,}  "
        f"actions={len(set().union(*[c.keys() for c in agg.p_actions.values()]) ) if agg.p_actions else 0:,}  "
        f"elapsed={elapsed:,.1f}s",
        flush=True,
    )

    # Build action vocabulary (every action that occurred)
    all_actions = set()
    for c in agg.p_actions.values():
        all_actions.update(c.keys())
    actions_sorted = sorted(all_actions)
    action_index = {a: i for i, a in enumerate(actions_sorted)}

    # Rank principals by total events, descending — gives stable canonical order
    principal_totals = sorted(
        agg.p_actions.items(), key=lambda kv: -sum(kv[1].values())
    )
    principal_index = {p: i for i, (p, _) in enumerate(principal_totals)}

    # Build sparse CSR principals × actions
    import numpy as np
    from scipy import sparse

    rows, cols, vals = [], [], []
    for p, c in agg.p_actions.items():
        ri = principal_index[p]
        for a, n in c.items():
            rows.append(ri); cols.append(action_index[a]); vals.append(n)
    M = sparse.csr_matrix(
        (np.asarray(vals, dtype=np.int64),
         (np.asarray(rows, dtype=np.int64), np.asarray(cols, dtype=np.int64))),
        shape=(len(principal_index), len(action_index)),
    )
    sparse.save_npz(OUT / "action_matrix.npz", M)
    (OUT / "principal_index.json").write_text(json.dumps(principal_index, indent=0))
    (OUT / "action_index.json").write_text(json.dumps(action_index, indent=0))

    # Per-principal aggregate row → JSONL (sets converted to lists/sizes)
    with open(OUT / "principals.jsonl", "w") as f:
        for p, _ in principal_totals:
            m = agg.p_meta[p]
            row = {
                "principal_key": p,
                "row_idx": principal_index[p],
                "kind": m["kind"],
                "role_name": m["role_name"],
                "arn_sample": m["arn_sample"],
                "principal_id_sample": m["principal_id_sample"],
                "account_id": m["account_id"],
                "first_event": m["first_event"],
                "last_event": m["last_event"],
                "active_days": len(m["active_dates"]),
                "source_ip_count": len(m["source_ips"]),
                "source_ips_sample": list(m["source_ips"])[:8],
                "region_count": len(m["regions"]),
                "regions": sorted(m["regions"]),
                "event_source_count": len(m["event_sources"]),
                "event_sources_sample": sorted(m["event_sources"])[:24],
                "user_agents_sample": list(m["user_agents_sample"]),
                "n_events": m["n_events"],
                "n_readonly": m["n_readonly"],
                "n_mgmt": m["n_mgmt"],
                "n_data": m["n_data"],
                "n_console_creds": m["n_console_creds"],
                "n_distinct_actions": len(agg.p_actions[p]),
                "top_actions": agg.p_actions[p].most_common(20),
            }
            f.write(json.dumps(row) + "\n")

    profile = {
        "data_file": str(DATA),
        "n_lines": lines,
        "n_events_aggregated": agg.n_events,
        "n_parse_err": parse_err,
        "n_principals": len(agg.p_actions),
        "n_actions": len(action_index),
        "type_counts": dict(agg.type_counts.most_common()),
        "n_assume_role_events": agg.n_assume_role,
        "n_skipped_no_event_name": agg.n_skipped,
        "elapsed_seconds": elapsed,
    }
    (OUT / "profile.json").write_text(json.dumps(profile, indent=2))
    print(f"[{time.strftime('%H:%M:%S')}] artifacts written under {OUT}")


if __name__ == "__main__":
    main()
