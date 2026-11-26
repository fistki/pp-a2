"""Train per-NHI RecurrentTPP (Weibull mixture) on CloudTrail action sequences.

Per spec/02_shchur_3s_spec.md §3.5 / §5.1:
  - For NHIs with ≥ MIN_EVENTS (default 1000): one RecurrentTPP per NHI
  - For NHIs with < MIN_EVENTS:                fall back to a single global
    RecurrentTPP trained on the union of all training streams
  - Cold-start fallback decision is logged in fallback_used.txt

CLI mirrors deepcase_adapter/train.py for consistency.

Deviations from spec (disclosed):
  - Weibull mixture (upstream NeurIPS 2021 code) instead of log-normal
    mixture (spec text refers to ICLR 2020 ifl-tpp). Same intensity-free family.
  - Time inputs passed as raw inter-event seconds (RecurrentTPP applies its
    own log internally — see get_context). Spec §3.2 suggested log(1+Δt)
    pre-transform; we drop it to avoid double-transform.
  - Global fallback does NOT take NHI-id as auxiliary feature (spec §4.2).
    Upstream RecurrentTPP accepts marks only; adding an NHI-id input
    requires a model fork we choose not to take for Cycle 1.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.optim as optim
from torch.utils.data import DataLoader

HERE = Path(__file__).resolve().parent
THIRD = HERE / "third_party"
sys.path.insert(0, str(THIRD))

from anomaly_tpp.data import Batch, Sequence, SequenceDataset  # type: ignore
from anomaly_tpp.models import RecurrentTPP  # type: ignore

import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("nhi_tpp3s_adapter", HERE / "adapter.py")
_adapter = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_adapter)
build_action_vocab = _adapter.build_action_vocab
encode_train_streams = _adapter.encode_train_streams
chunk_stream = _adapter.chunk_stream
save_vocab = _adapter.save_vocab


# ----------------------------------------------------------------------------
# Path defaults — auto-detect Mac vs pod
# ----------------------------------------------------------------------------

def _detect_root() -> Path:
    for r in [Path("/path/to/repo"),
              Path("/path/to/work")]:
        if (r / "output" / "sub_nhi_check" / "all_nhi_v2").exists():
            return r
    raise FileNotFoundError("Could not detect data root")


# ----------------------------------------------------------------------------
# Device
# ----------------------------------------------------------------------------

def pick_device(arg: str | None) -> str:
    if arg:
        return arg
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


# ----------------------------------------------------------------------------
# Sequence chunking + train/val split + dataloader
# ----------------------------------------------------------------------------

def _chunks_to_dataset(chunks: list[dict]) -> SequenceDataset:
    """SequenceDataset accepts a list of Sequence; build one for the chunks."""
    seqs = [
        Sequence(
            arrival_times=c["arrival_times"],
            t_max=float(c["t_max"]),
            marks=c["marks"],
        ).float()
        for c in chunks
    ]
    return SequenceDataset(sequences=seqs)


def _split_chunks_chrono(chunks: list[dict], val_frac: float
                          ) -> tuple[list[dict], list[dict]]:
    """Chronological last-val_frac chunks → validation."""
    n = len(chunks)
    if n < 4:
        # too few chunks to split — use the last 1 chunk as val (single-NHI
        # cold-starts go through fallback anyway, so this is only hit for
        # mid-sized NHIs at e.g. max_seq_len=1024)
        return chunks[:-1] if n > 1 else chunks, chunks[-1:] if n > 1 else chunks
    k = max(1, int(round(n * val_frac)))
    return chunks[:-k], chunks[-k:]


def _make_loader(chunks: list[dict], batch_size: int, shuffle: bool
                 ) -> DataLoader:
    """SequenceDataset uses its own .get_dataloader which calls Batch.from_list."""
    ds = _chunks_to_dataset(chunks)
    return ds.get_dataloader(batch_size=batch_size, shuffle=shuffle)


# ----------------------------------------------------------------------------
# Train one model (per-NHI or global)
# ----------------------------------------------------------------------------

def _train_one_model(
    name: str,
    chunks: list[dict],
    num_marks: int,
    *,
    device: str,
    context_size: int,
    mark_embedding_size: int,
    num_components: int,
    lr: float,
    epochs: int,
    batch_size: int,
    val_frac: float,
    artifact_dir: Path,
    seed: int,
    log_every: int = 200,
) -> dict:
    """Train one RecurrentTPP. Save .pt (final) + .best.pt (min val NLL) +
    per-epoch metrics. Returns metrics dict.
    """
    torch.manual_seed(seed)
    random.seed(seed)
    np.random.seed(seed)

    if len(chunks) < 2:
        # degenerate: only one chunk → train on it, no val
        train_chunks, val_chunks = chunks, chunks
    else:
        train_chunks, val_chunks = _split_chunks_chrono(chunks, val_frac)

    train_loader = _make_loader(train_chunks, batch_size, shuffle=True)
    val_loader = _make_loader(val_chunks, batch_size, shuffle=False)

    model = RecurrentTPP(
        num_marks=num_marks,
        context_size=context_size,
        mark_embedding_size=mark_embedding_size,
        num_components=num_components,
    ).to(device)
    n_params = sum(p.numel() for p in model.parameters())
    optimizer = optim.Adam(model.parameters(), lr=lr)

    per_epoch: list[dict] = []
    best_val = float("inf")
    best_epoch = 0
    final_path = artifact_dir / f"{name}.pt"
    best_path = artifact_dir / f"{name}.best.pt"
    t_run = time.time()

    for ep in range(1, epochs + 1):
        t_ep = time.time()
        model.train()
        nll_seq_sum = 0.0
        nll_seq_n = 0
        nll_evt_sum = 0.0     # sum-of-NLL across events, for per-event metric
        nll_evt_n = 0
        for i, batch in enumerate(train_loader):
            batch = _batch_to_device(batch, device)
            optimizer.zero_grad()
            # Wrap forward in try/except: when Weibull params become non-real
            # the upstream Distribution constructor raises ValueError. Skip
            # such batches rather than crash the whole training. Also detect
            # non-finite loss after a clean forward.
            try:
                nll = model.nll_loss(batch)        # (B,) sum over sequence
                loss = nll.mean()
                if not torch.isfinite(loss):
                    raise RuntimeError(f"non-finite loss {loss.item()}")
            except (ValueError, RuntimeError) as e:
                print(f"    [{name}] ep{ep} batch {i+1}: skip ({e!s:.80})",
                      flush=True)
                continue
            loss.backward()
            # Catch NaN/Inf in gradients before they pollute optimizer state.
            bad = False
            for p in model.parameters():
                if p.grad is not None and not torch.isfinite(p.grad).all():
                    bad = True; break
            if bad:
                print(f"    [{name}] ep{ep} batch {i+1}: non-finite grad, skip",
                      flush=True)
                optimizer.zero_grad()
                continue
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=10.0)
            optimizer.step()
            nll_seq_sum += float(nll.detach().sum().item())
            nll_seq_n += batch.batch_size
            n_evt = int(batch.mask.sum().item())
            nll_evt_sum += float(nll.detach().sum().item())
            nll_evt_n += n_evt
            if log_every and (i + 1) % log_every == 0:
                elapsed = time.time() - t_ep
                print(f"    [{name}] ep{ep} batch {i+1}/{len(train_loader)}  "
                      f"nll/seq={nll_seq_sum/nll_seq_n:.3f}  "
                      f"nll/evt={nll_evt_sum/max(nll_evt_n,1):.3f}  "
                      f"({elapsed:.0f}s)", flush=True)
        train_nll_seq = nll_seq_sum / max(nll_seq_n, 1)
        train_nll_evt = nll_evt_sum / max(nll_evt_n, 1)

        # validation
        model.eval()
        v_seq_sum = 0.0; v_seq_n = 0
        v_evt_sum = 0.0; v_evt_n = 0
        with torch.no_grad():
            for batch in val_loader:
                batch = _batch_to_device(batch, device)
                nll = model.nll_loss(batch)
                v_seq_sum += float(nll.sum().item())
                v_seq_n += batch.batch_size
                v_evt_sum += float(nll.sum().item())
                v_evt_n += int(batch.mask.sum().item())
        val_nll_seq = v_seq_sum / max(v_seq_n, 1)
        val_nll_evt = v_evt_sum / max(v_evt_n, 1)
        val_nll = val_nll_seq  # use seq-NLL for best.pt selection (matches loss)
        dt = time.time() - t_ep
        is_best = val_nll < best_val - 1e-6
        if is_best:
            best_val = val_nll
            best_epoch = ep
            torch.save({
                "model_state": model.state_dict(),
                "epoch": ep,
                "val_nll": val_nll,
                "name": name,
                "num_marks": num_marks,
                "context_size": context_size,
                "mark_embedding_size": mark_embedding_size,
                "num_components": num_components,
                "seed": seed,
            }, best_path)
        per_epoch.append({
            "epoch": ep,
            "train_nll_per_seq": float(train_nll_seq),
            "train_nll_per_evt": float(train_nll_evt),
            "val_nll_per_seq": float(val_nll_seq),
            "val_nll_per_evt": float(val_nll_evt),
            "wall_sec": float(dt),
            "is_best": is_best,
        })
        print(f"  [{name}] ep{ep}/{epochs}  "
              f"train_evt={train_nll_evt:.3f}  val_evt={val_nll_evt:.3f}  "
              f"val_seq={val_nll_seq:.3f}  best_ep={best_epoch}  "
              f"{dt:.0f}s", flush=True)

    # Save final
    torch.save({
        "model_state": model.state_dict(),
        "epoch": epochs,
        "val_nll": per_epoch[-1]["val_nll_per_seq"],
        "name": name,
        "num_marks": num_marks,
        "context_size": context_size,
        "mark_embedding_size": mark_embedding_size,
        "num_components": num_components,
        "seed": seed,
    }, final_path)

    return {
        "name": name,
        "n_train_chunks": len(train_chunks),
        "n_val_chunks": len(val_chunks),
        "n_params": int(n_params),
        "total_wall_sec": float(time.time() - t_run),
        "best_epoch": best_epoch,
        "best_val_nll_per_seq": float(best_val),
        "best_val_nll_per_evt": float(
            next(p["val_nll_per_evt"] for p in per_epoch
                 if p["epoch"] == best_epoch)),
        "final_val_nll_per_seq": float(per_epoch[-1]["val_nll_per_seq"]),
        "final_val_nll_per_evt": float(per_epoch[-1]["val_nll_per_evt"]),
        "per_epoch": per_epoch,
    }


def _batch_to_device(batch, device: str):
    """SequenceDataset's collate yields a Batch (DotDict of tensors). Move each
    tensor field to device in-place and return the batch."""
    for k, v in list(batch.items()):
        if isinstance(v, torch.Tensor):
            batch[k] = v.to(device, non_blocking=True)
    return batch


# ----------------------------------------------------------------------------
# Driver
# ----------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train-dir", type=Path, default=None,
                    help="Auto-detected if omitted")
    ap.add_argument("--artifact-dir", type=Path, default=None)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--epochs", type=int, default=50)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--context-size", type=int, default=64,
                    help="RNN hidden size (spec rnn_hidden_dim=64)")
    ap.add_argument("--mark-embedding-size", type=int, default=32)
    ap.add_argument("--num-components", type=int, default=16,
                    help="Weibull mixture components (spec lognorm_components=16)")
    ap.add_argument("--max-seq-len", type=int, default=1024)
    ap.add_argument("--val-frac", type=float, default=0.1)
    ap.add_argument("--min-events", type=int, default=1000,
                    help="NHIs with < this many train events go through "
                         "the global fallback. Spec §3.5 default 1000.")
    ap.add_argument("--device", type=str, default=None)
    ap.add_argument("--only-nhi", type=str, default=None,
                    help="If set, train only this NHI short-name (debug).")
    ap.add_argument("--smoke", action="store_true",
                    help="Smoke mode: epochs=2, context=32, num_components=4, "
                         "first 2 small NHIs + 1 fallback only.")
    args = ap.parse_args()

    root = args.train_dir.parent.parent.parent if args.train_dir else _detect_root()
    train_dir = args.train_dir or root / "output" / "sub_nhi_check" / "all_nhi_v2"
    artifact_base = (args.artifact_dir or
                     root / "csgad_baseline" / "baselines" / "tpp_3s" / "artifacts")
    device = pick_device(args.device)

    if args.smoke:
        args.epochs = 2
        args.context_size = 32
        args.num_components = 4
        args.mark_embedding_size = 8

    run_dir = artifact_base / f"run_seed{args.seed}"
    (run_dir / "per_nhi").mkdir(parents=True, exist_ok=True)

    print(f"[device]    {device}")
    print(f"[train_dir] {train_dir}")
    print(f"[artifact]  {run_dir}")

    # ----- vocab -----
    t0 = time.time()
    vocab, unk_id = build_action_vocab(train_dir)
    num_marks = len(vocab) + 1
    save_vocab(vocab, run_dir / "action_vocab.json")
    print(f"[vocab]     {len(vocab)} actions + UNK = num_marks={num_marks}  "
          f"({time.time()-t0:.1f}s)")

    # ----- streams -----
    t0 = time.time()
    streams = encode_train_streams(train_dir, vocab, unk_id)
    print(f"[streams]   {len(streams)} NHIs  "
          f"events_min={min(len(s['arrival_times']) for s in streams.values())}  "
          f"events_max={max(len(s['arrival_times']) for s in streams.values())}  "
          f"({time.time()-t0:.1f}s)")

    # ----- partition by MIN_EVENTS -----
    nhis_per_nhi: list[str] = []
    nhis_fallback: list[str] = []
    for name, s in sorted(streams.items()):
        if len(s["arrival_times"]) >= args.min_events:
            nhis_per_nhi.append(name)
        else:
            nhis_fallback.append(name)

    if args.only_nhi:
        nhis_per_nhi = [n for n in nhis_per_nhi if n == args.only_nhi]
        nhis_fallback = [n for n in nhis_fallback if n == args.only_nhi]

    if args.smoke:
        nhis_per_nhi = nhis_per_nhi[:2]   # 2 smallest >=1000 NHIs
        # always train the global fallback in smoke (sanity for that path too)

    print(f"[partition] per-NHI={len(nhis_per_nhi)}  "
          f"fallback={len(nhis_fallback)}  (MIN_EVENTS={args.min_events})")
    print(f"  per-NHI: {nhis_per_nhi}")
    print(f"  fallback: {nhis_fallback}")
    (run_dir / "fallback_used.txt").write_text(
        "\n".join(sorted(nhis_fallback)) + ("\n" if nhis_fallback else ""))

    # ----- train per-NHI -----
    all_metrics: dict = {
        "config": {
            "seed": args.seed,
            "epochs": args.epochs,
            "context_size": args.context_size,
            "mark_embedding_size": args.mark_embedding_size,
            "num_components": args.num_components,
            "lr": args.lr,
            "batch_size": args.batch_size,
            "max_seq_len": args.max_seq_len,
            "val_frac": args.val_frac,
            "min_events": args.min_events,
            "num_marks": num_marks,
            "device": device,
        },
        "per_nhi": {},
        "global_fallback": None,
    }

    for name in nhis_per_nhi:
        s = streams[name]
        n_events = len(s["arrival_times"])
        chunks = chunk_stream(s, max_seq_len=args.max_seq_len)
        print(f"\n[train per-NHI: {name}]  "
              f"events={n_events}  chunks={len(chunks)}")
        t0 = time.time()
        m = _train_one_model(
            name=name,
            chunks=chunks,
            num_marks=num_marks,
            device=device,
            context_size=args.context_size,
            mark_embedding_size=args.mark_embedding_size,
            num_components=args.num_components,
            lr=args.lr,
            epochs=args.epochs,
            batch_size=args.batch_size,
            val_frac=args.val_frac,
            artifact_dir=run_dir / "per_nhi",
            seed=args.seed,
        )
        all_metrics["per_nhi"][name] = m
        print(f"[done per-NHI: {name}]  "
              f"best_ep={m['best_epoch']} best_val={m['best_val_nll_per_seq']:.4f}  "
              f"{m['total_wall_sec']:.0f}s total")
        # checkpoint metrics after each NHI in case of crash
        (run_dir / "train_metrics.json").write_text(
            json.dumps(all_metrics, indent=2))

    # ----- global fallback: train on union of ALL training streams -----
    # In smoke mode we still train this (small chunks).
    print(f"\n[train global fallback]  "
          f"NHIs={len(streams)}  (used by {len(nhis_fallback)} cold-start NHIs)")
    fb_chunks: list[dict] = []
    for name, s in streams.items():
        if args.smoke and len(s["arrival_times"]) > 5000:
            continue   # skip giants in smoke to keep fallback training fast
        fb_chunks.extend(chunk_stream(s, max_seq_len=args.max_seq_len))
    print(f"  union chunks: {len(fb_chunks)}")
    t0 = time.time()
    m = _train_one_model(
        name="global_fallback",
        chunks=fb_chunks,
        num_marks=num_marks,
        device=device,
        context_size=args.context_size,
        mark_embedding_size=args.mark_embedding_size,
        num_components=args.num_components,
        lr=args.lr,
        epochs=args.epochs,
        batch_size=args.batch_size,
        val_frac=args.val_frac,
        artifact_dir=run_dir,
        seed=args.seed,
    )
    all_metrics["global_fallback"] = m
    print(f"[done global fallback]  best_ep={m['best_epoch']} "
          f"best_val={m['best_val_nll_per_seq']:.4f}  "
          f"{m['total_wall_sec']:.0f}s")

    (run_dir / "train_metrics.json").write_text(
        json.dumps(all_metrics, indent=2))
    print(f"\n[ALL DONE]  metrics → {run_dir/'train_metrics.json'}")


if __name__ == "__main__":
    main()
