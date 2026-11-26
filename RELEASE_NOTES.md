# Ambit code and dataset 2.1

Code (MIT) and dataset (CC BY 4.0) behind *Ambit: Behavioral Boundaries for Detecting Stolen Non-Human Identity
Credentials in Cloud Audit Logs* (Seo, Kim, Pratiwi and Choi, under review).

**Code**

* `ambit/`: the scripts that produced the numbers of the paper, `reproduce.sh`, stored results, figure scripts, and
  `expected/` with the result files of our run on the released data.
* `csgad_baseline/`: training and scoring code of the three learned baselines (TPP-3S, DeepCASE, AIRTAG).
* `src/`, `scripts/`: scenario generators and the scripts that selected the identities and extracted their events.

**Dataset 2.1** (assets of this release, about 2.8 GB unpacked; `SHA256SUMS` covers the assets, `data/MANIFEST.json`
every unpacked file)

* `nhi-dataset-meta.tar.gz`: scenario files, metadata, `README.md`, `LICENSE`, `MANIFEST.json`.
* `nhi-events-*.tar.gz`: the event files of the 22 identities and of 7 roles without a training month.
* `ambit-streams.tar.gz`: the scored attack streams and the continuous test streams.
* `ambit-kinds.tar.gz`: the target kind of every event.
* `ambit-baseline-scores.tar.gz`: per-event scores of TPP-3S, DeepCASE and AIRTAG, five seeds.

Download and verify with `tools/fetch_data.sh`, then run `sh ambit/reproduce.sh`.
