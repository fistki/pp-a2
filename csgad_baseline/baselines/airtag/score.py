"""AIRTAG per-event scoring.

Per spec/03_airtag_spec.md §4.5:
  score = -ocsvm.decision_function(scaler.transform(bert_embed(serialize(event))))

Larger score = more anomalous (we negate OC-SVM's decision_function so that
outliers get higher scores).
"""
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np

from .embed import embed_texts
from .serialize import serialize_event


def load_ocsvm_bundle(joblib_path: Path) -> dict:
    """Load the ocsvm + scaler bundle saved by fit_ocsvm.py."""
    return joblib.load(joblib_path)


def score_events_for_nhi(
    events: list[dict],
    bundle: dict,
    model,
    tokenizer,
    *,
    max_seq_length: int = 256,
    batch_size: int = 64,
    device: str = "cuda",
) -> np.ndarray:
    """Score a list of event dicts.

    Returns (n,) ndarray of per-event anomaly scores (higher = more anomalous).
    """
    if not events:
        return np.empty(0, dtype=np.float64)
    texts = [serialize_event(e) for e in events]
    X = embed_texts(texts, model, tokenizer,
                    max_seq_length=max_seq_length,
                    batch_size=batch_size, device=device)
    X_std = bundle["scaler"].transform(X)
    decision = bundle["ocsvm"].decision_function(X_std)   # higher = more inlier
    return -decision.astype(np.float64)                   # negate for AUROC
