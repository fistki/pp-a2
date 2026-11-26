"""AIRTAG — Direction-8 (injection) evaluation on v6 scenarios.

Attack events are merged into the NHI's test stream by timestamp (N_NORMAL=2000,
MAX_TEST=10000). The scoring function is AIRTAG's OC-SVM:

  score = -ocsvm.decision_function(scaler.transform(bert_embed(serialize(e))))

Higher score ⇒ more anomalous.

Per (scenario, NHI):
  1. Build combined test+attack stream.
  2. BERT-embed each event (single forward pass per scenario).
  3. Per-NHI OC-SVM bundle → anomaly score per event.
  4. is_attack mask separates attack vs normal scores.
  5. Per-seed: shuffle normals → sample N_NORMAL=2000 → AUROC/AUPRC/TPR.

NHI sanity §7 #4 (train_inlier_frac ≥ 0.85) is reported per-scenario for
context, but does NOT filter scenarios out — per logic-first principle
(report honest results; do not silently drop weak baseline NHIs).
"""
from __future__ import annotations
import argparse
import json
import random
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import (
    average_precision_score, roc_auc_score, roc_curve,
)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from baselines.airtag.embed     import embed_texts, load_bert
from baselines.airtag.serialize import serialize_event

ROOT      = HERE.parent
DATA_DIR  = ROOT / "output" / "sub_nhi_check" / "all_nhi_v2"
RESULTS   = HERE / "results"
DEFAULT_SCENARIOS = ROOT / "data" / "synthesized_attacks_v6.json"

# AIRTAG default artifact roots.
DEFAULT_BERT_CKPT = HERE / "baselines" / "airtag" / "artifacts" / "bert" / "final"
DEFAULT_OCSVM_DIR = HERE / "baselines" / "airtag" / "artifacts" / "ocsvm" / "seed42"

N_NORMAL = 2000
SEEDS    = [42, 43, 44, 45, 46]
MAX_TEST = 10000


def safe_short(pk: str) -> str:
    return pk.split("/")[-1].replace(":", "_").replace("@", "_")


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


def normalise(e: dict) -> dict:
    """Map both test JSONL events (canonical) and v6 attack events (which may use
    `action`/`requestParameters`/etc. instead of short keys) to the short keys.

    `serialize_event` expects 'a','r','e','s','rp'."""
    return {
        "a":  e.get("a")  or e.get("action") or "",
        "r":  e.get("r")  or e.get("rinstance") or "",
        "e":  e.get("e")  or e.get("errorCode") or "",
        "s":  e.get("s")  or e.get("eventSource") or "",
        "t":  e.get("t")  or e.get("t_iso") or "",
        "rp": (e.get("rp") or e.get("requestParameters")
               or e.get("payload") or {}),
    }


def merge_test_and_attack(test_norm, atk_norm):
    tagged = [(e, False) for e in test_norm] + [(e, True) for e in atk_norm]
    tagged.sort(key=lambda x: x[0]["t"])
    events = [t[0] for t in tagged]
    is_attack = np.array([t[1] for t in tagged], dtype=bool)
    return events, is_attack


def score_events_airtag(events, bundle, model, tokenizer,
                          max_seq_length: int = 256,
                          batch_size: int = 64, device: str = "cuda") -> np.ndarray:
    """Per-event anomaly score: -decision_function(scaler(BERT[CLS](serialize(e))))."""
    if not events:
        return np.empty(0, dtype=np.float64)
    texts = [serialize_event(e) for e in events]
    X = embed_texts(texts, model, tokenizer,
                    max_seq_length=max_seq_length,
                    batch_size=batch_size, device=device)
    X_std = bundle["scaler"].transform(X)
    decision = bundle["ocsvm"].decision_function(X_std)
    return -decision.astype(np.float64)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bert_ckpt", type=str, default=str(DEFAULT_BERT_CKPT))
    ap.add_argument("--ocsvm_dir", type=str, default=str(DEFAULT_OCSVM_DIR),
                    help="Directory containing ocsvm_<NHI>.joblib + ocsvm_summary.json")
    ap.add_argument("--scenarios", type=str, default=str(DEFAULT_SCENARIOS))
    ap.add_argument("--out", type=str, default=None)
    ap.add_argument("--out-aggregate", type=str, default=None)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--batch_size", type=int, default=64)
    ap.add_argument("--max_seq_length", type=int, default=256)
    ap.add_argument("--burst_window", type=int, default=1,
                    help="Single-W causal sliding-sum on per-event OC-SVM score.")
    ap.add_argument("--fairstreams", type=str, default=None,
                    help="Dir of dump_fair_streams.py output: per-trial fair "
                         "mid-stream streams, attack vs matched pool-half.")
    ap.add_argument("--dump_raw", action="store_true",
                    help="In --fairstreams mode, also dump per-event OC-SVM "
                         "scores (attack vs matched pool-half) per trial into "
                         "each row's raw_attack/raw_neg (higher=more anomalous).")
    args = ap.parse_args()
    burst_W = args.burst_window if args.burst_window > 1 else 0

    ocsvm_dir = Path(args.ocsvm_dir)
    seed_tag = ocsvm_dir.name if ocsvm_dir.name.startswith("seed") else "seed42"
    burst_tag = f"_burst{burst_W}" if burst_W else ""
    if args.out is None:
        args.out = str(RESULTS / f"airtag_inject_{seed_tag}{burst_tag}_v6.json")
    if args.out_aggregate is None:
        args.out_aggregate = str(RESULTS / f"airtag_inject_{seed_tag}{burst_tag}_v6_aggregate.json")

    print("=" * 84)
    print("AIRTAG INJECTION evaluation (Direction 8) on v6 scenarios")
    print("=" * 84)
    print(f"bert_ckpt = {args.bert_ckpt}")
    print(f"ocsvm_dir = {ocsvm_dir}")

    # Load BERT once.
    model, tokenizer = load_bert(Path(args.bert_ckpt), device=args.device)
    print(f"model hidden={model.config.hidden_size}  device={args.device}")

    # Optional sanity summary for per-NHI context.
    summary_p = ocsvm_dir / "ocsvm_summary.json"
    sanity = {}
    if summary_p.exists():
        sblob = json.loads(summary_p.read_text())
        for short, row in sblob.get("per_nhi", {}).items():
            sanity[short] = row.get("train_inlier_frac", float("nan"))

    scen_blob = json.loads(Path(args.scenarios).read_text())
    scenarios = scen_blob["scenarios"]
    print(f"scenarios source : {args.scenarios}  ({len(scenarios)} scenarios)")
    print(f"N_NORMAL         : {N_NORMAL}")
    print(f"MAX_TEST         : {MAX_TEST}")
    print()

    bundle_cache: dict[str, dict] = {}
    all_results = []
    aggregate: dict[str, dict] = {}

    for scen in scenarios:
        scen_id = scen["scenario_id"]
        pk = scen["target_nhi"]
        target_name = scen.get("target_nhi_name", pk)
        atk_raw = [e for e in scen["events"]
                   if (e.get("phase", "attack") or "attack").startswith("attack")]
        if not atk_raw:
            print(f"  {scen_id:<18s}  SKIP (no attack events)")
            continue
        short = safe_short(pk)

        joblib_path = ocsvm_dir / f"ocsvm_{short}.joblib"
        if not joblib_path.exists():
            print(f"  {scen_id:<18s}  SKIP (no OC-SVM bundle for {short})")
            continue
        if short not in bundle_cache:
            bundle_cache[short] = joblib.load(joblib_path)
        bundle = bundle_cache[short]

        # ── FAIR-INJECTION mode: per-trial mid-stream jittered streams ──
        if args.fairstreams:
            fpath = Path(args.fairstreams) / f"{scen_id}.json"
            if not fpath.exists():
                print(f"  {scen_id:<18s}  SKIP (no fair stream)")
                continue
            fblob = json.loads(fpath.read_text())
            ms = []
            for ti, trial in enumerate(fblob["trials"]):
                evs = [normalise(e) for e in trial["events"]]
                is_a = np.array(trial["is_attack"], dtype=bool)
                sc = score_events_airtag(
                    evs, bundle, model, tokenizer,
                    max_seq_length=args.max_seq_length,
                    batch_size=args.batch_size, device=args.device)
                if burst_W:
                    cs = np.cumsum(sc); o = cs.copy()
                    if len(sc) > burst_W: o[burst_W:] = cs[burst_W:] - cs[:-burst_W]
                    sc = o
                ni = np.where(~is_a)[0]; half = len(ni) // 2; en = ni[half:]
                m = auc_pair(sc[is_a].tolist(), sc[en].tolist())
                ms.append(m)
                row = {
                    "scenario_id": scen_id, "seed": ti, "target_nhi": target_name,
                    "scenario_class": scen.get("scenario_class", "?"),
                    "n_attack": int(is_a.sum()), "metrics": m}
                if args.dump_raw:
                    row["raw_attack"] = sc[is_a].tolist()
                    row["raw_neg"] = sc[en].tolist()
                all_results.append(row)
            aggregate[scen_id] = {
                "target": short, "scenario_class": scen.get("scenario_class", "?"),
                "auroc_mean": float(np.mean([x["auroc"] for x in ms])),
                "auprc_mean": float(np.mean([x["auprc"] for x in ms])),
                "tpr_at_01": float(np.mean([x["tpr_at_01"] for x in ms])),
                "tpr_at_001": float(np.mean([x["tpr_at_001"] for x in ms]))}
            print(f"  {scen_id:<18s}  fair {len(ms)} trials  "
                  f"AUPRC={aggregate[scen_id]['auprc_mean']:.3f}")
            continue

        test_raw = load_test_events(short)
        if len(test_raw) < 100:
            print(f"  {scen_id:<18s}  SKIP (only {len(test_raw)} test events)")
            continue
        if len(test_raw) > MAX_TEST:
            test_raw = test_raw[:MAX_TEST]

        test_norm = [normalise(e) for e in test_raw]
        atk_norm  = [normalise(e) for e in atk_raw]
        combined, is_attack = merge_test_and_attack(test_norm, atk_norm)
        n_attack = int(is_attack.sum())
        n_normal_combined = int((~is_attack).sum())

        # Single BERT forward + OC-SVM score over the combined stream.
        scores = score_events_airtag(
            combined, bundle, model, tokenizer,
            max_seq_length=args.max_seq_length,
            batch_size=args.batch_size,
            device=args.device,
        )
        if burst_W:
            cs = np.cumsum(scores); out = cs.copy()
            if len(scores) > burst_W: out[burst_W:] = cs[burst_W:] - cs[:-burst_W]
            scores = out
        atk_v   = scores[is_attack]
        normal_idx_all = np.where(~is_attack)[0]

        per_seed_metrics = []
        for seed in SEEDS:
            rng = random.Random(seed)
            idx_list = list(normal_idx_all)
            rng.shuffle(idx_list)
            # AIRTAG has no calibration step, so we just
            # sample N_NORMAL from the entire normal pool and compute AUROC.
            if len(idx_list) >= N_NORMAL:
                norm_pick = rng.sample(idx_list, N_NORMAL)
            else:
                norm_pick = [rng.choice(idx_list) for _ in range(N_NORMAL)]
            norm_v = scores[norm_pick]
            m = auc_pair(atk_v.tolist(), norm_v.tolist())
            per_seed_metrics.append((seed, m))

        def mean_key(key):
            vs = [pm[key] for _, pm in per_seed_metrics if key in pm]
            return float(np.mean(vs)) if vs else float("nan")
        agg_row = {
            "target":            short,
            "n_attack":          n_attack,
            "n_normal_combined": n_normal_combined,
            "auroc_mean":  mean_key("auroc"),
            "auprc_mean":  mean_key("auprc"),
            "tpr_at_001":  mean_key("tpr_at_001"),
            "tpr_at_01":   mean_key("tpr_at_01"),
            "train_inlier_frac": sanity.get(short, float("nan")),
        }
        aggregate[scen_id] = agg_row

        for seed, m in per_seed_metrics:
            all_results.append({
                "scenario_id":  scen_id, "seed": seed,
                "target_nhi":   target_name,
                "attack_class": scen.get("attack_class", ""),
                "n_attack":     n_attack,
                "n_normal":     N_NORMAL,
                "n_normal_combined": n_normal_combined,
                "metrics":      m,
                "train_inlier_frac": sanity.get(short, float("nan")),
            })

        gate = sanity.get(short, 0.0) >= 0.85
        print(f"  {scen_id:<18s}  target={short:<46s}  "
              f"n_atk={n_attack:>3d}  AUROC={agg_row['auroc_mean']:.3f}  "
              f"AUPRC={agg_row['auprc_mean']:.3f}  "
              f"sanity={'PASS' if gate else 'WARN'}({sanity.get(short, 0):.2f})")

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(all_results, indent=2))
    Path(args.out_aggregate).write_text(json.dumps(aggregate, indent=2))
    print()
    print(f"wrote {args.out}        ({len(all_results)} rows)")
    print(f"wrote {args.out_aggregate}  ({len(aggregate)} scenarios)")


if __name__ == "__main__":
    main()
