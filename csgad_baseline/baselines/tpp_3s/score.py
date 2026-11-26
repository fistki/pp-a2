"""Per-event scoring for a trained tpp_3s RecurrentTPP (Weibull mixture).

Two scoring variants per spec/02_shchur_3s_spec.md §2.3:
  - tpp_3s_nll  (alpha=0.0): -log p(t_i, a_i | h_i)  only
  - tpp_3s_full (alpha=0.5): NLL + alpha * |s_i - 2|  where s_i is the
    squared spacing-squared contribution to S_3 after time rescaling

Time rescaling note: we use the canonical CDF transform on inter-event time.
For Weibull, F(Δt) = 1 - exp(log_survival(Δt)). Under perfect calibration,
the rescaled inter-times -log(1 - F(Δt)) = -log_survival(Δt) form a unit
Poisson process. We use this directly as the rescaled spacing and compute
s_i = (rescaled_inter_time_i)^2.

w_i Jacobian: per design decision (2026-05-16 session), w_i = 1 (fixed).
The Jacobian factor is dropped.

Sequence-level S_3 (Sum of Squared Spacings) is also computed for the
record per spec §3.4 output schema.

Boundary context: for the first events of the test stream, the RNN must
have a warmed-up hidden state. We prepend the train tail (last K events
of the NHI's training stream, K = train_tail_len, default 1024) and
process the combined sequence; NLL/spacing are extracted for the test
portion only.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "third_party"))

from anomaly_tpp.data import Batch, Sequence  # type: ignore
from anomaly_tpp.models import RecurrentTPP  # type: ignore
from torch.distributions import Categorical


# ----------------------------------------------------------------------------
# Model load
# ----------------------------------------------------------------------------

def load_model(ckpt_path: Path, device: str = "cuda") -> RecurrentTPP:
    """Load a RecurrentTPP from a train.py-produced .pt blob."""
    blob = torch.load(ckpt_path, map_location=device, weights_only=False)
    model = RecurrentTPP(
        num_marks=blob["num_marks"],
        context_size=blob["context_size"],
        mark_embedding_size=blob["mark_embedding_size"],
        num_components=blob["num_components"],
    ).to(device)
    model.load_state_dict(blob["model_state"])
    model.eval()
    return model


# ----------------------------------------------------------------------------
# Core scoring primitive
# ----------------------------------------------------------------------------

@torch.no_grad()
def per_event_scores(
    model: RecurrentTPP,
    train_tail: dict,
    test_stream: dict,
    device: str = "cuda",
) -> dict:
    """Compute per-test-event NLL components + rescaled spacings.

    Inputs:
      train_tail  : {arrival_times, marks, t_max} for the NHI's train tail
                    (use last 1024 events of train if available). Provides
                    RNN warmup context. May be {} or empty arrays if no
                    train tail (cold-start).
      test_stream : {arrival_times, marks, t_max} for the test events to
                    score. arrival_times must be RELATIVE (start at 0).

    Returns dict with per-test-event arrays (length = n_test):
      nll_per_event       : -log p(t_i, a_i | h_i)   (joint, mark + time)
      nll_mark            : -log p(a_i | h_i)
      nll_time            : -log p(t_i | h_i)
      rescaled_spacing    : -log_survival(Δt_i)       (unit-Poisson rescaled inter-time)
      s_i                 : (rescaled_spacing)^2
      sequence_S3         : float, sum of s_i across the test stream
      sequence_S3_expected: float, 2 * (n_test - 1)
    """
    test_arr = np.asarray(test_stream["arrival_times"], dtype=np.float64)
    test_marks = np.asarray(test_stream["marks"], dtype=np.int64)
    n_test = len(test_arr)
    if n_test == 0:
        return {
            "nll_per_event": np.empty(0),
            "nll_mark": np.empty(0),
            "nll_time": np.empty(0),
            "rescaled_spacing": np.empty(0),
            "s_i": np.empty(0),
            "sequence_S3": 0.0,
            "sequence_S3_expected": 0.0,
        }

    # Concatenate train tail + test stream into one Sequence for the RNN.
    tail_arr = np.asarray(train_tail.get("arrival_times", np.empty(0)),
                          dtype=np.float64)
    tail_marks = np.asarray(train_tail.get("marks", np.empty(0)),
                            dtype=np.int64)
    n_tail = len(tail_arr)
    if n_tail > 0:
        # Re-zero tail and shift test to follow it. The actual times here only
        # matter for the inter-event gaps; the upstream model consumes
        # inter_times. We bridge with a 1-second gap between train tail and
        # test stream so the seam is well-defined.
        tail_arr_z = tail_arr - tail_arr[0]
        tail_t_end = float(tail_arr_z[-1] + 1.0)
        test_arr_shift = test_arr + tail_t_end + 1.0
        all_arr = np.concatenate([tail_arr_z, test_arr_shift])
        all_marks = np.concatenate([tail_marks, test_marks])
    else:
        all_arr = test_arr
        all_marks = test_marks
    t_max = float(all_arr[-1] + 1.0)

    seq = Sequence(arrival_times=all_arr, t_max=t_max, marks=all_marks).float()
    batch = Batch.from_list([seq])
    for k, v in list(batch.items()):
        if isinstance(v, torch.Tensor):
            batch[k] = v.to(device)

    # --- forward through model exactly like nll_loss but extract per-event ---
    context = model.get_context(batch)               # (1, L, C)
    inter_time_dist = model.get_output_distribution(context)
    log_haz = inter_time_dist.log_hazard(batch.inter_times)   # (1, L)
    log_surv = inter_time_dist.log_survival(batch.inter_times)
    log_surv = log_surv.masked_fill((batch.inter_times == 0), 0.0)
    if model.num_marks > 1:
        mark_logits = model.mark_decoder(context)              # (1, L, K)
        mark_dist = Categorical(logits=mark_logits)
        log_mark = mark_dist.log_prob(batch.marks)             # (1, L)
    else:
        log_mark = torch.zeros_like(log_haz)

    # Per-event log-density = log_hazard + log_survival + log_mark
    # NLL per event:
    nll_event = -(log_haz + log_surv + log_mark)               # (1, L)
    nll_mark = -log_mark                                       # (1, L)
    nll_time = -(log_haz + log_surv)                           # (1, L)
    rescaled_inter = -log_surv                                 # (1, L) compensator

    # Test-only slice. Sequence inter_times has length L = len(all_arr) + 1
    # (because Sequence prepends 0 and appends t_max). batch.mask is True for
    # real events (first len(all_arr) slots), False at the trailing dummy.
    L_real = len(all_arr)
    nll_event = nll_event[0, :L_real].detach().cpu().numpy()
    nll_mark = nll_mark[0, :L_real].detach().cpu().numpy()
    nll_time = nll_time[0, :L_real].detach().cpu().numpy()
    rescaled_inter = rescaled_inter[0, :L_real].detach().cpu().numpy()

    # Test events are positions n_tail .. L_real - 1
    sl = slice(n_tail, L_real)
    nll_event_t = nll_event[sl]
    nll_mark_t = nll_mark[sl]
    nll_time_t = nll_time[sl]
    rescaled_inter_t = rescaled_inter[sl]
    s_i = rescaled_inter_t ** 2
    sequence_S3 = float(s_i.sum())
    sequence_S3_expected = float(2.0 * max(n_test - 1, 0))

    return {
        "nll_per_event": nll_event_t.astype(np.float64),
        "nll_mark": nll_mark_t.astype(np.float64),
        "nll_time": nll_time_t.astype(np.float64),
        "rescaled_spacing": rescaled_inter_t.astype(np.float64),
        "s_i": s_i.astype(np.float64),
        "sequence_S3": sequence_S3,
        "sequence_S3_expected": sequence_S3_expected,
    }


# ----------------------------------------------------------------------------
# Score combiners (the two scoring variants)
# ----------------------------------------------------------------------------

def score_nll(out: dict) -> np.ndarray:
    """tpp_3s_nll: per-event NLL only."""
    return out["nll_per_event"]


def score_full(out: dict, alpha: float = 0.5) -> np.ndarray:
    """tpp_3s_full: z-normalized NLL + alpha * z-normalized |s_i - 2|.

    z-normalization done over the test stream itself (per spec §4.3 doc).
    """
    nll = out["nll_per_event"]
    s = out["s_i"]
    s_bar = 2.0   # unit-Poisson expected s_i (= Var(Exp(1)) + Mean(Exp(1))^2 = 1 + 1)
    s_dev = np.abs(s - s_bar)
    return _z(nll) + alpha * _z(s_dev)


def _z(x: np.ndarray) -> np.ndarray:
    mu = float(np.mean(x))
    sd = float(np.std(x)) or 1.0
    return (x - mu) / sd


# ----------------------------------------------------------------------------
# Sequence-level S_3 p-value (two-sided)
# ----------------------------------------------------------------------------

def s3_pvalue_two_sided(s3: float, n: int) -> float:
    """Two-sided p-value of S_3 under unit-Poisson null.

    Under unit Poisson, Σ(spacing^2) has mean 2(n-1) and variance ≈ 4(n-1)
    for moderate n. We use the chi-square approximation: 2*S_3 ~ χ²(2(n-1))
    asymptotically (sum of exp inter-times-squared is gamma-distributed).
    """
    from scipy.stats import chi2
    df = 2 * max(n - 1, 1)
    expected = 2.0 * max(n - 1, 1)
    # two-sided: p = 2 * min(P(X ≤ s3), P(X ≥ s3))
    cdf_val = chi2.cdf(2.0 * s3, df=df)  # 2*S_3 under chi2 approx
    p = 2.0 * min(cdf_val, 1.0 - cdf_val)
    return float(min(max(p, 0.0), 1.0))
