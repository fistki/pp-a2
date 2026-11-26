"""AIRTAG Stage 2: Per-NHI OneClassSVM fitting on BERT embeddings.

Per spec/03_airtag_spec.md §2.2 / §4.4 / §5.1:
  - One OC-SVM per NHI
  - kernel='rbf', nu=0.1, gamma='scale'
  - Subsample 50,000 events per NHI (per spec App C: standardize first)
  - StandardScaler applied to embeddings before OC-SVM

Sanity #4: ≥ 90% of training embeddings classified as inliers (decision >= 0).
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import joblib
import numpy as np
import torch
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM

from .embed import embed_texts, load_bert
from .serialize import iter_jsonl, serialize_event


def _detect_root() -> Path:
    for r in [Path("/path/to/repo"),
              Path("/path/to/work")]:
        if (r / "csgad_baseline").exists():
            return r
    raise FileNotFoundError("Could not detect repo root")


def fit_ocsvm_for_nhi(
    jsonl_path: Path,
    model,
    tokenizer,
    *,
    n_train_subsample: int = 50_000,
    ocsvm_kernel: str = "rbf",
    ocsvm_nu: float = 0.1,
    ocsvm_gamma: str | float = "scale",
    seed: int = 42,
    batch_size: int = 64,
    max_seq_length: int = 256,
    device: str = "cuda",
) -> dict:
    """Subsample → serialize → embed → standardize → fit OC-SVM.

    Returns a dict {"ocsvm": ..., "scaler": ..., "n_train": n,
                    "n_subsampled": k, "train_inlier_frac": float,
                    "wall_sec": float}.
    """
    t0 = time.time()
    rng = np.random.default_rng(seed)
    # Read all records into memory (deterministic order)
    recs = list(iter_jsonl(jsonl_path))
    n = len(recs)
    if n == 0:
        return {"ocsvm": None, "scaler": None, "n_train": 0,
                "n_subsampled": 0, "train_inlier_frac": float("nan"),
                "wall_sec": 0.0}
    # Subsample
    if n > n_train_subsample:
        idx = rng.choice(n, size=n_train_subsample, replace=False)
        idx.sort()
        recs = [recs[i] for i in idx]
    k = len(recs)
    # Serialize
    texts = [serialize_event(r) for r in recs]
    # Embed
    X = embed_texts(texts, model, tokenizer,
                    max_seq_length=max_seq_length,
                    batch_size=batch_size, device=device)
    # Standardize (App C: scale embeddings before OC-SVM)
    scaler = StandardScaler(with_mean=True, with_std=True).fit(X)
    X_std = scaler.transform(X)
    # Fit OC-SVM
    ocsvm = OneClassSVM(kernel=ocsvm_kernel, nu=ocsvm_nu, gamma=ocsvm_gamma)
    ocsvm.fit(X_std)
    # Sanity #4: train-inlier fraction
    pred = ocsvm.predict(X_std)        # +1 inlier, -1 outlier
    inlier_frac = float((pred == 1).mean())
    return {
        "ocsvm": ocsvm,
        "scaler": scaler,
        "n_train_total": n,
        "n_subsampled": k,
        "train_inlier_frac": inlier_frac,
        "wall_sec": float(time.time() - t0),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train_dir", type=Path, default=None)
    ap.add_argument("--bert_ckpt", type=Path, default=None)
    ap.add_argument("--out_dir", type=Path, default=None)
    ap.add_argument("--n_train_subsample", type=int, default=50_000)
    ap.add_argument("--ocsvm_nu", type=float, default=0.1)
    ap.add_argument("--ocsvm_gamma", type=str, default="scale")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--batch_size", type=int, default=64)
    ap.add_argument("--max_seq_length", type=int, default=256)
    ap.add_argument("--device", type=str, default="cuda")
    args = ap.parse_args()

    root = _detect_root()
    train_dir = args.train_dir or root / "output" / "sub_nhi_check" / "all_nhi_v2"
    bert_ckpt = args.bert_ckpt or \
        root / "csgad_baseline" / "baselines" / "airtag" / "artifacts" / "bert" / "final"
    out_dir = args.out_dir or \
        root / "csgad_baseline" / "baselines" / "airtag" / "artifacts" / "ocsvm" / f"seed{args.seed}"
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[bert]   {bert_ckpt}  exists={bert_ckpt.exists()}")
    print(f"[train]  {train_dir}")
    print(f"[out]    {out_dir}")

    model, tokenizer = load_bert(bert_ckpt, device=args.device)
    print(f"[model]  hidden={model.config.hidden_size}  "
          f"max_pos={model.config.max_position_embeddings}")

    summary: dict = {"config": vars(args), "per_nhi": {}}
    jsonls = sorted(train_dir.glob("events_train_*.jsonl"))
    for p in jsonls:
        short = p.stem.replace("events_train_", "")
        print(f"\n[fit] {short}")
        res = fit_ocsvm_for_nhi(
            p, model, tokenizer,
            n_train_subsample=args.n_train_subsample,
            ocsvm_nu=args.ocsvm_nu,
            ocsvm_gamma=args.ocsvm_gamma,
            seed=args.seed,
            batch_size=args.batch_size,
            max_seq_length=args.max_seq_length,
            device=args.device,
        )
        if res["ocsvm"] is None:
            print(f"  empty events, skip")
            continue
        joblib.dump({
            "ocsvm": res["ocsvm"],
            "scaler": res["scaler"],
            "n_train_total": res["n_train_total"],
            "n_subsampled": res["n_subsampled"],
            "train_inlier_frac": res["train_inlier_frac"],
            "config": vars(args),
        }, out_dir / f"ocsvm_{short}.joblib")
        gate = res["train_inlier_frac"] >= 0.85   # nu=0.1 → expect ~90% inlier
        print(f"  n_train_total={res['n_train_total']}  "
              f"sub={res['n_subsampled']}  "
              f"train_inlier_frac={res['train_inlier_frac']:.3f}  "
              f"wall={res['wall_sec']:.0f}s  "
              f"({'PASS' if gate else 'WARN'} sanity §7 #4 ≥ 0.85)")
        summary["per_nhi"][short] = {k: v for k, v in res.items()
                                     if k not in ("ocsvm", "scaler")}

    (out_dir / "ocsvm_summary.json").write_text(
        json.dumps(summary, indent=2, default=str))
    print(f"\n[ALL DONE] {len(summary['per_nhi'])} NHIs  "
          f"summary → {out_dir/'ocsvm_summary.json'}")


if __name__ == "__main__":
    main()
