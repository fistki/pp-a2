# Recomputed against original results

Every result file below was computed twice: once on the original trace, which gave the numbers of the paper, and once
by the scripts of this folder on the released, de-identified data. `compare_all.py` (not part of the release, since
it needs the original names) maps the names in the original file to the public ones and then compares every
number. A time that differs by exactly the shift of the release counts as equal. `<id>` stands for an identity.

The recomputed files are the ones in this folder. They come from one run of `reproduce.sh` on 2026-11-26 in a fresh
copy of the repository, with the data unpacked from the release assets by `tools/fetch_data.sh`, on a 16-core Intel Xeon E5-2630 v3 with
Ubuntu 22.04, Python 3.10.12, numpy 1.26.4, scipy 1.15.3 and matplotlib 3.10.8. The run took 2 hours 41 minutes,
2 hours 3 minutes of it in `ladder_ablate.py`. An earlier run of the same scripts on the same machine gave the same
files apart from running times.

| result file | files | numbers equal | times equal after the shift | differences | what differs |
|---|---|---|---|---|---|
| `results/ladder/dump_<id>.pkl` | 10 | 1,593,375 | 520,181 | 0 |  |
| `results/ladder/dump_run.json` | 1 | 1,245 | 0 | 116 | the original also holds an optional comparison column P (see `ambit/README.md`) |
| `results/ladder/online4.json` | 1 | 3,282 | 0 | 0 |  |
| `results/ladder/online5_raw.json` | 1 | 22,445 | 24,838 | 1 | running time of the run |
| `results/ladder/ablate.json` | 1 | 1,155 | 0 | 0 |  |
| `results/ladder/online6_raw.json` | 1 | 2,573 | 0 | 1 | running time of the run |
| `results/ladder/online6_overlap_raw.json` | 1 | 80 | 0 | 0 |  |
| `results/ladder/online2.json` | 1 | 1,166 | 0 | 0 |  |
| `results/ladder/online3.json` | 1 | 648 | 0 | 0 |  |
| `results/ladder/ladder.json` | 1 | 1,929 | 0 | 116 | the original also holds an optional comparison column P (see `ambit/README.md`) |
| `results/ladder/ladder_u.json` | 1 | 1,929 | 0 | 116 | the original also holds an optional comparison column P (see `ambit/README.md`) |
| `results/ladder/cost.json` | 1 | 24 | 0 | 12 | time per event, which depends on the machine and its load |
| `results/novel/novel_rate.json` | 1 | 154 | 0 | 0 |  |
| `results/figdata/growth_<id>.json` | 22 | 8,878 | 0 | 0 |  |
| `results/figdata/slots_<id>.json` | 22 | 6,849 | 0 | 0 |  |
| `results/figdata/online_<id>.json` | 3 | 34,596 | 8,781 | 0 |  |
| `results/figdata/incidents.json` | 1 | 1,157 | 943 | 0 |  |
| `results/change/exposure_exact.json` | 1 | 69 | 0 | 0 |  |
| `results/change/exposure_sweep.json` | 1 | 13 | 0 | 0 |  |
| `results/change/incidents_raw_exact.json` | 1 | 69 | 0 | 0 |  |
| `results/floor/floor.json` | 1 | 604 | 0 | 0 |  |
| `results/cohort_explore/report.json` | 1 | 2,375 | 0 | 8 | 7 rank correlations differ in the last bit (1.11022e-16); the original also holds an optional block on the alerts of the scorer of column P |
| all | 75 | 1,684,615 | 554,743 | 370 | |

## Tables built from these files

The scripts that build the tables were run on the recomputed files, and their outputs were compared with the outputs
stored from the original run.

| table file | numbers compared | differ | what differs |
|---|---|---|---|
| `results/ladder/budget_summary.json` | 36 | 7 | last bit only, at most 1.1e-16 |
| `results/ladder/first_event.json` | 24 | 0 |  |
| `results/ladder/firstseen_rules.json` | 393 | 0 |  |
| `results/ladder/ablate_common.json` | 391 | 6 | last bit only, at most 2.2e-16 |
| `results/ladder/online5.json` | 48,720 | 36 | the running time, and 35 sums of days and shares of them in the last bit (relative difference below 1e-15) |
| `results/ladder/online6.json` | 1,320 | 1 | the running time, and the build date |

The last-bit differences come from the order of a floating-point sum, which depends on the machine and the version
of the numerical library. No printed digit of a table changes. `check_expected.py` therefore compares numbers with a
relative tolerance of 1e-9.

Of the tables in Markdown, `ladder/online5_windows.md` is byte-identical to the stored file, and `ablate.md` and
`ablate_common.md` are identical once the names are mapped. `budget_summary.md`, `online4.md`, `online2.md` and
`online3.md` hold the same rows as the stored files, and the rows that a script sorts by identity name come in the
order of the public names. `online6.md` differs only in the line that states the build date. `ladder.md`,
`ladder_u.md` and `dump_run.md` are printed from the JSON files of the first table and were not compared separately.

## Second environment

`parse_env.py`, `flaws_real.py` and `flaws_ladder.py`, run on our copy of the public flaws.cloud trace, write files
identical to `stored/flaws_real/flaws_real.json` and `flaws_ladder.json`.

## Figures

The nine figure scripts, run on the recomputed files on the machine that drew the figures of the paper, give figures
that are pixel-identical to those of the paper when both are rendered at 100 dpi (Figures 2, 3, 6, 7, 8, S1, S2, S5
and S6). The scripts ask for Times New Roman and fall back to the STIX fonts that come with matplotlib. The server of
the run above has no Times New Roman, so its figures set the text in STIX: labels and the spacing around them differ
from the printed figures, and the plotted data are the same files.

## Numbers stated in the text

`paper_numbers.log` is the output of `paper_numbers.py` on these files: each number of the paper that the result
files determine, next to the recomputed value.
