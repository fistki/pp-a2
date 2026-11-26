"""TPP-3S evaluation driver — mirrors eval_deepcase_full.py protocol.

Two scoring variants computed in a single forward pass:
  - tpp_3s_nll  : -log p(t_i, a_i | h_i) per event
  - tpp_3s_full : z(nll) + 0.5 * z(|s_i - 2|), where s_i is the squared
                  rescaled inter-event spacing under the Weibull mixture

Per scenario × seed:
  1. Look up target NHI's model: per_nhi/<short>.best.pt if available,
     else global_fallback.best.pt (per fallback_used.txt).
  2. Read NHI's train stream → derive per-NHI time_scale (train_dir-side)
     + last K events as RNN warmup tail.
  3. Encode scenario events using that train-derived time_scale →
     per_event_scores().
  4. Filter attack events.
  5. Encode test stream (cap MAX_TEST) → per_event_scores().
  6. Per seed: sample N_NORMAL=2000 normals, compute AUC for both variants.

Output JSON shape mirrors eval_deepcase_full.py: each record carries
`metrics` (headline = tpp_3s_full) plus a sibling `metrics_nll` so the
existing aggregation tooling reads either field.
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
sys.path.insert(0, str(HERE / "third_party"))

import importlib.util as _ilu
_a_spec = _ilu.spec_from_file_location("nhi_tpp3s_adapter", HERE / "adapter.py")
_adapter = _ilu.module_from_spec(_a_spec); _a_spec.loader.exec_module(_adapter)
_s_spec = _ilu.spec_from_file_location("nhi_tpp3s_score", HERE / "score.py")
_score = _ilu.module_from_spec(_s_spec); _s_spec.loader.exec_module(_score)

load_vocab = _adapter.load_vocab
safe_short = _adapter.safe_short
parse_t = _adapter.parse_t
load_model = _score.load_model
per_event_scores = _score.per_event_scores
score_nll_variant = _score.score_nll
score_full_variant = _score.score_full


ROOT      = Path("/path/to/repo")
DATA_DIR  = ROOT / "output" / "sub_nhi_check" / "all_nhi_v2"
RESULTS   = ROOT / "csgad_baseline" / "results"
SCENARIOS_V3 = ROOT / "data" / "synthesized_attacks_v3.json"

N_NORMAL = 2000
SEEDS    = [42, 43, 44, 45, 46]
MAX_TEST = 10000              # matches eval_deepcase_full
TRAIN_TAIL_LEN = 1024         # last K train events as RNN warmup


# ---------------------------------------------------------------------------
# Metric helpers (identical to eval_deepcase_full.py)
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# IO helpers
# ---------------------------------------------------------------------------

def event_action(e: dict) -> str:
    return e.get("a") or e.get("action") or ""


def event_time_iso(e: dict) -> str:
    return e.get("t") or e.get("t_iso") or ""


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


def load_train_events(short: str) -> list[tuple[float, str]]:
    """Read NHI train stream → list of (t_unix, action) pairs, time-sorted."""
    p = DATA_DIR / f"events_train_{short}.jsonl"
    if not p.exists():
        return []
    pairs: list[tuple[float, str]] = []
    with p.open() as f:
        for line in f:
            rec = json.loads(line)
            t = rec.get("t", "")
            t_unix = parse_t(t) if isinstance(t, str) else float(t or 0.0)
            pairs.append((t_unix, rec.get("a", "")))
    pairs.sort(key=lambda x: x[0])
    return pairs


# ---------------------------------------------------------------------------
# Encoding with a fixed (train-derived) time_scale
# ---------------------------------------------------------------------------

def derive_time_scale(pairs: list[tuple[float, str]]) -> float:
    """Replicate adapter.encode_nhi_stream's per-NHI time_scale derivation
    (mean of log1p(Δt) over positive inter-times). Returns 1.0 on degenerate
    input."""
    if len(pairs) < 2:
        return 1.0
    t = np.array([p[0] for p in pairs], dtype=np.float64)
    raw = t - t[0]
    dt_raw = np.diff(raw, prepend=0.0)
    dt_log = np.log1p(np.clip(dt_raw, 0.0, None))
    positives = dt_log[1:][dt_log[1:] > 0]
    if len(positives) == 0:
        return 1.0
    scale = float(positives.mean())
    if not np.isfinite(scale) or scale <= 0:
        return 1.0
    return scale


def encode_with_scale(
    pairs: list[tuple[float, str]],
    vocab: dict[str, int],
    unk_id: int,
    time_scale: float,
) -> dict[str, np.ndarray]:
    """Apply the same log1p(Δt)/time_scale + 1e-3 floor as
    adapter.encode_nhi_stream, but using a caller-provided time_scale so the
    train-time scale is reused at eval time (avoids per-stream rescale drift)."""
    if not pairs:
        return {
            "arrival_times": np.empty(0, dtype=np.float64),
            "marks": np.empty(0, dtype=np.int64),
            "t_max": 0.0,
        }
    pairs = sorted(pairs, key=lambda x: x[0])
    t = np.array([p[0] for p in pairs], dtype=np.float64)
    raw = t - t[0]
    dt_raw = np.diff(raw, prepend=0.0)
    dt_log = np.log1p(np.clip(dt_raw, 0.0, None))
    dt_norm = dt_log / max(time_scale, 1e-12) + 1e-3
    arr = np.cumsum(dt_norm)
    marks = np.array([vocab.get(p[1], unk_id) for p in pairs], dtype=np.int64)
    return {
        "arrival_times": arr,
        "marks": marks,
        "t_max": float(arr[-1] + 1.0),
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", type=Path, required=True,
                    help="Train artifact dir (containing per_nhi/, "
                         "global_fallback.best.pt, action_vocab.json, "
                         "fallback_used.txt).")
    ap.add_argument("--ckpt-suffix", type=str, default=".best.pt",
                    choices=[".best.pt", ".pt"],
                    help="Which ckpt to load per NHI (default .best.pt).")
    ap.add_argument("--scenarios", type=Path, default=SCENARIOS_V3)
    ap.add_argument("--out", type=Path, default=None,
                    help="Output JSON path; default RESULTS/tpp3s_full_"
                         "<scen-stem>.json")
    ap.add_argument("--seeds", type=str, default=None,
                    help="Comma-separated; defaults to 42,43,44,45,46.")
    ap.add_argument("--train-tail-len", type=int, default=TRAIN_TAIL_LEN)
    ap.add_argument("--dump-raw", action="store_true")
    ap.add_argument("--device", type=str, default=None)
    args = ap.parse_args()

    device = args.device or ("mps" if torch.backends.mps.is_available() else "cpu")
    seeds = [int(s) for s in args.seeds.split(",")] if args.seeds else SEEDS

    run_dir: Path = args.run_dir
    vocab_path = run_dir / "action_vocab.json"
    fallback_path = run_dir / "fallback_used.txt"
    fallback_ckpt = run_dir / f"global_fallback{args.ckpt_suffix}"

    if not vocab_path.exists():
        raise FileNotFoundError(f"No vocab at {vocab_path}")
    if not fallback_ckpt.exists():
        raise FileNotFoundError(f"No global_fallback ckpt at {fallback_ckpt}")

    fallback_set: set[str] = set()
    if fallback_path.exists():
        fallback_set = set(
            line.strip() for line in fallback_path.read_text().splitlines()
            if line.strip()
        )

    vocab, vocab_size = load_vocab(vocab_path)
    unk_id = vocab_size

    print("=" * 80)
    print("TPP-3S FULL evaluation (Shchur NeurIPS 2021 baseline)")
    print("=" * 80)
    print(f"run_dir   : {run_dir}")
    print(f"ckpt_sfx  : {args.ckpt_suffix}")
    print(f"scenarios : {args.scenarios}")
    print(f"device    : {device}")
    print(f"seeds     : {seeds}")
    print(f"vocab     : {vocab_size} actions (UNK={unk_id})")
    print(f"fallback  : {len(fallback_set)} cold-start NHIs → global_fallback")

    # Lazy model cache. Loading a model is ~0.2s but each NHI is referenced
    # by multiple scenarios; cache to avoid redundant loads.
    model_cache: dict[str, object] = {}
    tail_cache: dict[str, dict] = {}  # nhi_short → {"tail": stream_dict, "time_scale": float}

    def get_model_for_nhi(short: str):
        key = "__fallback__" if short in fallback_set else short
        if key in model_cache:
            return model_cache[key]
        if key == "__fallback__":
            ckpt_path = fallback_ckpt
        else:
            ckpt_path = run_dir / "per_nhi" / f"{short}{args.ckpt_suffix}"
            if not ckpt_path.exists():
                print(f"  [warn] no per-NHI ckpt at {ckpt_path}, "
                      f"falling back to global_fallback")
                ckpt_path = fallback_ckpt
                key = "__fallback__"
                if key in model_cache:
                    return model_cache[key]
        m = load_model(ckpt_path, device=device)
        model_cache[key] = m
        return m

    def get_tail_for_nhi(short: str) -> tuple[dict, float]:
        """Return (train_tail_stream, time_scale) for the given NHI.
        time_scale is derived from the *full* train stream so it matches the
        scale that train.py implicitly used at training time."""
        if short in tail_cache:
            c = tail_cache[short]
            return c["tail"], c["time_scale"]
        pairs = load_train_events(short)
        ts = derive_time_scale(pairs)
        if not pairs:
            tail_stream = {"arrival_times": np.empty(0, dtype=np.float64),
                           "marks": np.empty(0, dtype=np.int64)}
        else:
            tail_pairs = pairs[-args.train_tail_len:]
            enc = encode_with_scale(tail_pairs, vocab, unk_id, ts)
            tail_stream = {
                "arrival_times": enc["arrival_times"],
                "marks": enc["marks"],
            }
        tail_cache[short] = {"tail": tail_stream, "time_scale": ts}
        return tail_stream, ts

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

        # --- Resolve model + tail + time_scale ---
        train_pairs_exist = (DATA_DIR / f"events_train_{short}.jsonl").exists()
        if not train_pairs_exist and short not in fallback_set:
            print(f"  {scen_id}: SKIP (no train stream for {short})")
            continue
        try:
            model = get_model_for_nhi(short)
        except FileNotFoundError as e:
            print(f"  {scen_id}: SKIP (no ckpt — {e})")
            continue
        tail_stream, time_scale = get_tail_for_nhi(short)

        # --- Scenario events, sorted by time, encoded under train scale ---
        scen_events_raw = scen["events"]
        order = sorted(range(len(scen_events_raw)),
                       key=lambda i: event_time_iso(scen_events_raw[i]))
        scen_events = [scen_events_raw[i] for i in order]
        is_attack = np.array([
            (e.get("phase", "attack") or "attack").startswith("attack")
            for e in scen_events
        ], dtype=bool)
        if not is_attack.any():
            continue
        scen_pairs = [
            (parse_t(event_time_iso(e)) if event_time_iso(e) else 0.0,
             event_action(e))
            for e in scen_events
        ]
        scen_enc = encode_with_scale(scen_pairs, vocab, unk_id, time_scale)
        scen_out = per_event_scores(
            model,
            train_tail=tail_stream,
            test_stream={"arrival_times": scen_enc["arrival_times"],
                         "marks": scen_enc["marks"],
                         "t_max": scen_enc["t_max"]},
            device=device,
        )
        scen_nll = score_nll_variant(scen_out)
        scen_full = score_full_variant(scen_out)
        atk_nll = scen_nll[is_attack]
        atk_full = scen_full[is_attack]

        # --- Test stream, scored once per scenario ---
        test_evs = load_test_events(short)
        if len(test_evs) < 50:
            print(f"  {scen_id}: SKIP (only {len(test_evs)} test events)")
            continue
        if len(test_evs) > MAX_TEST:
            test_evs = test_evs[:MAX_TEST]
        test_pairs = [
            (parse_t(event_time_iso(e)) if event_time_iso(e) else 0.0,
             event_action(e))
            for e in test_evs
        ]
        test_enc = encode_with_scale(test_pairs, vocab, unk_id, time_scale)
        test_out = per_event_scores(
            model,
            train_tail=tail_stream,
            test_stream={"arrival_times": test_enc["arrival_times"],
                         "marks": test_enc["marks"],
                         "t_max": test_enc["t_max"]},
            device=device,
        )
        test_nll = score_nll_variant(test_out)
        test_full = score_full_variant(test_out)

        # --- Per-seed sampling ---
        n_test = len(test_evs)
        for seed in seeds:
            rng = random.Random(seed)
            if n_test >= N_NORMAL:
                norm_idx = rng.sample(range(n_test), N_NORMAL)
            else:
                norm_idx = [rng.randrange(n_test) for _ in range(N_NORMAL)]
            norm_idx_a = np.asarray(norm_idx)
            norm_nll = test_nll[norm_idx_a]
            norm_full = test_full[norm_idx_a]
            m_full = auc_pair(atk_full.tolist(), norm_full.tolist())
            m_nll = auc_pair(atk_nll.tolist(), norm_nll.tolist())
            entry = {
                "scenario_id":  scen_id,
                "seed":         seed,
                "target_nhi":   target_name,
                "attack_class": attack_class,
                "n_attack":     int(is_attack.sum()),
                "n_normal":     int(len(norm_full)),
                "metrics":      m_full,   # headline variant = tpp_3s_full
                "metrics_nll":  m_nll,    # sibling
                "model_route":  "fallback" if short in fallback_set else "per_nhi",
                "time_scale":   float(time_scale),
            }
            if args.dump_raw:
                entry["raw_scores"] = {
                    "tpp_3s_nll": {
                        "attack": [float(x) for x in atk_nll.tolist()],
                        "normal": [float(x) for x in norm_nll.tolist()],
                    },
                    "tpp_3s_full": {
                        "attack": [float(x) for x in atk_full.tolist()],
                        "normal": [float(x) for x in norm_full.tolist()],
                    },
                }
            all_results.append(entry)
            print(f"  {scen_id:<14} seed={seed}  "
                  f"AUROC[full]={m_full['auroc']:.3f}  "
                  f"AUROC[nll]={m_nll['auroc']:.3f}  "
                  f"AUPRC[full]={m_full['auprc']:.3f}  "
                  f"TPR@1%[full]={m_full['tpr_at_01']:.3f}  "
                  f"({'FB' if short in fallback_set else 'PN'})",
                  flush=True)

    print(f"\nTotal eval wall time: {time.time()-t_start:.1f}s")

    # ---------------- Output ----------------
    if args.out is None:
        suffix = args.scenarios.stem.replace("synthesized_attacks_", "")
        args.out = RESULTS / f"tpp3s_full_{suffix}.json"
    args.out.parent.mkdir(parents=True, exist_ok=True)

    if args.dump_raw:
        raw_path = args.out.with_name(args.out.stem + "_with_raw.json")
        raw_path.write_text(json.dumps(all_results, separators=(",", ":")))
        print(f"Saved raw: {raw_path}")
        for r in all_results:
            r.pop("raw_scores", None)
    args.out.write_text(json.dumps(all_results, indent=2))
    print(f"Saved: {args.out}")

    # ---------------- Aggregate (per train-seed) ----------------
    by_scen = defaultdict(list)
    for r in all_results:
        by_scen[r["scenario_id"]].append(r)
    print("\n" + "=" * 110)
    print(f"{'scen':<14} {'target':<32}  "
          f"{'AUROC[full]':>12}  {'AUPRC[full]':>12}  "
          f"{'AUROC[nll]':>12}  {'TPR@0.1%[full]':>16}  {'TPR@1%[full]':>14}")
    print("-" * 110)
    final = {}
    for scen_id in sorted(by_scen.keys()):
        rs = by_scen[scen_id]
        a_full  = [r["metrics"]["auroc"]      for r in rs]
        p_full  = [r["metrics"]["auprc"]      for r in rs]
        t01_f   = [r["metrics"]["tpr_at_001"] for r in rs]
        t1_f    = [r["metrics"]["tpr_at_01"]  for r in rs]
        a_nll   = [r["metrics_nll"]["auroc"]  for r in rs]
        p_nll   = [r["metrics_nll"]["auprc"]  for r in rs]
        target = rs[0]["target_nhi"][:32]
        print(f"{scen_id:<14} {target:<32}  "
              f"{np.mean(a_full):.3f}±{np.std(a_full):.2f}  "
              f"{np.mean(p_full):.3f}±{np.std(p_full):.2f}  "
              f"{np.mean(a_nll):.3f}±{np.std(a_nll):.2f}  "
              f"{np.mean(t01_f):.3f}             "
              f"{np.mean(t1_f):.3f}")
        final[scen_id] = {
            "target":         target,
            # tpp_3s_full headline
            "auroc_mean":     float(np.mean(a_full)),
            "auroc_std":      float(np.std(a_full)),
            "auprc_mean":     float(np.mean(p_full)),
            "tpr_at_001":     float(np.mean(t01_f)),
            "tpr_at_01":      float(np.mean(t1_f)),
            # tpp_3s_nll sibling (same field names but _nll suffixed)
            "auroc_mean_nll": float(np.mean(a_nll)),
            "auprc_mean_nll": float(np.mean(p_nll)),
        }
    print("-" * 110)
    if final:
        print(f"{'MEAN':<14} {'':<32}  "
              f"{np.mean([v['auroc_mean'] for v in final.values()]):.3f}         "
              f"{np.mean([v['auprc_mean'] for v in final.values()]):.3f}         "
              f"{np.mean([v['auroc_mean_nll'] for v in final.values()]):.3f}         "
              f"{np.mean([v['tpr_at_001'] for v in final.values()]):.3f}             "
              f"{np.mean([v['tpr_at_01']  for v in final.values()]):.3f}")

    agg_path = args.out.with_name(args.out.stem + "_aggregate.json")
    agg_path.write_text(json.dumps(final, indent=2))
    print(f"Saved aggregate: {agg_path}")


if __name__ == "__main__":
    main()
