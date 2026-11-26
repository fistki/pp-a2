"""Per-event scoring for a trained DeepCASE ContextBuilder.

Score formula (spec §2):
    score(i) = 1 - P(observed_action_i | last T_ctx events)

The probability is read from the model's softmax over the action vocab.
For the first T_ctx positions of a stream, the context is back-filled from
the per-NHI training tail (saved during train.py as train_tails.npz).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "third_party" / "deepcase"))
from deepcase.context_builder import ContextBuilder  # type: ignore


def load_model(
    ckpt_path: Path,
    input_size: int,
    hidden_size: int = 256,
    T_ctx: int = 10,
    device: str = "mps",
) -> ContextBuilder:
    """Rebuild a ContextBuilder and load weights from a train.py-saved ckpt."""
    model = ContextBuilder(
        input_size=input_size,
        output_size=input_size,
        hidden_size=hidden_size,
        num_layers=1,
        max_length=T_ctx,
        bidirectional=False,
        LSTM=True,
    ).to(device)
    blob = torch.load(ckpt_path, map_location=device, weights_only=False)
    model.load_state_dict(blob["model_state"])
    model.eval()
    return model


@torch.no_grad()
def score_stream(
    model: ContextBuilder,
    stream_ids: np.ndarray,           # (N,) int — already vocab-encoded
    train_tail: np.ndarray,           # (T_ctx,) int — boundary context
    T_ctx: int = 10,
    device: str = "mps",
    batch_size: int = 1024,
) -> np.ndarray:
    """Return shape-(N,) float array of per-event scores in [0, 1].

    Score = 1 - P(observed_action | T_ctx-length context).

    The context for position i is `(train_tail + stream_ids[:i])[-T_ctx:]`.
    """
    n = len(stream_ids)
    if n == 0:
        return np.empty(0, dtype=np.float64)
    assert train_tail.shape == (T_ctx,), f"train_tail shape {train_tail.shape}"

    # Build full prefix = tail + stream
    prefix = np.concatenate([train_tail.astype(np.int64),
                             stream_ids.astype(np.int64)])
    # contexts[i] = prefix[i : i+T_ctx]; targets[i] = prefix[i+T_ctx]
    # i ranges 0..n-1 → contexts shape (n, T_ctx), targets shape (n,)
    view = np.lib.stride_tricks.sliding_window_view(prefix, T_ctx)[:n]
    contexts = np.ascontiguousarray(view, dtype=np.int64)
    targets = stream_ids.astype(np.int64)

    scores = np.empty(n, dtype=np.float64)
    for start in range(0, n, batch_size):
        end = min(start + batch_size, n)
        X = torch.as_tensor(contexts[start:end]).contiguous().to(device)
        if device == "mps":
            torch.mps.synchronize()
        conf, _ = model(X, steps=1)
        # conf is (B, 1, V) log-probs
        logp = conf[:, 0]  # (B, V)
        # gather target log-probs
        tgt = torch.as_tensor(targets[start:end], dtype=torch.long, device=device)
        tgt_logp = logp.gather(1, tgt.unsqueeze(1)).squeeze(1)
        p = torch.exp(tgt_logp)
        scores[start:end] = (1.0 - p).detach().cpu().numpy()
    return scores


def load_train_tails(npz_path: Path) -> dict[str, np.ndarray]:
    """Load per-NHI training-tail arrays saved by train.py."""
    blob = np.load(npz_path, allow_pickle=False)
    return {k: blob[k] for k in blob.files}
