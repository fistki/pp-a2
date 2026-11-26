"""AIRTAG event serialization: CloudTrail JSON → deterministic text.

Per spec/03_airtag_spec.md §3.2:
  event_text = "act={a}  res={normalize(r)}  err={e or 'OK'}  " + flatten(rp)

Where:
- `a` = action name
- `r` = resource id (our data uses short "service:resource_id" not full ARN)
- `e` = errorCode (empty string in source → 'OK' in text)
- `rp` = requestParameters dict (recursively flattened)

Numeric IDs and UUIDs are collapsed to <ID> / <UUID> to avoid tokenization
explosion across instance ids, request ids, etc.

Sanity #1: sha256(text) must be byte-deterministic for same input.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Iterator, Iterable


# ----------------------------------------------------------------------------
# Normalization regexes
# ----------------------------------------------------------------------------

_RE_AWS_ACCT  = re.compile(r"\b\d{12}\b")
_RE_UUID      = re.compile(
    r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
_RE_LONG_HEX  = re.compile(r"\b[0-9a-fA-F]{16,}\b")
_RE_INSTANCE  = re.compile(r"\bi-[0-9a-fA-F]{8,17}\b")
_RE_VOLUME    = re.compile(r"\bvol-[0-9a-fA-F]{8,17}\b")
_RE_SNAPSHOT  = re.compile(r"\bsnap-[0-9a-fA-F]{8,17}\b")
_RE_AMI       = re.compile(r"\bami-[0-9a-fA-F]{8,17}\b")
_RE_REQ_ID    = re.compile(r"\b[0-9a-fA-F]{8,}-\d{6,}\b")
_RE_IP        = re.compile(
    r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")
_RE_LONG_NUM  = re.compile(r"\b\d{8,}\b")


def normalize_text(s: str) -> str:
    """Collapse high-cardinality literals to sentinels.

    Order matters: more specific patterns first.
    """
    if not s:
        return s
    s = _RE_UUID.sub("<UUID>", s)
    s = _RE_INSTANCE.sub("<INSTANCE>", s)
    s = _RE_VOLUME.sub("<VOLUME>", s)
    s = _RE_SNAPSHOT.sub("<SNAPSHOT>", s)
    s = _RE_AMI.sub("<AMI>", s)
    s = _RE_REQ_ID.sub("<REQID>", s)
    s = _RE_IP.sub("<IP>", s)
    s = _RE_AWS_ACCT.sub("<ACCT>", s)
    s = _RE_LONG_HEX.sub("<HEX>", s)
    s = _RE_LONG_NUM.sub("<NUM>", s)
    return s


# ----------------------------------------------------------------------------
# Resource normalization (the `r` field in our schema)
# ----------------------------------------------------------------------------

def normalize_arn(r: str) -> str:
    """Our data uses 'service:resource_id' short form, not full ARN.
    Normalize the resource_id portion with normalize_text. Empty → '-'.
    """
    if not r:
        return "-"
    return normalize_text(r)


# ----------------------------------------------------------------------------
# Params flatten
# ----------------------------------------------------------------------------

_MAX_STR_LEN = 64


def flatten_params(d, prefix: str = "") -> str:
    """Recursive dot-path flatten of a requestParameters tree.

    - dict: recurse with key appended
    - list: emit `prefix=v1,v2,...` (string-joined, each value normalize_text'd)
    - scalar (str/int/float/bool/None): emit `prefix=value` (truncated)
    - None or empty: ''

    Returns a single space-separated string.
    """
    if d is None or d == "" or d == {} or d == []:
        return ""
    if isinstance(d, str):
        # Sometimes rp comes as a JSON-encoded string
        try:
            parsed = json.loads(d)
            if isinstance(parsed, (dict, list)):
                return flatten_params(parsed, prefix)
        except (json.JSONDecodeError, TypeError):
            pass
        return f"{prefix}={normalize_text(d[:_MAX_STR_LEN])}" if prefix else \
               normalize_text(d[:_MAX_STR_LEN])
    if isinstance(d, (int, float, bool)):
        v = "<NUM>" if isinstance(d, (int, float)) and abs(d) >= 1e8 else str(d)
        return f"{prefix}={v}" if prefix else v
    if isinstance(d, dict):
        parts: list[str] = []
        for k in sorted(d.keys()):
            sub_prefix = f"{prefix}.{k}" if prefix else str(k)
            piece = flatten_params(d[k], sub_prefix)
            if piece:
                parts.append(piece)
        return " ".join(parts)
    if isinstance(d, list):
        if not d:
            return ""
        # Render list values inline (truncate per-item)
        vals = []
        for x in d[:16]:                  # cap list length at 16 items
            if isinstance(x, (dict, list)):
                # nested: flatten with `[i]` index?  Simpler: skip the index,
                # treat each entry as if at the same level.
                sub = flatten_params(x, prefix)
                vals.append(sub)
            else:
                if isinstance(x, str):
                    vals.append(normalize_text(x[:_MAX_STR_LEN]))
                elif isinstance(x, (int, float, bool)):
                    vals.append("<NUM>" if isinstance(x, (int, float))
                                and abs(x) >= 1e8 else str(x))
                else:
                    vals.append(str(x))
        joined = ",".join(v for v in vals if v)
        return f"{prefix}={joined}" if prefix else joined
    return ""


# ----------------------------------------------------------------------------
# Event-level serializer
# ----------------------------------------------------------------------------

def serialize_event(rec: dict) -> str:
    """Produce a single deterministic text line from one event record.

    Source schema: {t, a, s, r, e, rp}. Timestamp `t` is intentionally dropped.
    """
    a = rec.get("a", "") or ""
    r = rec.get("r", "") or ""
    e = rec.get("e", "") or ""
    rp = rec.get("rp", {})
    parts = [
        f"act={a}",
        f"res={normalize_arn(r)}",
        f"err={e if e else 'OK'}",
    ]
    rp_flat = flatten_params(rp)
    if rp_flat:
        parts.append(rp_flat)
    return "  ".join(parts)


# ----------------------------------------------------------------------------
# Corpus serialization (events_train_*.jsonl → single text file)
# ----------------------------------------------------------------------------

def iter_jsonl(path: Path) -> Iterator[dict]:
    with path.open() as f:
        for line in f:
            yield json.loads(line)


def serialize_corpus(
    train_dir: Path,
    out_path: Path,
    progress_every: int = 250_000,
) -> tuple[int, str]:
    """Iterate every events_train_*.jsonl, serialize each event, write to
    out_path one line per event. Returns (n_events, sha256_first_1000).

    Order is event-file-by-event-file (sorted), event-by-event in file order.
    No timestamp sort (BERT MLM doesn't care; this keeps it streaming).
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    hasher = hashlib.sha256()
    hash_count = 0
    with out_path.open("w") as out:
        for jsonl in sorted(train_dir.glob("events_train_*.jsonl")):
            for rec in iter_jsonl(jsonl):
                line = serialize_event(rec)
                out.write(line + "\n")
                n += 1
                if hash_count < 1000:
                    hasher.update(line.encode("utf-8"))
                    hasher.update(b"\n")
                    hash_count += 1
                if progress_every and n % progress_every == 0:
                    print(f"  serialized {n:,} events", flush=True)
    return n, hasher.hexdigest()


def hash_sample(records: Iterable[dict], k: int = 1000) -> str:
    """sha256 of the concatenated serialization of the first k records.
    Used for cross-run reproducibility check (Sanity #1)."""
    hasher = hashlib.sha256()
    for i, rec in enumerate(records):
        if i >= k:
            break
        hasher.update(serialize_event(rec).encode("utf-8"))
        hasher.update(b"\n")
    return hasher.hexdigest()


# ----------------------------------------------------------------------------
# Self-test (and serialization_check.json producer)
# ----------------------------------------------------------------------------

def _self_test():
    """Build a small sample, verify determinism, print examples."""
    candidate_roots = [
        Path("/path/to/repo"),
        Path("/path/to/work"),
    ]
    root = next((r for r in candidate_roots if (r / "output").exists()), None)
    if root is None:
        print("self-test: no data root found, skipping")
        return
    train_dir = root / "output" / "sub_nhi_check" / "all_nhi_v2"
    sample_path = train_dir / "events_train_AWSAdministrator.jsonl"

    sample_recs = []
    for i, rec in enumerate(iter_jsonl(sample_path)):
        sample_recs.append(rec)
        if i >= 20:
            break

    print("=== sample serializations ===")
    for rec in sample_recs[:5]:
        line = serialize_event(rec)
        print(f"  ({len(line)} chars) {line[:200]}{'...' if len(line) > 200 else ''}")

    print()
    print("=== determinism check (sha256 of first 1000 from this file) ===")
    h1 = hash_sample(iter_jsonl(sample_path), k=1000)
    h2 = hash_sample(iter_jsonl(sample_path), k=1000)
    print(f"  pass1: {h1}")
    print(f"  pass2: {h2}")
    print(f"  match: {h1 == h2}")

    print()
    print("=== normalize_text examples ===")
    samples = [
        "arn:aws:iam::123456789012:role/foo",
        "i-03d878a55ba83ae38",
        "request-2025-08-01-13:07:07-abc12345-1234",
        "12345678-1234-1234-1234-1234567890ab",
        "10.0.123.45",
    ]
    for s in samples:
        print(f"  {s!r} → {normalize_text(s)!r}")


if __name__ == "__main__":
    _self_test()
