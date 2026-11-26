"""
Build action-keyed pool of real requestParameters from the consolidated raw
CloudTrail dump.

For each distinct eventName we reservoir-sample up to N payloads (raw
requestParameters dict, as observed). The pool is consumed by
the scenario generators to attach realistic payloads to synthetic events.

Output: data/payload_pool.json
  {
    "<action>": [<requestParameters dict>, ...],   # up to N samples
    ...
  }

NULL / missing requestParameters are recorded as {} so the consumer can
distinguish "read-only with no payload" from "action unseen in real data".

Why real-not-synthetic:
  synthetic payload templates leak detector-favorable artifacts, so the
  payloads come from the observed traffic distribution.
"""
from __future__ import annotations
import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path("/path/to/repo")
RAW = ROOT / "data" / "cloudtrail_consolidated.jsonl"
OUT = ROOT / "data" / "payload_pool.json"

# Per-action reservoir size. 100 covers payload key/value diversity for almost
# every action we observe (most actions have <10 distinct rp_keys patterns).
N_PER_ACTION = 100

# Drop payloads that serialize larger than this (RunInstances userData etc.
# can be > 100KB; we keep modal payloads, not adversarial outliers).
MAX_PAYLOAD_BYTES = 4096

# Trim eventName versioning suffix (e.g., ListFunctions20150331 → ListFunctions)
VERSION_SUFFIX = re.compile(r"\d{8}(v\d+)?$")


def normalize_action(name: str) -> str:
    return VERSION_SUFFIX.sub("", name)


def main():
    if not RAW.exists():
        print(f"ERROR: {RAW} not found", file=sys.stderr)
        sys.exit(1)

    rng = random.Random(42)
    reservoirs: dict[str, list] = defaultdict(list)
    counts: dict[str, int] = defaultdict(int)  # total seen per action

    n_lines = 0
    n_kept = 0
    n_skipped_large = 0
    n_missing_rp = 0

    print(f"Scanning {RAW} ...")
    with RAW.open() as f:
        for line in f:
            n_lines += 1
            if n_lines % 1_000_000 == 0:
                print(f"  {n_lines:>10,} events, {sum(len(v) for v in reservoirs.values()):>7,} payloads kept "
                      f"across {len(reservoirs)} actions")
            try:
                e = json.loads(line)
            except Exception:
                continue
            a = e.get("eventName")
            if not a:
                continue
            a = normalize_action(a)
            counts[a] += 1

            rp = e.get("requestParameters")
            if rp is None:
                payload = {}
                n_missing_rp += 1
            elif not isinstance(rp, dict):
                # Some records may have non-dict requestParameters; coerce.
                payload = {"_raw": str(rp)[:200]}
            else:
                payload = rp

            # Size guard
            try:
                enc = json.dumps(payload, default=str)
            except Exception:
                continue
            if len(enc) > MAX_PAYLOAD_BYTES:
                n_skipped_large += 1
                continue

            # Reservoir sampling: keep first N, then replace with prob N/i
            bucket = reservoirs[a]
            if len(bucket) < N_PER_ACTION:
                bucket.append(payload)
                n_kept += 1
            else:
                j = rng.randrange(counts[a])
                if j < N_PER_ACTION:
                    bucket[j] = payload

    print(f"\nDone. {n_lines:,} events parsed.")
    print(f"  distinct actions: {len(reservoirs)}")
    print(f"  total samples kept: {sum(len(v) for v in reservoirs.values()):,}")
    print(f"  payloads dropped (oversize): {n_skipped_large:,}")
    print(f"  events with null requestParameters: {n_missing_rp:,}")

    # Order by frequency for readability
    out = {
        "generated_from": str(RAW),
        "n_per_action_cap": N_PER_ACTION,
        "max_payload_bytes": MAX_PAYLOAD_BYTES,
        "action_total_counts": dict(sorted(counts.items(), key=lambda x: -x[1])),
        "payloads": {a: reservoirs[a] for a in sorted(reservoirs, key=lambda x: -counts[x])},
    }
    OUT.write_text(json.dumps(out, default=str))
    print(f"\nSaved payload pool → {OUT}")


if __name__ == "__main__":
    main()
