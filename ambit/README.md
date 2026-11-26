# Ambit

Code for the paper *Ambit: Behavioral Boundaries for Detecting Stolen Non-Human Identity Credentials in
Cloud Audit Logs* (Joonho Seo, Jae-seok Kim, Millati Pratiwi and Yoon-Ho Choi, Pusan National University;
manuscript under review).

Ambit learns, for each non-human identity (NHI), how often each position of its API calls sees a value it has
not seen before, alerts on the novelty that is rare for that identity, and derives every threshold from one
operator input, the alerts per identity-day. It keeps counts per position and trains no model, so it needs no GPU.

This folder holds the scripts that produced the numbers of the paper, as they were run, and what is needed to run
them again on the released, de-identified data. The rest of the repository holds the three learned baselines, the
scenario generators and the scripts that prepared the data.

## Quick start

```bash
python3 -m venv venv && . venv/bin/activate
pip install -r ambit/requirements.txt       # numpy, scipy, matplotlib
tools/fetch_data.sh                         # needs the GitHub CLI (gh); dataset 2.1 into data/, about 2.8 GB unpacked,
                                            # checked against SHA256SUMS and data/MANIFEST.json
sh ambit/reproduce.sh                       # every step of the table below that can run on the released data, CPU only
cat ambit/logs/paper_numbers.log            # the numbers of the paper next to the recomputed ones
cat ambit/logs/check_expected.log           # your result files against those of our run
```

`reproduce.sh` took 2 hours 41 minutes on a 16-core server (Intel Xeon E5-2630 v3) with Python 3.10. One step,
`ladder_ablate.py`, took 2 hours 3 minutes of that, and its largest process used about 7 GB of memory.
`ambit/expected/` holds the result files of that run, so the outputs can be read without running anything, and
`check_expected.py`, the last step of `reproduce.sh`, compares your result files with them. It leaves out running
times and allows for a difference in the last bit of a sum.

## Where each result comes from

Paths are relative to `ambit/`. "Stored" marks a result that cannot be recomputed from public data (see below).

| Paper | Script | Result file |
|---|---|---|
| Finding 1, Fig. S1 (granted and used actions) | stored table, `figures/fig_perm_gap.py` | `stored/iam_gap/act_gap_paged.txt` |
| Finding 2 (new actions), Table S1 | `novel_rate.py` | `results/novel/novel_rate.json` |
| Finding 2 (targets), peer identities in Section VII | `cohort_explore.py` | `results/cohort_explore/report.json` |
| Fig. 2, Fig. 3, Fig. S5 data, first-time incidents | `fig_data.py` | `results/figdata/` |
| Finding 3, Table S2 (flaws.cloud) | stored; `parse_env.py`, `flaws_real.py` recompute it from the public trace | `stored/flaws_real/flaws_real.json` |
| Finding 6, Table I (target kinds) | `fig_data.py` | `results/figdata/incidents.json` |
| Table I (raw identifiers, active hours) | `incidents_raw_exact.py`, `first_time_events.py`, `exposure_exact.py`, `exposure_sweep.py` | `results/change/` |
| Table I (who issues change calls) | stored | `stored/change/attr.json`, `attr2.json` |
| Table III, Fig. 6 (fixed boundary, equal budgets) | `ladder_dump.py`, then `aggregate_budget.py` | `results/ladder/budget_summary.md` |
| RQ1, first attack event | `first_event.py` | `results/ladder/first_event.json` |
| RQ1, first-seen rules | `firstseen_rules.py` | `results/ladder/firstseen_rules.json` |
| RQ1, validity of the corpus (flattened parameters, values ignored) | stored | `stored/negative_control/` |
| RQ1, events allowed by the victim's policy | stored | `stored/policy/` |
| Table IV, Fig. 7, RQ4, RQ5 (online) | `ladder_online4.py` | `results/ladder/online4.json`, `online4.md` |
| Table IV (every 30-day window), Table S5 | `ladder_online5.py`, `online5_windows.py` | `results/ladder/online5_windows.md` |
| Table V, Table S6, Fig. 8 (one module changed) | `ladder_ablate.py`, `ablate_table.py` | `results/ladder/ablate_common.md` |
| Appendix C, foreign-target set matched on service | `ladder_online6.py`, `online6_table.py` | `results/ladder/online6.md` |
| Appendix D, alert handling and earlier measurements | `ladder_online2.py`, `ladder_online3.py`, `ladder.py`, `ladder_u.py` | `results/ladder/` |
| RQ6, Table S8 (flaws.cloud) | stored; `flaws_ladder.py` recomputes it from the public trace | `stored/flaws_real/flaws_ladder.json` |
| Section V-B, numbers shown in Fig. 5 (slot counts and scores of the tag queries) | `slot_counts.py` | `results/ladder/slot_counts.json` |
| Section V-F, cost | `cost_probe.py` | `results/ladder/cost.json` |
| Section VII, Fig. S6 (volume floor) | `excess_floor.py` | `results/floor/floor.json` |
| Numbers stated in the text | `paper_numbers.py` | `logs/paper_numbers.log` |
| Result files against those of our run | `check_expected.py` | `logs/check_expected.log` |
| Fig. 2 | `figures/fig_growth_volume.py` | `figures/out/growth_volume.pdf` |
| Fig. 3 | `figures/fig_slot_openness.py` | `figures/out/slot_openness.pdf` |
| Fig. 6 | `figures/fig_scenario_heatmap.py` | `figures/out/scenario_heatmap_v3.pdf` |
| Fig. 7 | `figures/make_budget_curve.py` | `figures/out/budget_curve.pdf` |
| Fig. 8 | `figures/make_ablate.py` | `figures/out/ablate_uniform.pdf` |
| Fig. S1 | `figures/fig_perm_gap.py` | `figures/out/perm_gap.pdf` |
| Fig. S2 | `figures/fig_legit_crossings.py` | `figures/out/legit_crossings.pdf` |
| Fig. S5 | `figures/fig_online_trace.py` | `figures/out/online_trace.pdf` |
| Fig. S6 | `figures/fig_detection_floor.py` | `figures/out/detection_floor.pdf` |

**Where the detector is.** `ladder.py` holds it. `slots()` is M1. `Boundary` keeps the counts of M2, and its
`score()` returns two things per slot group: `p`, the estimate of Equation (2) for an unused identifier or an unused
slot and 1 for a used identifier, and `s`, a score that adds a term for how rarely a used identifier occurs. Ambit as
evaluated uses only `p` (the score is `-ln p`). The online scripts (`ladder_online4.py` and the others) take `p` and
add M3 to M5, and `ladder_dump.py`, which gives the fixed-boundary scores of Table III, is `ladder.py` with the term
for used identifiers removed. The term itself is the variant "M2, frequency term" of Table V.

**Labels and numbers inside the scripts.** A docstring may start with a label such as AP, AQ-2, AT-1 or X7. These
are the names of the experiments in our log and only tell the scripts apart. A few output files that are stored as
they were written (`stored/negative_control/`, `stored/policy/`) and the headings some scripts print use the table
numbers of an earlier draft: "Table VI" there is Table III of the paper.

## What is recomputed and what is stored

Everything `reproduce.sh` runs is recomputed from the released data, and that covers every number Ambit itself
produces on the production trace. Four things are released as stored results, because they need inputs that cannot
be public, and a fifth because its input is public but not ours to redistribute:

* **Scores of the three learned baselines** (`data/baseline_scores/`). TPP-3S, DeepCASE and AIRTAG were trained
  on a GPU on the original trace. Their training and scoring code is under `csgad_baseline/baselines/`. We
  release the score of every event they scored, five seeds each, so Table III and Fig. 6 are rebuilt from
  scores and not copied.
* **Permissions and their use** (`stored/iam_gap/`). The table comes from the provider's account API.
* **Policy check and corpus checks** (`stored/policy/`, `stored/negative_control/`). The first asks the
  provider's policy simulator, the second needs the original request parameters of other identities.
  `policy_check.py`, `policy_t1_server.py`, `negative_control_server.py` and `negative_control.py` are included
  to document the procedure.
* **Who issues change calls** (`stored/change/attr.json`, `attr2.json`, `stored/floor/cause.json`). These read the
  events of the account's users, which are not released. The times and services of the 18,125 change calls are
  released (`data/metadata/change_calls.json`), which is all that M4 uses. `change_calls.py`, `change_attr.py`,
  `change_attr2.py` and `excess_cause.py` document how they were extracted.
* **Results on the flaws.cloud trace** (`stored/flaws_real/`). The public trace is not redistributed here. The two
  stored files are what the three commands below write. To recompute them, download the trace from the address given
  in <https://summitroute.com/blog/2020/10/09/public_dataset_of_cloudtrail_logs_from_flaws_cloud/>, extract the
  archive, leave its 20 files compressed (`.json.gz`), and run, after `python3 ambit/prepare.py`,

```bash
python3 -I ambit/parse_env.py --env flaws --src <dir with the 20 .json.gz files> --out ambit/results/norm_flaws
python3 -I ambit/flaws_real.py <same dir> ambit/results/norm_flaws ambit/results/flaws_real/flaws_real.json
python3 -I ambit/flaws_ladder.py ambit/results/norm_flaws ambit/results/flaws_real/flaws_ladder.json
```

The attack streams of `data/streams/` were written on the original trace by `dump_fair_streams.py`, which injects every
scenario into a window of its victim's test events with `diag_reinject.py`. Run on the released events and scenario
files (`python3 ambit/dump_fair_streams.py --scenarios data/attacks/synthesized_attacks_v7.json --outdir <dir>`, after
`prepare.py`), it writes the same streams with two differences: the released streams give the times of attack events
in whole seconds, and in two G1 scenarios (SC-Pacu-Privesc, WR-SEQ-1) one service-linked role carries its AWS name in
the released stream and a pseudonym in the scenario file. `reproduce.sh` reads the released streams. The continuous
streams were written by `dump_cont_streams.py`, which needs a file that is not released.

`paper_numbers.py` reads the stored results through `results/`, where `prepare.py` copies them unless a file is
already there. Its log says which rows rest on stored results.

`parse_env.py` also carries the extractor that turned raw CloudTrail records into the six fields of the released
events (`t`, `a`, `s`, `r`, `e`, `rp`), copied from the extractor used on the production trace: how the principal of
a record is resolved, how the target `r` is built, and how request parameters are flattened into `rp`.

## The released data and the numbers of the paper

The paper's numbers were computed on the original trace. The released trace is de-identified: identity and
account names are pseudonyms, every other free string is an opaque token, and all times are shifted by one whole
number of weeks (see `data/README.md`). We checked that this changes nothing Ambit uses, and then ran every script that
`reproduce.sh` runs on the released data and compared each result file with the original one.

* **Tokens keep what Ambit reads.** Ambit only asks whether an identifier in a slot was used before. Over the 44
  event files and the 56 stream files (11.1 million events), the original and the released identifiers of every
  slot correspond one to one. One pair needed a correction: the de-identification writes long numbers as 0, and two
  different 13-digit numbers in four events of `service-role-eks` are written as 0 and 1 so that they stay distinct
  (see `data/README.md`).
* **Target kinds.** Findings 2 and 6 reduce a target to its kind by dropping runs of at least eight hexadecimal
  characters or six digits. A token does not show which part of a name was such a run. `data/kinds/` therefore
  gives, for every event, the index of its target kind, computed on the original names. `fig_data.py` and
  `change_attr2.py` read it.
* **Order of identities.** The foreign-target set is drawn with a seeded generator after sorting its bins by
  identity name, and the points in time at which detection is measured come from the same generator. Under the
  public names the bins would sort differently. `identity_order.json` lists the public names in the order of the
  original ones and `idorder.py` makes the sort follow it.

With these, the result files recomputed on the released data equal the original ones in every number, apart from
running times and from an optional comparison column, which is not computed here (see below).
`expected/COMPARISON.md` lists the files compared and what was found.

## Differences from the scripts as run

The scripts are the ones that were run, with these changes and no others.

* Original identity names, written into some scripts to select identities, are replaced by the public names.
* `lite_frame.py` and `diag_reinject.py` are short replacements of modules that also carried a comparison scorer,
  which is not released. The Ambit scripts imported those modules for the directory of the
  event files, a record normaliser and the injector, which the replacements provide with the functions copied
  unchanged. An optional comparison column of `ladder.py`, `ladder_u.py` and `ladder_dump.py`, scored with that
  scorer, and an optional block of `cohort_explore.py` on its alerts are skipped. No number of the paper uses them.
* One line, `keys = sorted(by)`, became `keys = sorted(by, key=idorder.key)` in nine scripts (order of identities),
  and four figure scripts order identities by the same list, so that ties and overlapping lines draw as in the paper.
* `cohort_explore.py` matches a name of the cohort file exactly before it tries a prefix, since one public name can
  be a prefix of another.
* `exposure_exact.py` got an `if __name__ == "__main__":` guard, so that it also runs where worker processes are
  started afresh (macOS, Python 3.14).
* Comments and docstrings lost internal notes and paths of our machines, and carry the table and
  figure numbers of the paper. These edits changed no statement: the syntax trees of the scripts are the same
  before and after.
* `fig_data.py` and `change_attr2.py` read the target kind from `data/kinds/` instead of computing it.
* Scripts that turned original names into public ones read `public_names.json`, where the two are the same.
* In `policy_check.py` the date of the policy snapshot is written as `trace-end`, the CLI profile comes from
  `AWS_PROFILE`, and a table that renamed scenario ids is gone, since the ids are already the public ones.
* `online5_windows.py` no longer treats a name that is its own public name as a leak.
* The figure scripts take results from `results/` and write to `figures/out/`. The scripts for the schematic
  figures (Figures 1, 4, 5, S3 and S4) are not included.

## Not released

The raw trail of the account (all principals), the map from original to public names, the policies of the roles,
and the pool of request parameters from which synthetic attack events took their values.
