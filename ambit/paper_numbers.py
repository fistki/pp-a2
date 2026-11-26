#!/usr/bin/env python3
"""The numbers stated in the paper, recomputed from the result files under results/.

usage: python3 paper_numbers.py        (after reproduce.sh, or on the files of expected/ copied to results/)

Each module below covers one part of the paper and returns rows (where, what, paper, recomputed, ok). "paper" is the
value as printed in the manuscript. A row that is not ok means the recomputed value does not round to the printed one.
Numbers that no released file can give are listed at the end with the reason.

Most rows are computed from results that reproduce.sh recomputes on the released data. Rows on Finding 1 (permissions),
Finding 3 and RQ6 (flaws.cloud), the corpus checks of RQ1 (parameters flattened, values ignored, events the policy
allows) and on who issues change calls are computed from the stored results under stored/ (see README.md)."""
import importlib
import sys

MODULES = ["numbers_study", "numbers_rq1", "numbers_online", "numbers_modules"]


def main():
    rows = []
    unavailable = []
    for name in MODULES:
        m = importlib.import_module(name)
        rows += m.rows()
        unavailable += list(getattr(m, "UNAVAILABLE", []))
    tab = [("where", "what", "paper", "recomputed", "")] + [(w, x, p, r, "ok" if o else "DIFFERS") for w, x, p, r, o in rows]
    wid = [max(len(t[i]) for t in tab) for i in range(5)]
    for t in tab:
        print("  ".join(c.ljust(wid[i]) for i, c in enumerate(t)).rstrip())
    bad = [r for r in rows if not r[4]]
    print("\n{} numbers, {} agree with the paper, {} differ".format(len(rows), len(rows) - len(bad), len(bad)))
    print("Rows on Finding 1, on the flaws.cloud trace (Finding 3, RQ6), on the corpus checks of RQ1 (parameters flattened, values\n"
          "ignored, events the policy allows) and on who issues change calls are computed from the stored results under stored/.")
    if unavailable:
        print("\nNot recomputable from the released files:")
        for u in unavailable:
            print("  {}: {} (paper: {}). {}".format(u[0], u[1], u[2] if len(u) > 3 else "", u[-1]))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
