"""TPP-3S NLL diagnostic — break per-event NLL into mark vs time components,
count UNK tokens, and compare attack distributions against:
  (a) random normal sample from test stream (the 'official' comparator)
  (b) train-tail self-NLL (the model's own training-distribution baseline)
  (c) shuffled-action attack (a sanity that mark NLL is real signal, not
     just a constant)

This isolates whether the AUROC=0.99 result for tpp_3s_nll comes from a
genuine sequence-modeling signal or a trivial time/UNK confound.

Usage:
  python diag_nll_breakdown.py --run-dir <run_seed42> --scenarios <v3.json> \
    [--scenario-id WR-PAYLOAD-1] [--device mps]
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "third_party"))

import importlib.util as _ilu
_a_spec = _ilu.spec_from_file_location("nhi_tpp3s_adapter", HERE / "adapter.py")
_adapter = _ilu.module_from_spec(_a_spec); _a_spec.loader.exec_module(_adapter)
_s_spec = _ilu.spec_from_file_location("nhi_tpp3s_score", HERE / "score.py")
_score = _ilu.module_from_spec(_s_spec); _s_spec.loader.exec_module(_score)

# Reuse the eval driver's helpers — keep IO/encoding identical.
_e_spec = _ilu.spec_from_file_location("nhi_tpp3s_eval", HERE / "eval_tpp3s_full.py")
_eval = _ilu.module_from_spec(_e_spec); _e_spec.loader.exec_module(_eval)

load_vocab = _adapter.load_vocab
safe_short = _adapter.safe_short
parse_t = _adapter.parse_t
load_model = _score.load_model
per_event_scores = _score.per_event_scores
load_train_events = _eval.load_train_events
load_test_events = _eval.load_test_events
event_action = _eval.event_action
event_time_iso = _eval.event_time_iso
derive_time_scale = _eval.derive_time_scale
encode_with_scale = _eval.encode_with_scale

ROOT = Path("/path/to/repo")
DATA_DIR = ROOT / "output" / "sub_nhi_check" / "all_nhi_v2"
SCENARIOS_V3 = ROOT / "data" / "synthesized_attacks_v3.json"
TRAIN_TAIL_LEN = 1024
N_NORMAL = 2000


def _stats(name, x):
    x = np.asarray(x, dtype=float)
    if len(x) == 0:
        return f"{name:>12}: (empty)"
    return (f"{name:>12}: n={len(x):>4d}  "
            f"mean={x.mean():8.3f}  median={np.median(x):8.3f}  "
            f"std={x.std():8.3f}  min={x.min():8.3f}  max={x.max():8.3f}")


def _diag_scenario(scen, vocab, unk_id, run_dir, ckpt_suffix, device,
                   fallback_set):
    scen_id = scen["scenario_id"]
    pk = scen["target_nhi"]
    short = safe_short(pk)
    print("\n" + "=" * 96)
    print(f"SCENARIO {scen_id}  target={short}  "
          f"route={'fallback' if short in fallback_set else 'per_nhi'}")
    print("=" * 96)

    # --- Pick model ---
    if short in fallback_set:
        ckpt = run_dir / f"global_fallback{ckpt_suffix}"
    else:
        ckpt = run_dir / "per_nhi" / f"{short}{ckpt_suffix}"
        if not ckpt.exists():
            ckpt = run_dir / f"global_fallback{ckpt_suffix}"
    model = load_model(ckpt, device=device)

    # --- Train stream → time_scale + tail ---
    train_pairs = load_train_events(short)
    if not train_pairs:
        print("  no train stream, skip")
        return
    ts = derive_time_scale(train_pairs)
    tail_pairs = train_pairs[-TRAIN_TAIL_LEN:]
    tail_enc = encode_with_scale(tail_pairs, vocab, unk_id, ts)
    tail_stream = {"arrival_times": tail_enc["arrival_times"],
                   "marks": tail_enc["marks"]}
    print(f"  train_pairs={len(train_pairs):>6d}  "
          f"tail_used={len(tail_pairs):>4d}  time_scale={ts:.4f}")

    # --- Score train tail itself (self-NLL baseline) ---
    tail_only_out = per_event_scores(
        model,
        train_tail={"arrival_times": np.empty(0), "marks": np.empty(0)},
        test_stream={"arrival_times": tail_enc["arrival_times"],
                     "marks": tail_enc["marks"],
                     "t_max": tail_enc["t_max"]},
        device=device,
    )

    # --- Score scenario events ---
    scen_events_raw = scen["events"]
    order = sorted(range(len(scen_events_raw)),
                   key=lambda i: event_time_iso(scen_events_raw[i]))
    scen_events = [scen_events_raw[i] for i in order]
    is_attack = np.array([
        (e.get("phase", "attack") or "attack").startswith("attack")
        for e in scen_events
    ], dtype=bool)
    scen_pairs = [
        (parse_t(event_time_iso(e)) if event_time_iso(e) else 0.0,
         event_action(e))
        for e in scen_events
    ]
    scen_enc = encode_with_scale(scen_pairs, vocab, unk_id, ts)
    scen_out = per_event_scores(
        model,
        train_tail=tail_stream,
        test_stream={"arrival_times": scen_enc["arrival_times"],
                     "marks": scen_enc["marks"],
                     "t_max": scen_enc["t_max"]},
        device=device,
    )
    n_unk_attack = int((scen_enc["marks"][is_attack] == unk_id).sum())
    n_unk_cover = int((scen_enc["marks"][~is_attack] == unk_id).sum())

    # --- Score test stream ---
    test_evs = load_test_events(short)
    if len(test_evs) > 10000:
        test_evs = test_evs[:10000]
    test_pairs = [
        (parse_t(event_time_iso(e)) if event_time_iso(e) else 0.0,
         event_action(e))
        for e in test_evs
    ]
    test_enc = encode_with_scale(test_pairs, vocab, unk_id, ts)
    test_out = per_event_scores(
        model,
        train_tail=tail_stream,
        test_stream={"arrival_times": test_enc["arrival_times"],
                     "marks": test_enc["marks"],
                     "t_max": test_enc["t_max"]},
        device=device,
    )
    n_unk_test = int((test_enc["marks"] == unk_id).sum())

    # --- Shuffled-action attack: same times, shuffled marks (vocab sample) ---
    rng = np.random.default_rng(42)
    shuf_marks = scen_enc["marks"].copy()
    rng.shuffle(shuf_marks)
    shuf_out = per_event_scores(
        model,
        train_tail=tail_stream,
        test_stream={"arrival_times": scen_enc["arrival_times"],
                     "marks": shuf_marks,
                     "t_max": scen_enc["t_max"]},
        device=device,
    )

    # --- Sample N_NORMAL from test for the official-eval AUROC ---
    rng_eval = random.Random(42)
    if len(test_evs) >= N_NORMAL:
        norm_idx = np.array(rng_eval.sample(range(len(test_evs)), N_NORMAL))
    else:
        norm_idx = np.array([rng_eval.randrange(len(test_evs))
                              for _ in range(N_NORMAL)])

    def auroc(atk, norm):
        labels = np.concatenate([np.ones_like(atk), np.zeros_like(norm)])
        scores = np.concatenate([atk, norm])
        return float(roc_auc_score(labels, scores))

    atk_nll = scen_out["nll_per_event"][is_attack]
    atk_mark = scen_out["nll_mark"][is_attack]
    atk_time = scen_out["nll_time"][is_attack]
    norm_nll = test_out["nll_per_event"][norm_idx]
    norm_mark = test_out["nll_mark"][norm_idx]
    norm_time = test_out["nll_time"][norm_idx]

    print("\n  -- UNK counts --")
    print(f"  attack: {n_unk_attack}/{is_attack.sum()}  "
          f"cover: {n_unk_cover}/{(~is_attack).sum()}  "
          f"test_sample: {n_unk_test}/{len(test_evs)}")

    print("\n  -- NLL distribution (joint) --")
    print("  " + _stats("attack", atk_nll))
    print("  " + _stats("normal", norm_nll))
    print("  " + _stats("train_tail", tail_only_out["nll_per_event"]))
    print("  " + _stats("shuf_attack", shuf_out["nll_per_event"][is_attack]))

    print("\n  -- NLL: MARK component (-log p(a|h)) --")
    print("  " + _stats("attack", atk_mark))
    print("  " + _stats("normal", norm_mark))
    print("  " + _stats("train_tail", tail_only_out["nll_mark"]))
    print("  " + _stats("shuf_attack", shuf_out["nll_mark"][is_attack]))

    print("\n  -- NLL: TIME component (-log p(t|h) = -log_haz - log_surv) --")
    print("  " + _stats("attack", atk_time))
    print("  " + _stats("normal", norm_time))
    print("  " + _stats("train_tail", tail_only_out["nll_time"]))
    print("  " + _stats("shuf_attack", shuf_out["nll_time"][is_attack]))

    print("\n  -- AUROC breakdown (attack vs normal-sample) --")
    print(f"  joint  NLL : {auroc(atk_nll,  norm_nll):.3f}")
    print(f"  MARK only  : {auroc(atk_mark, norm_mark):.3f}")
    print(f"  TIME only  : {auroc(atk_time, norm_time):.3f}")

    print("\n  -- AUROC (shuffled-action 'fake-attack' vs normal-sample) --")
    print(f"  shuf joint NLL : "
          f"{auroc(shuf_out['nll_per_event'][is_attack], norm_nll):.3f}")
    print(f"  shuf MARK only : "
          f"{auroc(shuf_out['nll_mark'][is_attack],     norm_mark):.3f}")
    print(f"  shuf TIME only : "
          f"{auroc(shuf_out['nll_time'][is_attack],     norm_time):.3f}")

    # --- Random fake-attack sanity: pick 30 random normal events, label them
    #     attack, compare against another 2000-normal sample. AUROC should be
    #     ~0.5 if our metric is honest.
    rng_fa = random.Random(123)
    fake_idx = rng_fa.sample(range(len(test_evs)), int(is_attack.sum()))
    norm2_idx = rng_fa.sample(range(len(test_evs)), N_NORMAL)
    fa_nll = test_out["nll_per_event"][np.asarray(fake_idx)]
    n2_nll = test_out["nll_per_event"][np.asarray(norm2_idx)]
    print(f"\n  -- AUROC (random-test 'fake-attack' vs random-test normal) --")
    print(f"  joint NLL  : {auroc(fa_nll, n2_nll):.3f}   "
          f"(should be ~0.5 if eval is honest)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--ckpt-suffix", type=str, default=".best.pt",
                    choices=[".best.pt", ".pt"])
    ap.add_argument("--scenarios", type=Path, default=SCENARIOS_V3)
    ap.add_argument("--scenario-id", type=str, default=None,
                    help="If set, run only this scenario; else iterate all.")
    ap.add_argument("--device", type=str, default=None)
    args = ap.parse_args()

    device = args.device or ("mps" if torch.backends.mps.is_available() else "cpu")
    run_dir = args.run_dir
    vocab, vocab_size = load_vocab(run_dir / "action_vocab.json")
    unk_id = vocab_size
    fallback_set = set(
        line.strip() for line in (run_dir / "fallback_used.txt").read_text().splitlines()
        if line.strip()
    )
    synth = json.loads(args.scenarios.read_text())
    scenarios = synth["scenarios"]
    if args.scenario_id:
        scenarios = [s for s in scenarios if s["scenario_id"] == args.scenario_id]
    print(f"diag on {len(scenarios)} scenario(s)  device={device}  "
          f"vocab={vocab_size}  fallback={len(fallback_set)}")
    for scen in scenarios:
        _diag_scenario(scen, vocab, unk_id, run_dir, args.ckpt_suffix,
                       device, fallback_set)


if __name__ == "__main__":
    main()
