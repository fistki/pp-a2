"""DeepCASE evaluation driver.

For each scenario × seed:
  1. Load target NHI's test stream + scenario events.
  2. Encode all events to action-ids via the saved vocab.
  3. Score the scenario sequence as a whole (cover-phase events provide
     context for attack events).
  4. Score the test stream (or a MAX_TEST cap) once.
  5. Per seed: sample N_NORMAL=2000 normals from the test pool, compute
     AUROC / AUPRC / TPR@FPR=0.1% / TPR@FPR=1% / TPR@FPR=5% via auc_pair.

The `--out` JSON has the shape that aggregate_5seed.py reads.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import (
    average_precision_score, roc_auc_score, roc_curve,
)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "third_party" / "deepcase"))

# Load our adapter + score by file path (avoids name clash with upstream pkg).
import importlib.util as _ilu
_a_spec = _ilu.spec_from_file_location("nhi_deepcase_adapter", HERE / "adapter.py")
_adapter = _ilu.module_from_spec(_a_spec); _a_spec.loader.exec_module(_adapter)
_s_spec = _ilu.spec_from_file_location("nhi_deepcase_score", HERE / "score.py")
_score = _ilu.module_from_spec(_s_spec); _s_spec.loader.exec_module(_score)

load_vocab = _adapter.load_vocab
safe_short = _adapter.safe_short
parse_t = _adapter.parse_t
load_model = _score.load_model
load_train_tails = _score.load_train_tails
score_stream = _score.score_stream


ROOT      = Path("/path/to/repo")
DATA_DIR  = ROOT / "output" / "sub_nhi_check" / "all_nhi_v2"
RESULTS   = ROOT / "csgad_baseline" / "results"
SCENARIOS_V3 = ROOT / "data" / "synthesized_attacks_v3.json"

N_NORMAL = 2000
SEEDS    = [42, 43, 44, 45, 46]
MAX_TEST = 10000
T_CTX_DEFAULT = 10


def auc_pair(atk: list[float], norm: list[float]) -> dict:
    labels = np.array([1] * len(atk) + [0] * len(norm))
    scores = np.array(atk + norm, dtype=float)
    if labels.sum() == 0 or (1 - labels).sum() == 0:
        return dict(auroc=0.5, auprc=0.0,
                    tpr_at_001=0.0, tpr_at_01=0.0, tpr_at_05=0.0)
    auroc = float(roc_auc_score(labels, scores))
    auprc = float(average_precision_score(labels, scores))
    fpr, tpr, _ = roc_curve(labels, scores)
    out = dict(auroc=auroc, auprc=auprc)
    for tgt, k in [(0.001, "tpr_at_001"), (0.01, "tpr_at_01"), (0.05, "tpr_at_05")]:
        idx = int(np.searchsorted(fpr, tgt))
        out[k] = float(tpr[min(idx, len(tpr) - 1)])
    return out


def load_test_events(short: str) -> list[dict]:
    p = DATA_DIR / f"events_test_{short}.jsonl"
    if not p.exists():
        return []
    out = []
    with p.open() as f:
        for line in f:
            out.append(json.loads(line))
    # v2 test events use 't' (ISO string) — sort lexicographically (ISO sorts
    # correctly as string for UTC timestamps).
    out.sort(key=lambda x: x.get("t") or "")
    return out


def event_action(e: dict) -> str:
    """Both v2 test events (`a`) and scenario events (`action`) — pick the right key."""
    return e.get("a") or e.get("action") or ""


def event_time(e: dict) -> str:
    return e.get("t") or e.get("t_iso") or ""


def encode_actions(
    events: list[dict],
    vocab: dict[str, int],
    unk_id: int,
) -> np.ndarray:
    """Encode a time-sorted event list to int32 action-id array."""
    arr = np.empty(len(events), dtype=np.int32)
    for i, e in enumerate(events):
        arr[i] = vocab.get(event_action(e), unk_id)
    return arr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", type=Path, required=True,
                    help="Train artifact dir (containing ctx_final.pt, "
                         "action_vocab.json, train_tails.npz).")
    ap.add_argument("--ckpt", type=Path, default=None,
                    help="Override ckpt path; defaults to <run-dir>/ctx_final.pt.")
    ap.add_argument("--scenarios", type=Path, default=SCENARIOS_V3)
    ap.add_argument("--out", type=Path, default=None,
                    help="Output JSON path; default results/deepcase_full_"
                         "<scen-stem>.json")
    ap.add_argument("--T-ctx", type=int, default=T_CTX_DEFAULT)
    ap.add_argument("--seeds", type=str, default=None,
                    help="Comma-separated; defaults to 42,43,44,45,46.")
    ap.add_argument("--dump-raw", action="store_true")
    ap.add_argument("--device", type=str, default=None)
    args = ap.parse_args()

    device = args.device or ("mps" if torch.backends.mps.is_available() else "cpu")
    seeds = [int(s) for s in args.seeds.split(",")] if args.seeds else SEEDS

    run_dir = args.run_dir
    ckpt = args.ckpt or (run_dir / "ctx_final.pt")
    if not ckpt.exists():
        raise FileNotFoundError(f"No ckpt at {ckpt}")
    vocab_path = run_dir / "action_vocab.json"
    tails_path = run_dir / "train_tails.npz"

    print("=" * 80)
    print("DeepCASE FULL evaluation")
    print("=" * 80)
    print(f"run_dir   : {run_dir}")
    print(f"ckpt      : {ckpt}")
    print(f"scenarios : {args.scenarios}")
    print(f"device    : {device}")
    print(f"seeds     : {seeds}")

    # ---------------- Load artifacts ----------------
    vocab, vocab_size = load_vocab(vocab_path)
    unk_id = vocab_size
    input_size = vocab_size + 1
    print(f"vocab     : {vocab_size} actions (UNK={unk_id}, input_size={input_size})")

    tails = load_train_tails(tails_path)
    print(f"tails     : {len(tails)} NHIs")

    blob_cfg = torch.load(ckpt, map_location="cpu", weights_only=False)["config"]
    hidden = blob_cfg.get("hidden", 256)
    model = load_model(ckpt, input_size=input_size, hidden_size=hidden,
                        T_ctx=args.T_ctx, device=device)
    n_params = sum(p.numel() for p in model.parameters())
    print(f"model     : LSTM hidden={hidden}  params={n_params}")

    # ---------------- Scenarios ----------------
    synth = json.loads(args.scenarios.read_text())
    scenarios = synth["scenarios"]
    print(f"scenarios : {len(scenarios)} from {args.scenarios.name}")

    all_results = []
    t_start = time.time()
    for scen in scenarios:
        scen_id = scen["scenario_id"]
        pk = scen["target_nhi"]
        target_name = scen.get("target_nhi_name", pk)
        attack_class = scen.get("attack_class", "")
        short = safe_short(pk)

        if short not in tails:
            print(f"  {scen_id}: SKIP (no NHI tail for {short})")
            continue
        tail = tails[short].astype(np.int64)

        # --- Scenario events, sorted by time, score the full sequence ---
        scen_events_raw = scen["events"]
        order = sorted(range(len(scen_events_raw)),
                       key=lambda i: event_time(scen_events_raw[i]))
        scen_events = [scen_events_raw[i] for i in order]
        is_attack = np.array([
            (e.get("phase", "attack") or "attack").startswith("attack")
            for e in scen_events
        ], dtype=bool)
        if not is_attack.any():
            continue
        scen_ids = encode_actions(scen_events, vocab, unk_id)
        scen_scores = score_stream(model, scen_ids, tail,
                                    T_ctx=args.T_ctx, device=device)
        atk_scores = scen_scores[is_attack]

        # --- Test events, scored once ---
        test_evs = load_test_events(short)
        if len(test_evs) < 50:
            print(f"  {scen_id}: SKIP (only {len(test_evs)} test events)")
            continue
        if len(test_evs) > MAX_TEST:
            test_evs = test_evs[:MAX_TEST]
        test_ids = encode_actions(test_evs, vocab, unk_id)
        test_scores = score_stream(model, test_ids, tail,
                                    T_ctx=args.T_ctx, device=device)

        # --- Per-seed sampling ---
        n_test = len(test_evs)
        for seed in seeds:
            rng = random.Random(seed)
            if n_test >= N_NORMAL:
                norm_idx = rng.sample(range(n_test), N_NORMAL)
            else:
                norm_idx = [rng.randrange(n_test) for _ in range(N_NORMAL)]
            norm_scores = test_scores[np.asarray(norm_idx)]
            m = auc_pair(atk_scores.tolist(), norm_scores.tolist())
            entry = {
                "scenario_id":  scen_id,
                "seed":         seed,
                "target_nhi":   target_name,
                "attack_class": attack_class,
                "n_attack":     int(is_attack.sum()),
                "n_normal":     int(len(norm_scores)),
                "metrics":      m,
            }
            if args.dump_raw:
                entry["raw_scores"] = {
                    "deepcase": {
                        "attack": [float(x) for x in atk_scores.tolist()],
                        "normal": [float(x) for x in norm_scores.tolist()],
                    },
                }
            all_results.append(entry)
            print(f"  {scen_id:<14} seed={seed}  AUROC={m['auroc']:.3f}  "
                  f"AUPRC={m['auprc']:.3f}  TPR@0.1%={m['tpr_at_001']:.3f}  "
                  f"TPR@1%={m['tpr_at_01']:.3f}",
                  flush=True)

    print(f"\nTotal eval wall time: {time.time()-t_start:.1f}s")

    # ---------------- Output ----------------
    if args.out is None:
        suffix = args.scenarios.stem.replace("synthesized_attacks_", "")
        args.out = RESULTS / f"deepcase_full_{suffix}.json"
    args.out.parent.mkdir(parents=True, exist_ok=True)

    if args.dump_raw:
        raw_path = args.out.with_name(args.out.stem + "_with_raw.json")
        raw_path.write_text(json.dumps(all_results, separators=(",", ":")))
        print(f"Saved raw: {raw_path}")
        for r in all_results:
            r.pop("raw_scores", None)
    args.out.write_text(json.dumps(all_results, indent=2))
    print(f"Saved: {args.out}")

    # ---------------- Aggregate ----------------
    by_scen = defaultdict(list)
    for r in all_results:
        by_scen[r["scenario_id"]].append(r)
    print("\n" + "=" * 96)
    print(f"{'scen':<14} {'target':<35}  {'AUROC':>9}  {'AUPRC':>7}  "
          f"{'TPR@0.1%':>9}  {'TPR@1%':>7}")
    print("-" * 96)
    final = {}
    for scen_id in sorted(by_scen.keys()):
        rs = by_scen[scen_id]
        aurocs = [r["metrics"]["auroc"]      for r in rs]
        auprcs = [r["metrics"]["auprc"]      for r in rs]
        tprs1  = [r["metrics"]["tpr_at_001"] for r in rs]
        tprs10 = [r["metrics"]["tpr_at_01"]  for r in rs]
        target = rs[0]["target_nhi"][:35]
        print(f"{scen_id:<14} {target:<35}  "
              f"{np.mean(aurocs):.3f}±{np.std(aurocs):.2f}  "
              f"{np.mean(auprcs):.3f}    "
              f"{np.mean(tprs1):.3f}     "
              f"{np.mean(tprs10):.3f}")
        final[scen_id] = {
            "target":     target,
            "auroc_mean": float(np.mean(aurocs)),
            "auroc_std":  float(np.std(aurocs)),
            "auprc_mean": float(np.mean(auprcs)),
            "tpr_at_001": float(np.mean(tprs1)),
            "tpr_at_01":  float(np.mean(tprs10)),
        }
    print("-" * 96)
    if final:
        print(f"{'MEAN':<14} {'':<35}  "
              f"{np.mean([v['auroc_mean'] for v in final.values()]):.3f}     "
              f"{np.mean([v['auprc_mean'] for v in final.values()]):.3f}    "
              f"{np.mean([v['tpr_at_001'] for v in final.values()]):.3f}     "
              f"{np.mean([v['tpr_at_01']  for v in final.values()]):.3f}")

    agg_path = args.out.with_name(args.out.stem + "_aggregate.json")
    agg_path.write_text(json.dumps(final, indent=2))
    print(f"Saved aggregate: {agg_path}")


if __name__ == "__main__":
    main()
