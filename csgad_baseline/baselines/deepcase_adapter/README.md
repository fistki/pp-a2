# DeepCASE Baseline Adapter

Wraps Van Ede et al., *"DeepCASE: Semi-Supervised Contextual Analysis of
Security Events"* (IEEE S&P 2022) as a comparison baseline.

## Upstream

Source: <https://github.com/Thijsvanede/DeepCASE> (MIT)
Pinned commit: `7d19eaa798da257b83567aeaed78d88bd3574370`
Expected at: `third_party/deepcase/` (clone it there; it is not included in this repository)

Original `requirements.txt` pins `torch==1.9.0`; we run on torch 2.x. The
`ContextBuilder` / `Encoder` / `EmbeddingOneHot` / `LabelSmoothing` modules
use stable PyTorch ops and are forward-compatible.

## Mode of use

Unsupervised only. `ContextBuilder` learns next-event prediction;
per-event anomaly score = `1 - P(observed_action | T_ctx-length context)`.
The semi-supervised `Interpreter` is NOT used.

## Native input

Action ID only — `event_id ← action_id` per spec `01_deepcase_spec.md`.
Resource ARN, payload, errorCode are dropped at adapter input. This is
faithful to DeepCASE's original IDS-alert input form.

## Layout

```
csgad_baseline/baselines/deepcase_adapter/
├── README.md
├── adapter.py              # CloudTrail → DeepCASE format
├── train.py                # Training wrapper around ContextBuilder
├── score.py                # Per-event scoring
├── eval_deepcase_full.py   # scenario × 5-seed driver
└── third_party/deepcase/   # upstream at the pinned commit (not included)
```

The vocab size is **313** (312 actions + UNK).
