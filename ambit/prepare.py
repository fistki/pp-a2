#!/usr/bin/env python3
"""Lay the downloaded dataset out where the scripts of this folder expect it.

usage: python3 ambit/prepare.py            (run once, after tools/fetch_data.sh)

The scripts were written for the working tree of the experiments and keep its paths. This script creates those
paths as links into data/, so the scripts run unchanged:

  output/sub_nhi_check/all_nhi_v2/events_{train,test}_<identity>.jsonl   <- data/events/
  ambit/results/fair_streams_v5, fair_streams, fair_streams_pay_struct, cont_streams   <- data/streams/
  ambit/results/cont, ambit/results/wr_table                             <- data/baseline_scores/
  ambit/results/change/calls.pkl                                         <- data/metadata/change_calls.json
  ambit/results/cohort_assignments.json                                       <- data/metadata/cohort_assignments.json
  ambit/results/{change,floor,iam_gap,policy,negative_control,flaws_real}/...   <- ambit/stored/ (copied when absent)

Nothing in data/ is changed. Running it again is harmless: a stored result is copied only where no file is there yet,
so results you computed yourself (for example the flaws.cloud ones) are kept."""
import json, pickle, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data"
RES = HERE / "results"


def link(dst, src):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.is_symlink() or dst.exists():
        if dst.is_symlink():
            dst.unlink()
        else:
            return
    dst.symlink_to(src.resolve(), target_is_directory=src.is_dir())


def main():
    ev = sorted(DATA.glob("events/events_train_*.jsonl")) + sorted(DATA.glob("events/events_test_*.jsonl"))
    if len(ev) != 44:
        sys.exit(f"expected 44 event files under {DATA / 'events'}, found {len(ev)}. Run tools/fetch_data.sh first.")
    for f in ev:
        link(ROOT / "output" / "sub_nhi_check" / "all_nhi_v2" / f.name, f)
    need = [DATA / "streams" / d for d in ("fair_streams_v5", "fair_streams", "fair_streams_pay_struct", "cont_streams")]
    need += [DATA / "baseline_scores" / d for d in ("cont", "wr_table")]
    need += [DATA / "kinds", DATA / "metadata" / "change_calls.json", DATA / "metadata" / "cohort_assignments.json"]
    missing = [str(p.relative_to(ROOT)) for p in need if not p.exists()]
    if missing:
        sys.exit("missing in the dataset: " + ", ".join(missing) + ". Run tools/fetch_data.sh (dataset 2.1 or later).")
    if len(list((DATA / "kinds").glob("kinds_*.txt"))) != 44:
        sys.exit(f"expected 44 files under {DATA / 'kinds'}")
    for d in ("fair_streams_v5", "fair_streams", "fair_streams_pay_struct", "cont_streams"):
        link(RES / d, DATA / "streams" / d)
    for d in ("cont", "wr_table"):
        link(RES / d, DATA / "baseline_scores" / d)
    calls = json.loads((DATA / "metadata" / "change_calls.json").read_text())
    (RES / "change").mkdir(parents=True, exist_ok=True)
    (RES / "change" / "calls.pkl").write_bytes(pickle.dumps([(int(t), s) for t, s in calls]))
    shutil.copy(DATA / "metadata" / "cohort_assignments.json", RES / "cohort_assignments.json")
    for src in sorted((HERE / "stored").rglob("*")):
        if src.is_file():
            dst = RES / src.relative_to(HERE / "stored")
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists():
                shutil.copy(src, dst)
    for d in ("ladder", "figdata", "novel", "floor", "cohort_explore", "flaws_real"):
        (RES / d).mkdir(parents=True, exist_ok=True)
    print(f"linked {len(ev)} event files, 4 stream sets, the baseline scores and {len(calls)} change calls")


if __name__ == "__main__":
    main()
