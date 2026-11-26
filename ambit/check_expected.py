#!/usr/bin/env python3
"""Compare the result files of your run (results/) with those of our run on the released data (expected/).

usage: python3 ambit/check_expected.py [results dir] [expected dir] [--tol 1e-9]

Every .json file under expected/ is compared, number by number and string by string, with the file of the same
path under results/. Every .md file is compared line by line.

Not compared, because they depend on the machine or the day of the run:
  the keys wall_s, us_per_event_median and us_per_event_p99 (running time, time per event) and the key built,
  and the line of a .md file that starts with "Built".

Two numbers count as equal when they differ by at most tol relative to the larger one (default 1e-9). A sum over
identities can differ in the last bit between machines, since the order of a floating-point sum depends on the
numerical library.

Prints one line per file that differs and a summary line, and exits with status 1 if a file differs or is missing."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKIP_KEYS = {"wall_s", "us_per_event_median", "us_per_event_p99", "built"}


def differences(a, b, tol, path, out):
    """Append to out the paths at which the two loaded JSON values differ."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k in SKIP_KEYS:
                continue
            if k not in a or k not in b:
                out.append(path + "/" + str(k) + (" (only in results)" if k in a else " (only in expected)"))
            else:
                differences(a[k], b[k], tol, path + "/" + str(k), out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append(path + " (lengths {} and {})".format(len(a), len(b)))
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                differences(x, y, tol, path + "/" + str(i), out)
    elif isinstance(a, bool) or isinstance(b, bool) or not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
        if a != b:
            out.append(path)
    elif a != b and not (a != a and b != b):                    # NaN equals NaN here
        if abs(a - b) > tol * max(abs(a), abs(b)):
            out.append(path)


def md_lines(p):
    return [l.rstrip() for l in p.read_text().splitlines() if not l.startswith("Built")]


def main():
    args = sys.argv[1:]
    tol = 1e-9
    if "--tol" in args:
        i = args.index("--tol")
        tol = float(args[i + 1])
        del args[i:i + 2]
    res = Path(args[0]) if len(args) > 0 else HERE / "results"
    exp = Path(args[1]) if len(args) > 1 else HERE / "expected"
    files = sorted(p for p in exp.rglob("*") if p.is_file() and p.suffix in (".json", ".md") and p.name != "COMPARISON.md")
    if not files:
        sys.exit("no result files under {}".format(exp))
    same = missing = differing = 0
    for e in files:
        rel = e.relative_to(exp)
        r = res / rel
        if not r.exists():
            print("{:<44} missing in {}".format(str(rel), res))
            missing += 1
            continue
        if e.suffix == ".json":
            out = []
            differences(json.loads(r.read_text()), json.loads(e.read_text()), tol, "", out)
            if out:
                print("{:<44} {} values differ, first at {}".format(str(rel), len(out), out[0][:80]))
        else:
            a, b = md_lines(r), md_lines(e)
            out = [i for i, (x, y) in enumerate(zip(a, b)) if x != y] + list(range(min(len(a), len(b)), max(len(a), len(b))))
            if out:
                print("{:<44} {} lines differ, first at line {}".format(str(rel), len(out), out[0] + 1))
        if out:
            differing += 1
        else:
            same += 1
    print("{} files compared with expected/: {} equal, {} differ, {} missing".format(len(files), same, differing, missing))
    sys.exit(1 if differing or missing else 0)


if __name__ == "__main__":
    main()
