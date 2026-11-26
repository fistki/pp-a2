"""TPP-3S adapter: CloudTrail JSONL streams → (arrival_times, marks) per NHI.

Native input per spec/02_shchur_3s_spec.md §3: action only. Resource ARN,
payload, errorCode are dropped at adapter input. Same vocab as DeepCASE
adapter (sanity check #1: byte-identical action_vocab.json).

Time handling (revised 2026-05-16 after NaN diagnosis): we apply
**log(1 + Δt_raw_seconds)** per spec §3.2 so that the Weibull
log_hazard/log_survival operate on a tight, well-behaved scale. CloudTrail
Δt spans 0.01s..10^5s (5 orders of magnitude); raw Δt feeds NaN into
Weibull within ~25 epochs. The RNN's own internal log() in get_context
operates on these log-transformed inter-times — that's intended: the RNN
sees a doubly-log-transformed feature for the gate input, which is fine
as a feature, while the Weibull operates on log-time so its
log_hazard = log_scale + log_shape + (k-1)*log(Δt_log) stays bounded.

arrival_times produced by this adapter are in LOG-TIME (cumulative sum
of log(1 + Δt)). Physical seconds are not preserved past this point;
all downstream TPP computation (train.py, score.py) operates in log-time.
Rescaled spacings remain valid GoF statistics under any monotonic time
reparametrization.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator

import numpy as np


def safe_short(pk: str) -> str:
    """NHI-id → filename-safe short name."""
    return pk.split("/")[-1].replace(":", "_").replace("@", "_")


def parse_t(t_iso: str) -> float:
    """Parse ISO-8601 timestamp to Unix seconds."""
    from datetime import datetime
    return datetime.fromisoformat(t_iso.replace("Z", "+00:00")).timestamp()


def iter_jsonl(path: Path) -> Iterator[dict]:
    with path.open() as f:
        for line in f:
            yield json.loads(line)


# ----------------------------------------------------------------------------
# Vocab — must be byte-identical to deepcase_adapter's action_vocab.json
# ----------------------------------------------------------------------------

def build_action_vocab(
    train_dir: Path,
    min_count: int = 1,
) -> tuple[dict[str, int], int]:
    """Scan all events_train_*.jsonl under train_dir, build action→int vocab.

    Returns (vocab, unk_id). UNK id is len(vocab); RecurrentTPP must be
    constructed with num_marks = len(vocab) + 1.
    """
    from collections import Counter
    counts: Counter[str] = Counter()
    for p in sorted(train_dir.glob("events_train_*.jsonl")):
        for rec in iter_jsonl(p):
            counts[rec["a"]] += 1
    actions = sorted(a for a, c in counts.items() if c >= min_count)
    vocab = {a: i for i, a in enumerate(actions)}
    unk_id = len(vocab)
    return vocab, unk_id


# ----------------------------------------------------------------------------
# Per-NHI stream encoding
# ----------------------------------------------------------------------------

def encode_nhi_stream(
    events: list[tuple[float, str]],
    vocab: dict[str, int],
    unk_id: int,
    log_time: bool = True,
) -> dict[str, np.ndarray]:
    """events: list of (unix_seconds, action_str), in any order.

    Returns:
      arrival_times      : (n,) float64 — cumulative log(1 + Δt_seconds) when
                                            log_time=True; else raw seconds
                                            relative to first event
      marks              : (n,) int64
      t_max              : float — last arrival + 1.0 buffer (in transformed
                                    time scale)
      t0_unix            : float — absolute Unix-second timestamp of the
                                    first event (kept for joining back)
      arrival_times_raw  : (n,) float64 — raw seconds relative to first event
                                            (always present for reference)
    """
    if not events:
        return {
            "arrival_times": np.empty(0, dtype=np.float64),
            "arrival_times_raw": np.empty(0, dtype=np.float64),
            "marks": np.empty(0, dtype=np.int64),
            "t_max": np.float64(0.0),
            "t0_unix": np.float64(0.0),
        }
    events = sorted(events, key=lambda x: x[0])
    t0 = events[0][0]
    raw = np.array([e[0] - t0 for e in events], dtype=np.float64)
    marks = np.array([vocab.get(e[1], unk_id) for e in events], dtype=np.int64)
    time_scale = 1.0
    if log_time:
        # log(1 + Δt) on inter-event times, then per-NHI scale-normalize so
        # the model sees O(1) inter-times regardless of NHI's time scale.
        # CloudTrail Δt spans 5 orders of magnitude across NHIs (appx
        # bursts at ms vs. RDS minutes); per-NHI division by mean(log1p(Δt))
        # keeps Weibull fits stable.
        dt_raw = np.diff(raw, prepend=0.0)
        dt_log = np.log1p(np.clip(dt_raw, 0.0, None))
        # Skip the first (dt=0 by construction) when computing the scale.
        positives = dt_log[1:][dt_log[1:] > 0]
        time_scale = float(positives.mean()) if len(positives) > 0 else 1.0
        if not np.isfinite(time_scale) or time_scale <= 0:
            time_scale = 1.0
        # Normalize then add a small floor so no inter-time is exactly zero
        # (Weibull density at x=0 with shape>1 is +inf → NaN gradient).
        dt_norm = dt_log / time_scale + 1e-3
        arr = np.cumsum(dt_norm)
    else:
        arr = raw
    t_max = float(arr[-1] + 1.0)
    return {
        "arrival_times": arr,
        "arrival_times_raw": raw,
        "marks": marks,
        "t_max": np.float64(t_max),
        "t0_unix": np.float64(t0),
        "time_scale": np.float64(time_scale),
    }


def encode_train_streams(
    train_dir: Path,
    vocab: dict[str, int],
    unk_id: int,
) -> dict[str, dict]:
    """For each events_train_*.jsonl, return {nhi_short: encoded_dict}."""
    out: dict[str, dict] = {}
    for p in sorted(train_dir.glob("events_train_*.jsonl")):
        short = p.stem.replace("events_train_", "")
        pairs = []
        for rec in iter_jsonl(p):
            t = rec["t"]
            t_unix = parse_t(t) if isinstance(t, str) else float(t)
            pairs.append((t_unix, rec["a"]))
        out[short] = encode_nhi_stream(pairs, vocab, unk_id)
    return out


def encode_event_list(
    events: list[dict],
    vocab: dict[str, int],
    unk_id: int,
    action_key: str = "a",
    time_key: str = "t",
) -> dict[str, np.ndarray]:
    """Encode an arbitrary event list (already loaded). Same output shape as
    encode_nhi_stream. action_key/time_key handle the v2 vs scenario field
    name differences (a/t vs action/t_iso).
    """
    pairs = []
    for e in events:
        a = e.get(action_key, "")
        t = e.get(time_key, "")
        if not isinstance(t, (int, float)):
            t = parse_t(t) if t else 0.0
        pairs.append((float(t), a))
    return encode_nhi_stream(pairs, vocab, unk_id)


# ----------------------------------------------------------------------------
# Windowing — chunk long sequences for fixed-length batched training
# ----------------------------------------------------------------------------

def chunk_stream(
    stream: dict,
    max_seq_len: int = 1024,
    stride: int | None = None,
) -> list[dict]:
    """Slide a max_seq_len-event window across one NHI's stream.

    stride defaults to max_seq_len // 2 (50% overlap for training).
    For test-time scoring, pass stride=max_seq_len (no overlap).

    Each chunk's arrival_times are re-zeroed (relative to chunk start).
    """
    arr = stream["arrival_times"]
    marks = stream["marks"]
    n = len(arr)
    if n == 0:
        return []
    if stride is None:
        stride = max(1, max_seq_len // 2)

    chunks: list[dict] = []
    start = 0
    while start < n:
        end = min(start + max_seq_len, n)
        c_arr = arr[start:end].astype(np.float64)
        c_marks = marks[start:end].astype(np.int64)
        c0 = c_arr[0]
        c_arr_rel = c_arr - c0
        c_tmax = float(c_arr_rel[-1] + 1.0)
        chunks.append({
            "arrival_times": c_arr_rel,
            "marks": c_marks,
            "t_max": np.float64(c_tmax),
        })
        if end == n:
            break
        start += stride
    return chunks


def to_sequence_list(chunks: list[dict]):
    """Convert chunk dicts to upstream Sequence objects (deferred import to
    keep adapter.py importable without torch when only build_action_vocab
    is needed for vocab parity checks).
    """
    import sys
    from pathlib import Path as _P
    sys.path.insert(0, str(_P(__file__).resolve().parent / "third_party"))
    from anomaly_tpp.data import Sequence  # type: ignore
    return [
        Sequence(
            arrival_times=c["arrival_times"],
            t_max=float(c["t_max"]),
            marks=c["marks"],
        ).float()
        for c in chunks
    ]


# ----------------------------------------------------------------------------
# Persistence
# ----------------------------------------------------------------------------

def save_vocab(vocab: dict[str, int], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(vocab, indent=2, sort_keys=True))


def load_vocab(path: Path) -> tuple[dict[str, int], int]:
    vocab = json.loads(path.read_text())
    return vocab, len(vocab)


# ----------------------------------------------------------------------------
# Self-test (run as: python -m csgad_baseline.baselines.tpp_3s.adapter)
# ----------------------------------------------------------------------------

def _self_test():
    """Quick smoke: build vocab on a small subset, encode 1 NHI, chunk."""
    import time
    candidate_roots = [
        Path("/path/to/repo"),
        Path("/path/to/work"),
    ]
    root = next((r for r in candidate_roots if (r / "output").exists()), None)
    if root is None:
        print("self-test: no data root found, skipping")
        return
    train_dir = root / "output" / "sub_nhi_check" / "all_nhi_v2"
    t0 = time.time()
    vocab, unk_id = build_action_vocab(train_dir)
    print(f"vocab: {len(vocab)} actions (unk_id={unk_id})  "
          f"({time.time()-t0:.1f}s)")
    t0 = time.time()
    streams = encode_train_streams(train_dir, vocab, unk_id)
    print(f"streams: {len(streams)} NHIs  "
          f"({time.time()-t0:.1f}s)")
    sizes = sorted(((len(s["arrival_times"]), name)
                    for name, s in streams.items()))
    print(f"  smallest: {sizes[0]}  largest: {sizes[-1]}")
    # Chunk one big stream as sanity
    short = "service-role-ecs"
    if short in streams:
        chunks = chunk_stream(streams[short], max_seq_len=1024)
        print(f"  {short} → {len(chunks)} chunks of <= 1024 events")
    # Cross-check with deepcase vocab if available
    candidate_dc_vocab = list(
        (root / "csgad_baseline" / "baselines" / "deepcase_adapter"
         / "artifacts").glob("run_*/action_vocab.json"))
    if candidate_dc_vocab:
        dc_vocab, _ = load_vocab(candidate_dc_vocab[0])
        same = vocab == dc_vocab
        print(f"  vocab byte-equal with DeepCASE? {same}  "
              f"({candidate_dc_vocab[0].name})")


if __name__ == "__main__":
    _self_test()
