# Ambit: detecting misuse of non-human identities in AWS CloudTrail

Code and dataset of *Ambit: Behavioral Boundaries for Detecting Stolen Non-Human Identity Credentials in Cloud
Audit Logs* (Joonho Seo, Jae-seok Kim, Millati Pratiwi and Yoon-Ho Choi, Pusan National University; manuscript
under review). Ambit learns for each non-human identity how often each position of its API calls sees a new value,
alerts on the novelty that is rare for that identity, and derives every threshold from one operator input, the
alerts per identity-day.

Code is MIT, the dataset is CC BY 4.0.

## Ambit in three commands

```bash
pip install -r ambit/requirements.txt     # numpy, scipy, matplotlib; no GPU
tools/fetch_data.sh                       # needs the GitHub CLI (gh); dataset 2.1, checked against SHA256SUMS and MANIFEST
sh ambit/reproduce.sh                     # recomputes every result the released data allow; CPU only
```

`ambit/README.md` maps every table and figure of the paper to its script and result file, says which results are
recomputed and which are stored (the scores of the learned baselines, for example), and explains how the
de-identified data reproduce the numbers of the paper.

## Dataset

The dataset is distributed as release assets of this repository (gzip tarballs, about 2.8 GB
unpacked). Download and verify it with the GitHub CLI:

```bash
tools/fetch_data.sh            # latest release -> data/{events,attacks,metadata,streams,kinds,baseline_scores}, checks data/MANIFEST.json
```

Layout after unpacking (`data/MANIFEST.json` lists every file with its SHA-256, `data/README.md` describes the files):

| path | content |
|---|---|
| `data/events/events_train_<identity>.jsonl` | training months of each identity (chronologically earliest 80 % of active months) |
| `data/events/events_test_<identity>.jsonl` | held-out months |
| `data/events/events_all_<role>.jsonl` | all events of 7 roles without a training month |
| `data/attacks/synthesized_attacks_v5.json` | first generation of the scenario corpus (G1 of the paper) |
| `data/attacks/synthesized_attacks_v7.json` | second generation (G2): 21 scenarios with victim and injected events |
| `data/attacks/synthesized_attacks_pay_struct.json` | the later set that rewrites account and instance identifiers (PAYS) |
| `data/attacks/` (other files) | further scenario sets that the paper does not use (see `data/README.md`) |
| `data/streams/` | scored attack streams of the three corpus sets and the continuous test streams |
| `data/kinds/` | target kind of every event |
| `data/baseline_scores/` | per-event scores of TPP-3S, DeepCASE and AIRTAG, five seeds |
| `data/metadata/change_calls.json` | time and service of the 18,125 change calls of the account |
| `data/metadata/per_nhi_splits.json` | per-identity month split |
| `data/metadata/cohort_assignments.json` | precomputed cohort assignments of the 22 identities |
| `data/metadata/vocab.json` | action, service, error and parameter-key vocabularies |
| `data/metadata/assumerole_inventory.json` | AssumeRole delegation inventory of the account |

Each event is a compact record: `t` (ISO-8601 time, shifted by a whole number of weeks),
`a` (eventName), `s` (eventSource), `e` (errorCode), `r` (resource tokens), `rp`
(requestParameters with free string values replaced by opaque tokens). Identity and account
names are semantic pseudonyms. The raw trace and the de-identification scripts are not
released; `data/README.md` describes what the de-identification keeps.

## Baselines

`csgad_baseline/baselines/` holds the training and scoring code of the three learned baselines of the paper
(TPP-3S, DeepCASE, AIRTAG), and `csgad_baseline/eval_airtag_full_inject.py` is the evaluation driver of AIRTAG.
The baselines were trained on a GPU on the original trace, in the environment of `requirements.txt` at the root.
Their per-event scores are part of the dataset (`data/baseline_scores/`), and the Ambit scripts read those scores,
so no baseline has to be trained to reproduce the paper. The DeepCASE adapter expects the upstream DeepCASE
repository cloned at `csgad_baseline/baselines/deepcase_adapter/third_party/deepcase`, and the TPP-3S adapter the
upstream code under `csgad_baseline/baselines/tpp_3s/third_party` (neither is vendored here).

The baseline code expects the event and scenario files at the paths below (`ambit/prepare.py` creates the event
links as well, so skip the first two lines if it has been run). The evaluation drivers default to scenario files
of earlier corpus versions, which are not released, so pass `--scenarios data/synthesized_attacks_v7.json`.

```bash
mkdir -p output/sub_nhi_check/all_nhi_v2
ln -s "$PWD"/data/events/* output/sub_nhi_check/all_nhi_v2/
ln -s "$PWD"/data/attacks/synthesized_attacks_v7.json data/
```

## Layout

```
ambit/               the scripts behind the paper, stored results, figures (see ambit/README.md)
csgad_baseline/      the three learned baselines (baselines/) and the AIRTAG evaluation driver
src/attacks/         scenario generators
src/precheck/        identity selection from the raw trace (non-human filter, clustering)
scripts/             extraction of per-identity event files from the raw trace
data/                README, MANIFEST.json, dataset LICENSE; release assets unpack here
tools/               fetch_data.sh (download and verify), pack_release.sh and publish_release.sh (build and upload release assets)
requirements.txt     environment of the learned baselines
```

Scripts under `src/` and `scripts/` read the raw, non-public trace, and the scenario generators import the
generators of earlier corpus versions, which are not included. They document how the identities were selected and
how the scenarios were built, and are not runnable on the released data.

## Citation

See `CITATION.cff`.
