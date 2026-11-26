"""DeepCASE adapter: CloudTrail JSONL streams → integer action-ID windows.

Native input per spec/01_deepcase_spec.md: action only. Resource ARN,
payload, errorCode are dropped at adapter input. This is faithful to
DeepCASE's original IDS-alert input form (Van Ede et al., S&P 2022).

Vocab is built once over the full training corpus across all NHIs.
Test events with unseen actions map to a reserved UNK id (= vocab_size).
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
# Vocab
# ----------------------------------------------------------------------------

def build_action_vocab(
    train_dir: Path,
    min_count: int = 1,
) -> tuple[dict[str, int], int]:
    """Scan all events_train_*.jsonl under train_dir, build action→int vocab.

    Returns (vocab, unk_id). UNK id is len(vocab); embedding_one_hot
    must be configured with input_size = len(vocab) + 1.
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
# Stream encoding
# ----------------------------------------------------------------------------

def encode_train_streams(
    train_dir: Path,
    vocab: dict[str, int],
    unk_id: int,
) -> dict[str, np.ndarray]:
    """For each NHI, sort events by timestamp and emit int action-id array.

    Returns {nhi_short_name: ndarray of int32 ids, length = n_train_events_for_nhi}.
    """
    out: dict[str, np.ndarray] = {}
    for p in sorted(train_dir.glob("events_train_*.jsonl")):
        short = p.stem.replace("events_train_", "")
        recs = []
        for rec in iter_jsonl(p):
            recs.append((parse_t(rec["t"]), vocab.get(rec["a"], unk_id)))
        recs.sort(key=lambda x: x[0])
        if recs:
            out[short] = np.array([r[1] for r in recs], dtype=np.int32)
    return out


def encode_event_list(
    events: list[dict],
    vocab: dict[str, int],
    unk_id: int,
    action_key: str = "a",
    time_key: str = "t",
) -> np.ndarray:
    """Encode an arbitrary event list (already loaded). Sorts by time, returns ids.

    `action_key`/`time_key` differ between v2 test events (a/t) and
    synthesized scenario events (action/t_iso). Caller provides the right keys.
    """
    pairs = []
    for e in events:
        a = e.get(action_key, "")
        t = e.get(time_key, "")
        if not isinstance(t, (int, float)):
            t = parse_t(t) if t else 0.0
        pairs.append((t, vocab.get(a, unk_id)))
    pairs.sort(key=lambda x: x[0])
    return np.array([p[1] for p in pairs], dtype=np.int32)


# ----------------------------------------------------------------------------
# Windowing
# ----------------------------------------------------------------------------

def to_context_target_windows(
    nhi_streams: dict[str, np.ndarray],
    T_ctx: int = 10,
) -> tuple[np.ndarray, np.ndarray]:
    """Slide a length-(T_ctx+1) window across each NHI's stream.

    Returns
    -------
    contexts : (N, T_ctx) int64 — each row is T_ctx preceding event ids
    targets  : (N, 1)     int64 — the event id immediately following

    Skips NHIs with fewer than T_ctx+1 events (no valid window possible).
    """
    ctx_blocks: list[np.ndarray] = []
    tgt_blocks: list[np.ndarray] = []
    for short, ids in nhi_streams.items():
        if len(ids) < T_ctx + 1:
            continue
        # Number of windows = len(ids) - T_ctx
        n = len(ids) - T_ctx
        # stride_tricks returns a non-contiguous view over the int32 array; on
        # MPS the upstream torch.as_tensor copy can read garbage from the
        # broadcast strides unless we materialize a contiguous int64 buffer.
        view = np.lib.stride_tricks.sliding_window_view(ids, T_ctx)[:n]
        ctx_blocks.append(np.ascontiguousarray(view, dtype=np.int64))
        tgt_blocks.append(np.ascontiguousarray(
            ids[T_ctx : T_ctx + n].reshape(-1, 1), dtype=np.int64))
    if not ctx_blocks:
        return (np.empty((0, T_ctx), dtype=np.int64),
                np.empty((0, 1), dtype=np.int64))
    return np.concatenate(ctx_blocks, axis=0), np.concatenate(tgt_blocks, axis=0)


def get_train_tails(
    nhi_streams: dict[str, np.ndarray],
    T_ctx: int = 10,
    unk_id: int = 0,
) -> dict[str, np.ndarray]:
    """Cache the trailing T_ctx events per NHI to use as the context for the
    first test events of that NHI. NHIs with fewer than T_ctx train events
    get left-padded with UNK.
    """
    tails: dict[str, np.ndarray] = {}
    for short, ids in nhi_streams.items():
        if len(ids) >= T_ctx:
            tails[short] = ids[-T_ctx:].copy().astype(np.int64)
        else:
            pad = np.full(T_ctx - len(ids), unk_id, dtype=np.int64)
            tails[short] = np.concatenate([pad, ids.astype(np.int64)])
    return tails


# ----------------------------------------------------------------------------
# Persistence
# ----------------------------------------------------------------------------

def save_vocab(vocab: dict[str, int], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(vocab, indent=2, sort_keys=True))


def load_vocab(path: Path) -> tuple[dict[str, int], int]:
    vocab = json.loads(path.read_text())
    return vocab, len(vocab)
