"""DeepCASE — INJECTION-based evaluation (Direction 8 protocol).

Differs from `eval_deepcase_full.py` (in-isolation protocol) by merging
attack events into the NHI's test stream at their timestamps, scoring
the combined stream as one sequence, and extracting attack-event scores
by phase mask.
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

import importlib.util as _ilu
_a_spec = _ilu.spec_from_file_location("nhi_deepcase_adapter", HERE / "adapter.py")
_adapter = _ilu.module_from_spec(_a_spec); _a_spec.loader.exec_module(_adapter)
_s_spec = _ilu.spec_from_file_location("nhi_deepcase_score", HERE / "score.py")
_score = _ilu.module_from_spec(_s_spec); _s_spec.loader.exec_module(_score)

load_vocab = _adapter.load_vocab
safe_short = _adapter.safe_short
load_model = _score.load_model
load_train_tails = _score.load_train_tails
score_stream = _score.score_stream


ROOT      = Path("/path/to/repo")
DATA_DIR  = ROOT / "output" / "sub_nhi_check" / "all_nhi_v2"
RESULTS   = ROOT / "csgad_baseline" / "results"
DEFAULT_SCENARIOS = ROOT / "data" / "synthesized_attacks_v6.json"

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
    out.sort(key=lambda x: x.get("t") or "")
    return out


def event_action(e: dict) -> str:
    return e.get("a") or e.get("action") or ""


def event_time(e: dict) -> str:
    return e.get("t") or e.get("t_iso") or ""


def merge_test_and_attack(test_evs: list[dict], atk_evs: list[dict]
                            ) -> tuple[list[dict], np.ndarray]:
    tagged = [(e, False) for e in test_evs] + [(e, True) for e in atk_evs]
    tagged.sort(key=lambda x: event_time(x[0]))
    events = [t[0] for t in tagged]
    is_attack = np.array([t[1] for t in tagged], dtype=bool)
    return events, is_attack


def encode_actions(events: list[dict], vocab: dict[str, int], unk_id: int
                    ) -> np.ndarray:
    arr = np.empty(len(events), dtype=np.int32)
    for i, e in enumerate(events):
        arr[i] = vocab.get(event_action(e), unk_id)
    return arr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--ckpt", type=Path, default=None)
    ap.add_argument("--scenarios", type=Path, default=DEFAULT_SCENARIOS)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--T-ctx", type=int, default=T_CTX_DEFAULT)
    ap.add_argument("--seeds", type=str, default=None)
    ap.add_argument("--dump-raw", action="store_true")
    ap.add_argument("--device", type=str, default=None)
    ap.add_argument("--burst_window", type=int, default=1,
                    help="Single-W causal sliding-sum on per-event score. W=1 disables.")
    ap.add_argument("--fairstreams", type=str, default=None,
                    help="Dir of dump_fair_streams.py output: score per-trial fair "
                         "mid-stream jittered streams, attack vs matched pool-half.")
    args = ap.parse_args()
    burst_W = args.burst_window if args.burst_window > 1 else 0

    device = args.device or ("mps" if torch.backends.mps.is_available() else "cpu")
    seeds = [int(s) for s in args.seeds.split(",")] if args.seeds else SEEDS

    run_dir = args.run_dir
    ckpt = args.ckpt or (run_dir / "ctx_final.pt")
    if not ckpt.exists():
        raise FileNotFoundError(f"No ckpt at {ckpt}")
    vocab_path = run_dir / "action_vocab.json"
    tails_path = run_dir / "train_tails.npz"

    print("=" * 84)
    print("DeepCASE INJECTION evaluation (Direction 8) on v6")
    print("=" * 84)
    print(f"run_dir   : {run_dir}")
    print(f"ckpt      : {ckpt}")
    print(f"scenarios : {args.scenarios}")
    print(f"device    : {device}")
    print(f"seeds     : {seeds}")

    vocab, vocab_size = load_vocab(vocab_path)
    unk_id = vocab_size
    input_size = vocab_size + 1
    print(f"vocab     : {vocab_size} actions (UNK={unk_id})")

    tails = load_train_tails(tails_path)
    blob_cfg = torch.load(ckpt, map_location="cpu", weights_only=False)["config"]
    hidden = blob_cfg.get("hidden", 256)
    model = load_model(ckpt, input_size=input_size, hidden_size=hidden,
                        T_ctx=args.T_ctx, device=device)
    n_params = sum(p.numel() for p in model.parameters())
    print(f"model     : LSTM hidden={hidden}  params={n_params}")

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

        atk_evs = [e for e in scen["events"]
                   if (e.get("phase", "attack") or "attack").startswith("attack")]
        if not atk_evs:
            continue

        # ── FAIR-INJECTION mode: per-trial mid-stream jittered streams ──
        if args.fairstreams:
            fpath = Path(args.fairstreams) / f"{scen_id}.json"
            if not fpath.exists():
                print(f"  {scen_id}: SKIP (no fair stream)")
                continue
            fblob = json.loads(fpath.read_text())
            for ti, trial in enumerate(fblob["trials"]):
                evs = trial["events"]
                is_a = np.array(trial["is_attack"], dtype=bool)
                cids = encode_actions(evs, vocab, unk_id)
                cs = score_stream(model, cids, tail, T_ctx=args.T_ctx, device=device)
                if burst_W:
                    c = np.cumsum(cs); c2 = c.copy()
                    if len(cs) > burst_W: c2[burst_W:] = c[burst_W:] - c[:-burst_W]
                    cs = c2
                norm_idx = np.where(~is_a)[0]
                half = len(norm_idx) // 2
                eval_neg = norm_idx[half:]
                m = auc_pair(cs[is_a].tolist(), cs[eval_neg].tolist())
                row = {
                    "scenario_id": scen_id, "seed": ti,
                    "target_nhi": target_name, "attack_class": attack_class,
                    "scenario_class": scen.get("scenario_class", "?"),
                    "n_attack": int(is_a.sum()), "metrics": m}
                if args.dump_raw:
                    # Per-event scores, attack vs matched pool-half (norm_idx[half:]),
                    # orientation: attack=positive, higher=more anomalous (=auc_pair input).
                    row["raw_attack"] = [float(x) for x in cs[is_a].tolist()]
                    row["raw_neg"] = [float(x) for x in cs[eval_neg].tolist()]
                all_results.append(row)
            print(f"  {scen_id:<14} fair {len(fblob['trials'])} trials scored", flush=True)
            continue

        test_evs = load_test_events(short)
        if len(test_evs) < 50:
            print(f"  {scen_id}: SKIP (only {len(test_evs)} test events)")
            continue
        if len(test_evs) > MAX_TEST:
            test_evs = test_evs[:MAX_TEST]

        # ── Merge by timestamp; encode the combined stream once ──
        combined, is_attack = merge_test_and_attack(test_evs, atk_evs)
        combined_ids = encode_actions(combined, vocab, unk_id)
        combined_scores = score_stream(model, combined_ids, tail,
                                        T_ctx=args.T_ctx, device=device)
        if burst_W:
            cs = np.cumsum(combined_scores)
            cs2 = cs.copy()
            if len(combined_scores) > burst_W:
                cs2[burst_W:] = cs[burst_W:] - cs[:-burst_W]
            combined_scores = cs2
        atk_scores = combined_scores[is_attack]
        normal_idx_all = np.where(~is_attack)[0]
        n_attack = int(is_attack.sum())

        # ── Per-seed normal sampling from the same combined-stream NORMAL pool ──
        for seed in seeds:
            rng = random.Random(seed)
            if normal_idx_all.size >= N_NORMAL:
                norm_idx = rng.sample(normal_idx_all.tolist(), N_NORMAL)
            else:
                norm_idx = [rng.choice(normal_idx_all.tolist())
                            for _ in range(N_NORMAL)]
            norm_scores = combined_scores[np.asarray(norm_idx)]
            m = auc_pair(atk_scores.tolist(), norm_scores.tolist())
            entry = {
                "scenario_id":  scen_id,
                "seed":         seed,
                "target_nhi":   target_name,
                "attack_class": attack_class,
                "n_attack":     n_attack,
                "n_normal":     int(len(norm_scores)),
                "n_normal_combined": int(normal_idx_all.size),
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
                  f"AUPRC={m['auprc']:.3f}  TPR@1%={m['tpr_at_01']:.3f}",
                  flush=True)

    print(f"\nTotal eval wall time: {time.time()-t_start:.1f}s")

    if args.out is None:
        suffix = args.scenarios.stem.replace("synthesized_attacks_", "")
        burst_tag = f"_burst{burst_W}" if burst_W else ""
        args.out = RESULTS / f"deepcase_inject{burst_tag}_{suffix}.json"
    args.out.parent.mkdir(parents=True, exist_ok=True)

    if args.dump_raw and not args.fairstreams:
        raw_path = args.out.with_name(args.out.stem + "_with_raw.json")
        raw_path.write_text(json.dumps(all_results, separators=(",", ":")))
        print(f"Saved raw: {raw_path}")
        for r in all_results:
            r.pop("raw_scores", None)
    args.out.write_text(json.dumps(all_results, indent=2))
    print(f"Saved: {args.out}")

    # ── 5-seed aggregate ──
    by_scen = defaultdict(list)
    for r in all_results:
        by_scen[r["scenario_id"]].append(r)
    final = {}
    print("\n" + "=" * 96)
    print(f"{'scen':<14} {'target':<35}  {'AUROC':>9}  {'AUPRC':>7}  {'TPR@1%':>7}")
    print("-" * 96)
    for scen_id in sorted(by_scen.keys()):
        rs = by_scen[scen_id]
        aurocs = [r["metrics"]["auroc"]      for r in rs]
        auprcs = [r["metrics"]["auprc"]      for r in rs]
        tprs10 = [r["metrics"]["tpr_at_01"]  for r in rs]
        target = rs[0]["target_nhi"][:35]
        print(f"{scen_id:<14} {target:<35}  "
              f"{np.mean(aurocs):.3f}±{np.std(aurocs):.2f}  "
              f"{np.mean(auprcs):.3f}    "
              f"{np.mean(tprs10):.3f}")
        final[scen_id] = {
            "target":     target,
            "auroc_mean": float(np.mean(aurocs)),
            "auroc_std":  float(np.std(aurocs)),
            "auprc_mean": float(np.mean(auprcs)),
            "tpr_at_001": float(np.mean([r["metrics"]["tpr_at_001"] for r in rs])),
            "tpr_at_01":  float(np.mean(tprs10)),
        }
    agg_path = args.out.with_name(args.out.stem + "_aggregate.json")
    agg_path.write_text(json.dumps(final, indent=2))
    print(f"Saved aggregate: {agg_path}")


if __name__ == "__main__":
    main()
