#!/usr/bin/env python3
"""Reduced helper module for the Ambit scripts in this folder.

In the working tree in which the experiments were run, the modules that this one replaces also carried a comparison
scorer, which is not part of this release. The Ambit scripts use four things from them: the
directory of the event files, the record normaliser, the loader of a test split, and the short name of an identity.
They are given here. The three functions are copied unchanged, apart from the directory, which is written
E.DATA_DIR here.

ladder.py, ladder_u.py and ladder_dump.py can also score an optional comparison column "P" with that scorer. They
do so only when results/frame/prof2/<identity>.pkl exists. Those files are not part of the release, so the column
is skipped, and no number of the paper depends on it.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


class E:
    """event files: directory, loader of a test split, record normaliser, short name of an identity"""
    DATA_DIR = ROOT / "output" / "sub_nhi_check" / "all_nhi_v2"

    @staticmethod
    def load_test_events(short):
        p = E.DATA_DIR / f"events_test_{short}.jsonl"
        if not p.exists():
            return []
        out = []
        with p.open() as f:
            for line in f:
                out.append(json.loads(line))
        out.sort(key=lambda x: x.get("t") or "")
        return out

    @staticmethod
    def normalise(e):
        return {
            "a":  e.get("a")  or e.get("action") or "",
            "r":  e.get("r")  or e.get("rinstance") or "",
            "e":  e.get("e")  or e.get("errorCode") or "",
            "s":  e.get("s")  or e.get("eventSource") or "",
            "t":  e.get("t")  or e.get("t_iso") or "",
            "rp": (e.get("rp") or e.get("requestParameters")
                   or e.get("payload") or {}),
        }

    @staticmethod
    def safe_short(pk):
        return pk.split("/")[-1].replace(":", "_").replace("@", "_")


class L:
    """paths, and placeholders for the comparison column"""
    DATA = ROOT / "output" / "sub_nhi_check" / "all_nhi_v2"
    COHORT_JS = HERE / "results" / "cohort_assignments.json"
    E = E

    class NHIStats:      # only needed to unpickle the optional comparison column, which is not released
        pass

    @staticmethod
    def combine(*a, **k):
        raise RuntimeError("the comparison column P needs a scorer that this release does not include")


class Frame:
    def __init__(self, *a, **k):
        raise RuntimeError("the comparison column P needs a scorer that this release does not include")
