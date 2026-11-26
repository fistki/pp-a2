"""Train a global DeepCASE ContextBuilder on all 22 NHIs' train streams.

Mirrors spec/01_deepcase_spec.md §4.2/§5.1 with two deviations:
  - We use Adam(lr=1e-3) instead of upstream's default SGD(lr=0.01) for
    faster convergence (spec recommends 1e-3 already).
  - We track held-out top-1 next-event accuracy on a random 5% slice as
    the spec's sanity gate (≥ 0.55).

The trained model + vocab + metrics land in artifacts/deepcase/run_<ts>/.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset

HERE = Path(__file__).resolve().parent
THIRD = HERE / "third_party" / "deepcase"
# Only THIRD on path so that `from deepcase.context_builder` reaches upstream.
sys.path.insert(0, str(THIRD))

from deepcase.context_builder import ContextBuilder  # type: ignore
from deepcase.context_builder.loss import LabelSmoothing  # type: ignore

# Adapter is a sibling file. Load by path to avoid any package-name ambiguity
# (our own dir is named deepcase_adapter, but upstream owns the `deepcase` name).
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("nhi_deepcase_adapter", HERE / "adapter.py")
_adapter = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_adapter)
build_action_vocab = _adapter.build_action_vocab
encode_train_streams = _adapter.encode_train_streams
to_context_target_windows = _adapter.to_context_target_windows
get_train_tails = _adapter.get_train_tails
save_vocab = _adapter.save_vocab


ROOT = Path("/path/to/repo")
DEFAULT_TRAIN_DIR = ROOT / "output" / "sub_nhi_check" / "all_nhi_v2"
DEFAULT_ARTIFACT_DIR = ROOT / "csgad_baseline" / "baselines" / "deepcase_adapter" / "artifacts"


def pick_device() -> str:
    if torch.backends.mps.is_available():
        return "mps"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"


def make_run_dir(base: Path) -> Path:
    ts = time.strftime("%Y%m%d_%H%M%S")
    p = base / f"run_{ts}"
    p.mkdir(parents=True, exist_ok=True)
    return p


def train_one_epoch(
    model: ContextBuilder,
    loader: DataLoader,
    criterion: LabelSmoothing,
    optimizer: optim.Optimizer,
    device: str,
    epoch: int,
    log_every: int = 500,
) -> float:
    model.train()
    total_loss = 0.0
    total_items = 0
    t_epoch = time.time()
    for i, (X, y) in enumerate(loader):
        X = X.to(device, non_blocking=True)
        y = y.to(device, non_blocking=True)
        optimizer.zero_grad()
        confidence, _ = model(X, y, steps=1, teach_ratio=0.5)
        # confidence: (B, 1, V) log-probs; y: (B, 1)
        loss = criterion(confidence[:, 0], y[:, 0])
        loss.backward()
        optimizer.step()
        n = X.shape[0]
        total_loss += loss.item()
        total_items += n
        if (i + 1) % log_every == 0:
            elapsed = time.time() - t_epoch
            print(f"  ep{epoch} batch {i+1}/{len(loader)} "
                  f"avg_loss/event={total_loss/total_items:.4f} "
                  f"elapsed={elapsed:.0f}s", flush=True)
    return total_loss / max(total_items, 1)


@torch.no_grad()
def eval_top1(
    model: ContextBuilder,
    loader: DataLoader,
    device: str,
) -> tuple[float, float]:
    """Return (top1_acc, top5_acc) on the loader."""
    model.eval()
    if device == "mps":
        torch.mps.synchronize()
    n_correct_1 = 0
    n_correct_5 = 0
    n_total = 0
    for X, y in loader:
        # contiguous() + blocking copy avoids an MPS race seen on some
        # builds where a non-blocking fancy-indexed copy lets the kernel
        # read garbage from the destination buffer.
        X = X.contiguous().to(device, non_blocking=False)
        y = y.contiguous().to(device, non_blocking=False)
        confidence, _ = model(X, steps=1)
        logp = confidence[:, 0]                       # (B, V)
        tgt = y[:, 0]                                  # (B,)
        pred1 = logp.argmax(dim=1)
        n_correct_1 += (pred1 == tgt).sum().item()
        topk = logp.topk(5, dim=1).indices             # (B, 5)
        n_correct_5 += (topk == tgt.unsqueeze(1)).any(dim=1).sum().item()
        n_total += tgt.shape[0]
    return n_correct_1 / max(n_total, 1), n_correct_5 / max(n_total, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train-dir", type=Path, default=DEFAULT_TRAIN_DIR)
    ap.add_argument("--artifact-dir", type=Path, default=DEFAULT_ARTIFACT_DIR)
    ap.add_argument("--T-ctx", type=int, default=10)
    ap.add_argument("--hidden", type=int, default=256)
    ap.add_argument("--epochs", type=int, default=10)
    ap.add_argument("--batch-size", type=int, default=512)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--max-windows", type=int, default=0,
                    help="If >0, truncate training windows to this count "
                         "(for pilot timing). 0 = use all.")
    ap.add_argument("--val-frac", type=float, default=0.05)
    ap.add_argument("--device", type=str, default=None)
    args = ap.parse_args()

    device = args.device or pick_device()
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)

    run_dir = make_run_dir(args.artifact_dir)
    print(f"[run dir] {run_dir}")
    print(f"[device]  {device}")

    # ------------------------------------------------------------ vocab
    t0 = time.time()
    vocab, unk_id = build_action_vocab(args.train_dir)
    save_vocab(vocab, run_dir / "action_vocab.json")
    input_size = len(vocab) + 1  # +1 for UNK
    print(f"[vocab]   {len(vocab)} actions  unk_id={unk_id}  "
          f"input_size={input_size}  ({time.time()-t0:.1f}s)")

    # ------------------------------------------------------------ streams
    t0 = time.time()
    streams = encode_train_streams(args.train_dir, vocab, unk_id)
    n_total_events = sum(len(v) for v in streams.values())
    print(f"[streams] {len(streams)} NHIs  {n_total_events} events  "
          f"({time.time()-t0:.1f}s)")

    # ------------------------------------------------------------ windows
    t0 = time.time()
    ctx, tgt = to_context_target_windows(streams, T_ctx=args.T_ctx)
    print(f"[windows] ctx={ctx.shape}  tgt={tgt.shape}  ({time.time()-t0:.1f}s)")

    # Save train-tail cache for downstream scoring (boundary context)
    tails = get_train_tails(streams, T_ctx=args.T_ctx, unk_id=unk_id)
    np.savez(run_dir / "train_tails.npz",
             **{k: v for k, v in tails.items()})
    print(f"[tails]   saved {len(tails)} per-NHI tails")

    if args.max_windows > 0 and ctx.shape[0] > args.max_windows:
        idx = np.random.permutation(ctx.shape[0])[: args.max_windows]
        ctx = ctx[idx]
        tgt = tgt[idx]
        print(f"[pilot]   truncated to {ctx.shape[0]} windows")

    # ------------------------------------------------------------ split
    n = ctx.shape[0]
    perm = np.random.permutation(n)
    n_val = int(n * args.val_frac)
    val_idx = perm[:n_val]
    trn_idx = perm[n_val:]
    print(f"[split]   train={trn_idx.shape[0]}  val={val_idx.shape[0]}")

    ctx_t = torch.as_tensor(ctx)
    tgt_t = torch.as_tensor(tgt)
    trn_ds = TensorDataset(ctx_t[trn_idx], tgt_t[trn_idx])
    val_ds = TensorDataset(ctx_t[val_idx], tgt_t[val_idx])
    # On macOS MPS, num_workers > 0 is slow / can deadlock. Stay at 0.
    trn_loader = DataLoader(trn_ds, batch_size=args.batch_size,
                            shuffle=True, num_workers=0, pin_memory=False)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size,
                            shuffle=False, num_workers=0, pin_memory=False)

    # ------------------------------------------------------------ model
    model = ContextBuilder(
        input_size=input_size,
        output_size=input_size,
        hidden_size=args.hidden,
        num_layers=1,
        max_length=args.T_ctx,
        bidirectional=False,
        LSTM=True,
    ).to(device)
    n_params = sum(p.numel() for p in model.parameters())
    print(f"[model]   ContextBuilder LSTM hidden={args.hidden}  "
          f"params={n_params}")

    criterion = LabelSmoothing(input_size, smoothing=0.1).to(device)
    optimizer = optim.Adam(model.parameters(), lr=args.lr)

    # ------------------------------------------------------------ train
    metrics = {
        "config": {
            "T_ctx": args.T_ctx, "hidden": args.hidden,
            "epochs": args.epochs, "batch_size": args.batch_size,
            "lr": args.lr, "seed": args.seed,
            "input_size": input_size, "vocab_size": len(vocab),
            "device": device, "n_params": n_params,
            "n_train_windows": int(trn_idx.shape[0]),
            "n_val_windows":   int(val_idx.shape[0]),
        },
        "per_epoch": [],
    }
    print(f"[train]   {args.epochs} epochs")
    t_run = time.time()
    for epoch in range(1, args.epochs + 1):
        t_ep = time.time()
        avg_loss = train_one_epoch(model, trn_loader, criterion, optimizer,
                                   device, epoch)
        top1, top5 = eval_top1(model, val_loader, device)
        dt = time.time() - t_ep
        print(f"[epoch {epoch}/{args.epochs}] "
              f"loss/event={avg_loss:.4f}  "
              f"val_top1={top1:.4f}  val_top5={top5:.4f}  "
              f"{dt:.0f}s")
        metrics["per_epoch"].append({
            "epoch": epoch, "avg_loss_per_event": float(avg_loss),
            "val_top1": float(top1), "val_top5": float(top5),
            "wall_sec": float(dt),
        })
        torch.save({
            "model_state": model.state_dict(),
            "config": metrics["config"],
            "epoch": epoch,
        }, run_dir / f"ctx_ep{epoch}.pt")
    metrics["total_wall_sec"] = float(time.time() - t_run)
    metrics["sanity_top1_ge_0.55"] = bool(top1 >= 0.55)
    (run_dir / "train_metrics.json").write_text(json.dumps(metrics, indent=2))
    # Also drop a stable symlink-like file `latest.pt` pointing at final epoch
    final_path = run_dir / "ctx_final.pt"
    torch.save({
        "model_state": model.state_dict(),
        "config": metrics["config"],
        "epoch": args.epochs,
    }, final_path)
    print(f"[done]    {metrics['total_wall_sec']:.0f}s total  "
          f"final val_top1={top1:.4f}")
    print(f"[artifact] {run_dir}")


if __name__ == "__main__":
    main()
