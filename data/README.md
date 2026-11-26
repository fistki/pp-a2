# NHI CloudTrail Anomaly-Detection Dataset (de-identified)

A de-identified dataset of AWS CloudTrail activity for **22 Non-Human Identities
(NHIs)** — automated IAM roles — collected from a single organization over a
14-month period, together with synthetic attack scenarios for evaluating
anomaly-detection methods, and the derived files that the Ambit paper uses (see "Derived files and notes" below). This is version 2.1 (see "Versions").

Authors: Joonho Seo, Jae-seok Kim, Millati Pratiwi and Yoon-Ho Choi, Pusan National University. Code: https://github.com/fistki/pp-a2

**Scale.** The source CloudTrail corpus contains **12,186,730 events across 725
principals** over 14 months. This dataset is the **22-NHI subset that the study
targets: 9,679,975 events** (train 7,961,191 / test 1,718,784), about 79% of all
activity. Two high-volume roles (`app-platform-role`, `service-role-ecs`) account
for most events. The full 725-principal firehose is not released.

> **De-identification.** All organization-identifying information has been
> removed or replaced: AWS account IDs, ARNs, IP addresses, regions, resource
> names, IAM user names and emails, and principal IDs. The 22 roles carry stable
> semantic pseudonyms (below). Free-form request-parameter string values are
> replaced with deterministic opaque tokens (`tok_…`); numeric magnitudes and
> public AWS API/service/error names are retained. Timestamps are shifted by a
> fixed whole-week offset that preserves inter-event timing, weekday, and
> time-of-day. The re-identification map is **not** part of this release.

## Files

| Path | Description |
|---|---|
| `events/events_{train,test}_<nhi>.jsonl` | Per-NHI event streams (22 NHIs × train/test), chronological 80/20 split by month |
| `attacks/synthesized_attacks_v7.json` | 21 synthetic attack scenarios (ground-truth `phase` labels): COH 4, SC 7, FL 5, PAY 2, RATE 3 |
| `metadata/assumerole_inventory.json` | AssumeRole delegation (trust) topology of the account |
| `metadata/per_nhi_splits.json` | Per-NHI train/test month split |
| `metadata/vocab.json` | Action / service / error / payload-key / NHI vocabularies |
| `metadata/cohort_assignments.json` | Precomputed cohort assignments |
| `events/events_all_<role>.jsonl` | all events of the 7 zero-history roles (no training month) |
| `attacks/synthesized_attacks_sparse.json` | 40 sparse / zero-history chains (IAM reconnaissance, S3 discovery; familiar identifiers) |
| `attacks/synthesized_attacks_v7_familiar.json` | familiar-identifier variant of the 21 main scenarios |
| `attacks/synthesized_attacks_v7_familiar.report.json` | per-scenario notes of the script that built that variant |
| `attacks/synthesized_attacks_brate_proto.json` | RATE gradient (focused timing study) |
| `attacks/synthesized_attacks_pay_struct.json` | PAY structural variants |
| `attacks/synthesized_cohort_sweep.json` | cohort-sparsity sweep |
| `attacks/synthesized_attacks_v5.json` | the 20 scenarios of the first corpus generation (G1 in the Ambit paper) |
| `streams/fair_streams_v5/`, `streams/fair_streams/`, `streams/fair_streams_pay_struct/` | the scored attack streams: every scenario injected into a window of its victim's test events, 8 trials each (G1, G2 and PAYS) |
| `streams/cont_streams/` | the continuous test streams of the ten identities with at least 2,000 test events (first 150,000 events) |
| `metadata/change_calls.json` | time and service of the 18,125 state-changing calls by users and deployment services of the account |
| `kinds/kinds_{train,test}_<nhi>.txt` | one line per event: index of the event's target kind (see below) |
| `baseline_scores/` | per-event scores of TPP-3S, DeepCASE and AIRTAG on the streams above, five seeds each |
| `MANIFEST.json` | Per-file SHA-256, size, record count, released/excluded rationale, changelog |

## Event schema (`events_*.jsonl`, one JSON object per line)

| field | meaning |
|---|---|
| `t` | event time, ISO-8601 UTC (shifted; relative timing preserved) |
| `a` | CloudTrail action / API name (public AWS vocabulary, verbatim) |
| `s` | event source, e.g. `iam.amazonaws.com` (verbatim) |
| `r` | `service:resource` — service kept; resource identifier tokenized |
| `e` | error code (`""` = success; public AWS vocabulary) |
| `rp` | request parameters: keys are public AWS parameter names; string values are opaque tokens; numbers/booleans retained; nested structure preserved |

Attack-scenario events use the longer field names `action / eventSource /
rinstance / t_iso / errorCode / payload` plus a `phase` label
(`cover` vs `attack*`); positive (attack) events are those whose `phase`
starts with `attack`.

## The 22 NHI pseudonyms

`app-platform-role`, `secaudit-role`, `secaudit-admin`, `secaudit-role-b`,
`marketplace-lambda-role`, `marketplace-resolve-role-1`,
`marketplace-resolve-role-test`, `backend-codedeploy-role`, `logproc-lambda-role`,
`analytics-lambda-role`, `ec2-instance-role`, `apigw-logs-role`,
`monitoring-role-rds`, `ecs-task-exec-role`, `admin-sso-role`, `service-role-ecs`,
`service-role-autoscaling`, `service-role-devopsguru`, `service-role-eks`,
`service-role-elb`, `service-role-rds`, `service-role-sso`.

**Zero-history roles (`events_all_*`):** `coldstart-lambda-role`, `eks-auto-cluster-role`,
`eks-auto-node-role`, `eks-cluster-role-dev`, `eks-node-role-dev`, `marketplace-ami-role`,
`service-role-eksNodegroup`. The same pseudonyms appear in `metadata/per_nhi_splits.json`
(status `cold_start`) and as victims in `attacks/synthesized_attacks_sparse.json`.

## Derived files and notes

- **Long numbers.** The de-identification writes every integer of ten or more digits that is not an account number as 0. Four
  `DescribeSpotPriceHistory` events of `events/events_test_service-role-eks.jsonl` carry two different 13-digit
  `startTime` values. They are written as 0 and 1, so that different values stay different. No other value of the
  dataset is merged in this way: over all event and stream files, the original and the released identifiers of every position
  of a call correspond one to one.
- **Streams.** `streams/<set>/<scenario id>.json` and `streams/cont_streams/CONT-<nhi>.json` each hold one stream
  file, and `manifest.json` in a folder lists its files. A stream file holds `target_nhi`, `short` (the victim),
  and `trials`, each with `events` (the fields of the event schema, without `s` in the attack streams) and `is_attack` (one flag per event). They were de-identified with the same
  functions, the same salt and the same time shift as the event files, so a token in a stream equals the token of
  the same string in an event file.
- **Target kinds.** The Ambit paper reduces a target to its kind by dropping runs of at least eight hexadecimal
  characters or six digits (a task or instance number, for example). A token does not show which part of a name
  was such a run, so the reduction cannot be recomputed from the released events. `kinds/` gives the result: line
  *i* of `kinds_<split>_<nhi>.txt` is the index of the target kind of event *i* of `events_<split>_<nhi>.jsonl`,
  with indices counted per identity in order of first appearance and 0 for an event without a target.
- **Change calls.** `metadata/change_calls.json` is a list of `[time, service]` pairs, time in seconds on the
  shifted timeline. It holds no caller and no resource.
- **Baseline scores.** `baseline_scores/cont/<method>_seed<n>_cont.json` holds the scores on the continuous
  streams (they give each method's threshold) and `baseline_scores/cont/manifest.json` the length of each stream.
  `baseline_scores/wr_table/base/<method>_seed<n>_<set>.json` holds the scores of the attack events of every
  trial, with `<set>` one of `v5`, `v7`, `pay_struct`. For TPP-3S on `v5` the file read by the scripts is
  `tpp3s_seed<n>_v5_with_raw.json`. `baseline_scores/wr_table/ours_lite.json` gives, per scenario, the share of
  its attack events whose action the victim has used.

## Intended use & limitations

- **Use:** research on behavioral anomaly detection for automated cloud
  identities (per-identity rhythm/intensity, cross-identity cohort signals,
  payload/sequence modeling). Defensive research only.
- **Synthetic attacks:** all attack events are synthetic (modeling published
  TTPs); no real intrusion is contained.
- **Reproducibility:** opaque tokens hash differently from the originals, so
  any pretrained checkpoints must be **retrained on this released data**; the
  dataset's statistical structure (cardinality, co-occurrence, timing) is
  preserved, yielding equivalent results.
- **De-identification residual risk:** low; behavioral patterns remain but all
  direct/indirect identifiers are removed and verified absent.

## Versions

This is version 2.1. Versions 1.0, 1.1 and 2.0 are withdrawn. Version 2.1 holds the files of 2.0, with two metadata
files renamed (`metadata/vocab.json`, `metadata/cohort_assignments.json`) and descriptive strings edited in the
scenario files (`source`, `class_meta`, `technique`, `design_note`). No event, stream, target kind or score changed.

## License

Dataset: **CC BY 4.0** (see `LICENSE`). Accompanying code: **MIT**.
