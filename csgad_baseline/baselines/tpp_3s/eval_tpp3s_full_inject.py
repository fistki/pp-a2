"""TPP-3S — INJECTION-based evaluation (Direction 8 protocol).

Differs from `eval_tpp3s_full.py` by merging attack events into the NHI
test stream by timestamp, encoding the combined stream once (using the
train-derived time_scale), and extracting attack-event scores by phase
mask.

Emits both `tpp_3s_full` (headline) and `tpp_3s_nll` (sibling).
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


ROOT      = HERE.parent.parent.parent  # csgad_baseline/baselines/tpp_3s → repo root
DATA_DIR  = ROOT / "output" / "sub_nhi_check" / "all_nhi_v2"
RESULTS   = ROOT / "csgad_baseline" / "results"
DEFAULT_SCENARIOS = ROOT / "data" / "synthesized_attacks_v6.json"

N_NORMAL = 2000
SEEDS    = [42, 43, 44, 45, 46]
MAX_TEST = 10000
TRAIN_TAIL_LEN = 1024


def auc_pair(atk, norm):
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


def load_train_events(short: str):
    p = DATA_DIR / f"events_train_{short}.jsonl"
    if not p.exists():
        return []
    pairs = []
    with p.open() as f:
        for line in f:
            rec = json.loads(line)
            t = rec.get("t", "")
            t_unix = parse_t(t) if isinstance(t, str) else float(t or 0.0)
            pairs.append((t_unix, rec.get("a", "")))
    pairs.sort(key=lambda x: x[0])
    return pairs


def derive_time_scale(pairs) -> float:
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


def encode_with_scale(pairs, vocab, unk_id, time_scale):
    if not pairs:
        return {"arrival_times": np.empty(0, dtype=np.float64),
                "marks": np.empty(0, dtype=np.int64), "t_max": 0.0}
    pairs = sorted(pairs, key=lambda x: x[0])
    t = np.array([p[0] for p in pairs], dtype=np.float64)
    raw = t - t[0]
    dt_raw = np.diff(raw, prepend=0.0)
    dt_log = np.log1p(np.clip(dt_raw, 0.0, None))
    dt_norm = dt_log / max(time_scale, 1e-12) + 1e-3
    arr = np.cumsum(dt_norm)
    marks = np.array([vocab.get(p[1], unk_id) for p in pairs], dtype=np.int64)
    return {"arrival_times": arr, "marks": marks,
            "t_max": float(arr[-1] + 1.0)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--ckpt-suffix", type=str, default=".best.pt",
                    choices=[".best.pt", ".pt"])
    ap.add_argument("--scenarios", type=Path, default=DEFAULT_SCENARIOS)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--seeds", type=str, default=None)
    ap.add_argument("--train-tail-len", type=int, default=TRAIN_TAIL_LEN)
    ap.add_argument("--dump-raw", action="store_true")
    ap.add_argument("--device", type=str, default=None)
    ap.add_argument("--burst_window", type=int, default=1,
                    help="Single-W causal sliding-sum on both nll/full per-event scores.")
    ap.add_argument("--fairstreams", type=str, default=None,
                    help="Dir of dump_fair_streams.py output: score per-trial "
                         "mid-stream jittered fair-injected streams (kills the "
                         "contiguous/truncation timing side-channel).")
    args = ap.parse_args()
    burst_W = args.burst_window if args.burst_window > 1 else 0

    device = args.device or ("mps" if torch.backends.mps.is_available() else "cpu")
    seeds = [int(s) for s in args.seeds.split(",")] if args.seeds else SEEDS

    run_dir = args.run_dir
    vocab_path = run_dir / "action_vocab.json"
    fallback_path = run_dir / "fallback_used.txt"
    fallback_ckpt = run_dir / f"global_fallback{args.ckpt_suffix}"
    if not vocab_path.exists():
        raise FileNotFoundError(f"No vocab at {vocab_path}")
    if not fallback_ckpt.exists():
        raise FileNotFoundError(f"No global_fallback ckpt at {fallback_ckpt}")

    fallback_set = set()
    if fallback_path.exists():
        fallback_set = set(line.strip() for line in fallback_path.read_text().splitlines()
                           if line.strip())

    vocab, vocab_size = load_vocab(vocab_path)
    unk_id = vocab_size

    print("=" * 80)
    print("TPP-3S INJECTION evaluation (Direction 8) on v6")
    print("=" * 80)
    print(f"run_dir   : {run_dir}")
    print(f"scenarios : {args.scenarios}")
    print(f"device    : {device}")
    print(f"seeds     : {seeds}")
    print(f"vocab     : {vocab_size} actions")
    print(f"fallback  : {len(fallback_set)} cold-start NHIs")

    model_cache: dict = {}
    tail_cache: dict = {}

    def get_model_for_nhi(short):
        key = "__fallback__" if short in fallback_set else short
        if key in model_cache:
            return model_cache[key]
        if key == "__fallback__":
            ckpt_path = fallback_ckpt
        else:
            ckpt_path = run_dir / "per_nhi" / f"{short}{args.ckpt_suffix}"
            if not ckpt_path.exists():
                ckpt_path = fallback_ckpt
                key = "__fallback__"
                if key in model_cache:
                    return model_cache[key]
        m = load_model(ckpt_path, device=device)
        model_cache[key] = m
        return m

    def get_tail_for_nhi(short):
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
            tail_stream = {"arrival_times": enc["arrival_times"], "marks": enc["marks"]}
        tail_cache[short] = {"tail": tail_stream, "time_scale": ts}
        return tail_stream, ts

    synth = json.loads(args.scenarios.read_text())
    scenarios = synth["scenarios"]
    print(f"scenarios : {len(scenarios)}")

    all_results = []
    t_start = time.time()
    for scen in scenarios:
        scen_id = scen["scenario_id"]
        pk = scen["target_nhi"]
        target_name = scen.get("target_nhi_name", pk)
        attack_class = scen.get("attack_class", "")
        short = safe_short(pk)

        if not (DATA_DIR / f"events_train_{short}.jsonl").exists() and short not in fallback_set:
            print(f"  {scen_id}: SKIP (no train stream for {short})")
            continue
        try:
            model = get_model_for_nhi(short)
        except FileNotFoundError as e:
            print(f"  {scen_id}: SKIP ({e})")
            continue
        tail_stream, time_scale = get_tail_for_nhi(short)

        atk_evs = [e for e in scen["events"]
                   if (e.get("phase", "attack") or "attack").startswith("attack")]
        if not atk_evs:
            continue

        # ── FAIR-INJECTION mode: score per-trial mid-stream jittered streams ──
        if args.fairstreams:
            fpath = Path(args.fairstreams) / f"{scen_id}.json"
            if not fpath.exists():
                print(f"  {scen_id}: SKIP (no fair stream {fpath})")
                continue
            fblob = json.loads(fpath.read_text())
            def _swf(x, W):
                cs = np.cumsum(x); o = cs.copy()
                if len(x) > W: o[W:] = cs[W:] - cs[:-W]
                return o
            for ti, trial in enumerate(fblob["trials"]):
                evs = trial["events"]
                is_a = np.array(trial["is_attack"], dtype=bool)
                pairs = [(parse_t(e["t"]) if e.get("t") else 0.0, e["a"]) for e in evs]
                enc = encode_with_scale(pairs, vocab, unk_id, time_scale)
                out = per_event_scores(
                    model, train_tail=tail_stream,
                    test_stream={"arrival_times": enc["arrival_times"],
                                 "marks": enc["marks"], "t_max": enc["t_max"]},
                    device=device)
                nll = score_nll_variant(out); full = score_full_variant(out)
                if burst_W:
                    nll = _swf(nll, burst_W); full = _swf(full, burst_W)
                # MATCHED protocol: evaluate attack vs the pool-half of window
                # normals (norm_idx[half:]).
                norm_idx = np.where(~is_a)[0]
                half = len(norm_idx) // 2
                eval_neg = norm_idx[half:]
                m_full = auc_pair(full[is_a].tolist(), full[eval_neg].tolist())
                m_nll  = auc_pair(nll[is_a].tolist(),  nll[eval_neg].tolist())
                rec = {
                    "scenario_id": scen_id, "seed": ti,
                    "target_nhi": target_name, "attack_class": attack_class,
                    "scenario_class": scen.get("scenario_class", "?"),
                    "n_attack": int(is_a.sum()),
                    "metrics": m_full, "metrics_nll": m_nll}
                if args.dump_raw:
                    # full-variant scores for attack (positives) vs the matched
                    # benign pool-half (negatives) — for fleet iso-recall triage.
                    rec["raw_full_attack"] = full[is_a].tolist()
                    rec["raw_full_neg"] = full[eval_neg].tolist()
                all_results.append(rec)
            print(f"  {scen_id:20s} fair {len(fblob['trials'])} trials scored")
            continue

        test_evs = load_test_events(short)
        if len(test_evs) < 50:
            print(f"  {scen_id}: SKIP (only {len(test_evs)} test events)")
            continue
        if len(test_evs) > MAX_TEST:
            test_evs = test_evs[:MAX_TEST]

        # ── Merge test + attack by timestamp ──
        tagged = [(e, False) for e in test_evs] + [(e, True) for e in atk_evs]
        tagged.sort(key=lambda x: event_time_iso(x[0]))
        combined = [t[0] for t in tagged]
        is_attack = np.array([t[1] for t in tagged], dtype=bool)
        combined_pairs = [
            (parse_t(event_time_iso(e)) if event_time_iso(e) else 0.0,
             event_action(e))
            for e in combined
        ]
        comb_enc = encode_with_scale(combined_pairs, vocab, unk_id, time_scale)
        comb_out = per_event_scores(
            model,
            train_tail=tail_stream,
            test_stream={"arrival_times": comb_enc["arrival_times"],
                         "marks":         comb_enc["marks"],
                         "t_max":         comb_enc["t_max"]},
            device=device,
        )
        comb_nll = score_nll_variant(comb_out)
        comb_full = score_full_variant(comb_out)
        if burst_W:
            def _sw(x, W):
                cs = np.cumsum(x); out = cs.copy()
                if len(x) > W: out[W:] = cs[W:] - cs[:-W]
                return out
            comb_nll  = _sw(comb_nll,  burst_W)
            comb_full = _sw(comb_full, burst_W)
        atk_nll = comb_nll[is_attack]
        atk_full = comb_full[is_attack]
        normal_idx_all = np.where(~is_attack)[0]
        n_attack = int(is_attack.sum())

        # ── Per-seed sampling from same combined stream ──
        for seed in seeds:
            rng = random.Random(seed)
            if normal_idx_all.size >= N_NORMAL:
                norm_idx = rng.sample(normal_idx_all.tolist(), N_NORMAL)
            else:
                norm_idx = [rng.choice(normal_idx_all.tolist())
                            for _ in range(N_NORMAL)]
            norm_idx_a = np.asarray(norm_idx)
            norm_nll  = comb_nll[norm_idx_a]
            norm_full = comb_full[norm_idx_a]
            m_full = auc_pair(atk_full.tolist(), norm_full.tolist())
            m_nll  = auc_pair(atk_nll.tolist(),  norm_nll.tolist())
            entry = {
                "scenario_id":  scen_id,
                "seed":         seed,
                "target_nhi":   target_name,
                "attack_class": attack_class,
                "n_attack":     n_attack,
                "n_normal":     int(len(norm_full)),
                "n_normal_combined": int(normal_idx_all.size),
                "metrics":      m_full,
                "metrics_nll":  m_nll,
                "model_route":  "fallback" if short in fallback_set else "per_nhi",
                "time_scale":   float(time_scale),
            }
            if args.dump_raw:
                entry["raw_scores"] = {
                    "tpp_3s_nll":  {"attack": [float(x) for x in atk_nll.tolist()],
                                     "normal": [float(x) for x in norm_nll.tolist()]},
                    "tpp_3s_full": {"attack": [float(x) for x in atk_full.tolist()],
                                     "normal": [float(x) for x in norm_full.tolist()]},
                }
            all_results.append(entry)
            print(f"  {scen_id:<14} seed={seed}  AUROC[full]={m_full['auroc']:.3f}  "
                  f"AUROC[nll]={m_nll['auroc']:.3f}  "
                  f"({'FB' if short in fallback_set else 'PN'})",
                  flush=True)

    print(f"\nTotal eval wall time: {time.time()-t_start:.1f}s")

    if args.out is None:
        suffix = args.scenarios.stem.replace("synthesized_attacks_", "")
        burst_tag = f"_burst{burst_W}" if burst_W else ""
        args.out = RESULTS / f"tpp3s_inject{burst_tag}_{suffix}.json"
    args.out.parent.mkdir(parents=True, exist_ok=True)

    if args.dump_raw:
        raw_path = args.out.with_name(args.out.stem + "_with_raw.json")
        raw_path.write_text(json.dumps(all_results, separators=(",", ":")))
        for r in all_results:
            r.pop("raw_scores", None)
    args.out.write_text(json.dumps(all_results, indent=2))
    print(f"Saved: {args.out}")

    # Aggregate
    by_scen = defaultdict(list)
    for r in all_results:
        by_scen[r["scenario_id"]].append(r)
    final = {}
    print("\n" + "=" * 96)
    print(f"{'scen':<14} {'target':<32}  {'AUROC[full]':>12}  {'AUROC[nll]':>12}")
    print("-" * 96)
    for scen_id in sorted(by_scen.keys()):
        rs = by_scen[scen_id]
        a_full = [r["metrics"]["auroc"] for r in rs]
        p_full = [r["metrics"]["auprc"] for r in rs]
        t01_f  = [r["metrics"]["tpr_at_001"] for r in rs]
        t1_f   = [r["metrics"]["tpr_at_01"]  for r in rs]
        a_nll  = [r["metrics_nll"]["auroc"]  for r in rs]
        p_nll  = [r["metrics_nll"]["auprc"]  for r in rs]
        target = rs[0]["target_nhi"][:32]
        print(f"{scen_id:<14} {target:<32}  "
              f"{np.mean(a_full):.3f}±{np.std(a_full):.2f}  "
              f"{np.mean(a_nll):.3f}±{np.std(a_nll):.2f}")
        final[scen_id] = {
            "target":         target,
            "auroc_mean":     float(np.mean(a_full)),
            "auroc_std":      float(np.std(a_full)),
            "auprc_mean":     float(np.mean(p_full)),
            "tpr_at_001":     float(np.mean(t01_f)),
            "tpr_at_01":      float(np.mean(t1_f)),
            "auroc_mean_nll": float(np.mean(a_nll)),
            "auprc_mean_nll": float(np.mean(p_nll)),
        }
    agg_path = args.out.with_name(args.out.stem + "_aggregate.json")
    agg_path.write_text(json.dumps(final, indent=2))
    print(f"Saved aggregate: {agg_path}")


if __name__ == "__main__":
    main()
