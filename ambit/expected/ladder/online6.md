# Foreign-target set matched on (service, eventName): online detection (online6)

Built 2026-11-26 by online6_table.py from ladder_online6.py. T1 = original set (eventName only, ladder_online4.py lines 45-58); T1new = same rules with the action key (service, eventName), service = first label of eventSource, target rule on (service, eventName, target). Same 20 checkpoints and boundary states as online4. Cells: mean / min over checkpoints (checkpoints). Pooled: mean over identities judged at the budget that have events in the set; worst = mean of identity minima; lowest = smallest identity minimum.

## 1. Reproduction of online4

- online4.json det keys compared (scenario sets and T1, all budgets): 374; exact mismatches 0, missing 0. T1 keys among them: 107, mismatched or missing 0.
- ablate.json det_t1 (act_only and full at 1/7 and 1, means only): 88 values, mismatches 0, max |diff| 0.
- slots frozen during the replayed poisoning updates (would make the revert inexact): 0.

| budget | online4.md pooled T1 (n) | recomputed pooled T1 (n) |
|---|---|---|
| 1/30 | 0.616 (11) | 0.616 (11) |
| 1/7 | 0.824 (18) | 0.824 (18) |
| 1/3 | 0.864 (18) | 0.864 (18) |
| 1 | 0.916 (20) | 0.916 (20) |
| 3 | 0.935 (20) | 0.935 (20) |
| 10 | 0.947 (20) | 0.947 (20) |

## 2. Set sizes per identity

Totals: T1 3747 events, of which 405 with a service that differs from all the victim's calls of that name; T1new 3547 events (0 such). T1new events whose (eventName, target) the victim used (excluded by the old target rule): 0.
Identities with no T1new events: 1 (service-role-devopsguru); with no T1 events: 0 (none); not evaluated (fewer than 100 events): 2 (apigw-logs-role, ec2-instance-role).

Service mismatch: events whose (service, eventName) the victim never issues. Bins: (other identity, eventName) for T1, (other identity, service, eventName) for T1new; candidates: events in the bins before the draw (at most 200 per bin). Events in both sets: same event (other identity, line in its test file) drawn into both (ladder_online6_overlap.py). Where no event is mismatched the pools are the same, but the bins sort by (identity, service, name), so the shuffled order and the draw can differ.

| identity | events | T1 events | T1 service mismatch | T1 bins / candidates | T1new events | T1new bins / candidates | T1new (service, name) pairs / services | events in both sets | full judged at | act-only judged at |
|---|---|---|---|---|---|---|---|---|---|---|
| admin-sso-role | 668240 | 200 | 0 | 15 / 1515 | 200 | 15 / 1515 | 4 / 2 | 200 | 1/30, 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| analytics-lambda-role | 48766 | 200 | 0 | 12 / 1303 | 200 | 12 / 1303 | 2 / 2 | 163 | 1/30, 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| apigw-logs-role | 67 | -- | -- | -- | -- | -- | -- | -- | -- | -- |
| app-platform-role | 5600604 | 200 | 76 | 12 / 505 | 200 | 6 / 279 | 3 / 2 | 102 | 1/30, 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| backend-codedeploy-role | 1403 | 200 | 0 | 4 / 525 | 200 | 4 / 525 | 4 / 1 | 200 | 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| ec2-instance-role | 97 | -- | -- | -- | -- | -- | -- | -- | -- | -- |
| ecs-task-exec-role | 50389 | 200 | 0 | 12 / 1303 | 200 | 12 / 1303 | 3 / 2 | 84 | 1/30, 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| logproc-lambda-role | 3341 | 200 | 0 | 14 / 1315 | 200 | 14 / 1315 | 3 / 2 | 168 | 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| marketplace-lambda-role | 19980 | 200 | 0 | 18 / 1537 | 200 | 18 / 1537 | 3 / 2 | 145 | 1/30, 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| marketplace-resolve-role-1 | 195 | 200 | 0 | 12 / 1500 | 200 | 12 / 1500 | 2 / 2 | 166 | 1, 3, 10 | 1/7, 1 |
| marketplace-resolve-role-test | 124 | 200 | 0 | 12 / 1492 | 200 | 12 / 1492 | 2 / 2 | 166 | 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| monitoring-role-rds | 152 | 200 | 0 | 11 / 1093 | 200 | 11 / 1093 | 2 / 1 | 200 | 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| secaudit-admin | 5708 | 200 | 1 | 15 / 1472 | 200 | 14 / 1471 | 4 / 2 | 82 | 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| secaudit-role | 24091 | 200 | 0 | 2 / 400 | 200 | 2 / 400 | 2 / 1 | 200 | 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| secaudit-role-b | 187360 | 200 | 110 | 14 / 1222 | 200 | 8 / 415 | 8 / 5 | 51 | 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| service-role-autoscaling | 59597 | 200 | 0 | 7 / 528 | 200 | 7 / 528 | 7 / 3 | 200 | 1/30, 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| service-role-devopsguru | 18751 | 200 | 200 | 2 / 202 | 0 | 0 / 0 | 0 / 0 | 0 | 1/30, 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| service-role-ecs | 2983664 | 200 | 0 | 19 / 1037 | 200 | 19 / 1037 | 8 / 4 | 200 | 1/30, 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| service-role-eks | 6236 | 200 | 18 | 19 / 1383 | 200 | 17 / 1181 | 4 / 3 | 92 | 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| service-role-elb | 337 | 200 | 0 | 3 / 314 | 200 | 3 / 314 | 1 / 1 | 200 | 1/30, 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| service-role-rds | 105 | 29 | 0 | 2 / 29 | 29 | 2 / 29 | 1 / 1 | 29 | 1/30, 1/7, 1/3, 1, 3, 10 | 1/7, 1 |
| service-role-sso | 768 | 118 | 0 | 4 / 118 | 118 | 4 / 118 | 2 / 1 | 118 | 1/30, 1/7, 1/3, 1, 3, 10 | 1/7, 1 |

## 3. Pooled detection, full Ambit

judged = identities judged at the budget by the end of the stream; n = those with events in the set and at least one checkpoint after the judging start.

| budget | judged | T1: n, mean, worst, lowest | T1new: n, mean, worst, lowest | T1 on the T1new identities: n, mean, worst, lowest |
|---|---|---|---|---|
| 1/30 | 11 | 11, 0.616, 0.611, 0.000 | 10, 0.547, 0.535, 0.000 | 10, 0.577, 0.572, 0.000 |
| 1/7 | 19 | 18, 0.824, 0.804, 0.000 | 17, 0.811, 0.791, 0.000 | 17, 0.814, 0.792, 0.000 |
| 1/3 | 19 | 18, 0.864, 0.852, 0.000 | 17, 0.851, 0.843, 0.000 | 17, 0.856, 0.844, 0.000 |
| 1 | 20 | 20, 0.916, 0.874, 0.000 | 19, 0.906, 0.867, 0.000 | 19, 0.912, 0.868, 0.000 |
| 3 | 20 | 20, 0.935, 0.885, 0.000 | 19, 0.924, 0.871, 0.000 | 19, 0.931, 0.879, 0.000 |
| 10 | 20 | 20, 0.947, 0.898, 0.000 | 19, 0.940, 0.888, 0.000 | 19, 0.945, 0.893, 0.000 |

## 4. Pooled detection, action group only

| budget | basis | T1: n, mean, worst, lowest | T1new: n, mean, worst, lowest | T1 on the T1new identities |
|---|---|---|---|---|
| 1/7 | identities act-only judges (20) | 19, 0.068, 0.066, 0.000 | 18, 0.067, 0.065, 0.000 | -- |
| 1/7 | identities full judges (19; paper basis) | 18, 0.069, 0.067, 0.000 | 17, 0.068, 0.066, 0.000 | 17, 0.073, 0.071, 0.000 |
| 1 | identities act-only judges (20) | 20, 0.072, 0.066, 0.000 | 19, 0.072, 0.064, 0.000 | -- |
| 1 | identities full judges (20; paper basis) | 20, 0.072, 0.066, 0.000 | 19, 0.072, 0.064, 0.000 | 19, 0.076, 0.069, 0.000 |

## 5. Per identity, full Ambit (mean / min (checkpoints))

### budget 1/30 per identity-day

| identity | T1 events | T1 | T1new events | T1new |
|---|---|---|---|---|
| admin-sso-role | 200 | 0.085 / 0.085 (20) | 200 | 0.085 / 0.085 (20) |
| analytics-lambda-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| app-platform-role | 200 | 0.428 / 0.375 (16) | 200 | 0.117 / 0.000 (16) |
| ecs-task-exec-role | 200 | 0.895 / 0.895 (20) | 200 | 0.900 / 0.900 (20) |
| marketplace-lambda-role | 200 | 0.945 / 0.945 (20) | 200 | 0.945 / 0.945 (20) |
| service-role-autoscaling | 200 | 0.295 / 0.295 (5) | 200 | 0.295 / 0.295 (5) |
| service-role-devopsguru | 200 | 1.000 / 1.000 (18) | 0 | no checkpoint after the judging start |
| service-role-ecs | 200 | 0.125 / 0.125 (19) | 200 | 0.125 / 0.125 (19) |
| service-role-elb | 200 | 1.000 / 1.000 (18) | 200 | 1.000 / 1.000 (18) |
| service-role-rds | 29 | 1.000 / 1.000 (1) | 29 | 1.000 / 1.000 (1) |
| service-role-sso | 118 | 0.000 / 0.000 (4) | 118 | 0.000 / 0.000 (4) |

### budget 1/7 per identity-day

| identity | T1 events | T1 | T1new events | T1new |
|---|---|---|---|---|
| admin-sso-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| analytics-lambda-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| app-platform-role | 200 | 0.650 / 0.645 (20) | 200 | 0.625 / 0.625 (20) |
| backend-codedeploy-role | 200 | no checkpoint after the judging start | 200 | no checkpoint after the judging start |
| ecs-task-exec-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| logproc-lambda-role | 200 | 0.945 / 0.945 (7) | 200 | 0.945 / 0.945 (7) |
| marketplace-lambda-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| marketplace-resolve-role-test | 200 | 1.000 / 1.000 (6) | 200 | 1.000 / 1.000 (6) |
| monitoring-role-rds | 200 | 1.000 / 1.000 (10) | 200 | 1.000 / 1.000 (10) |
| secaudit-admin | 200 | 0.840 / 0.840 (4) | 200 | 0.845 / 0.845 (4) |
| secaudit-role | 200 | 1.000 / 1.000 (14) | 200 | 1.000 / 1.000 (14) |
| secaudit-role-b | 200 | 0.045 / 0.030 (10) | 200 | 0.031 / 0.030 (10) |
| service-role-autoscaling | 200 | 0.540 / 0.295 (20) | 200 | 0.540 / 0.295 (20) |
| service-role-devopsguru | 200 | 1.000 / 1.000 (20) | 0 | no checkpoint after the judging start |
| service-role-ecs | 200 | 0.989 / 0.885 (20) | 200 | 0.989 / 0.885 (20) |
| service-role-eks | 200 | 0.830 / 0.830 (20) | 200 | 0.820 / 0.820 (20) |
| service-role-elb | 200 | 1.000 / 1.000 (18) | 200 | 1.000 / 1.000 (18) |
| service-role-rds | 29 | 1.000 / 1.000 (1) | 29 | 1.000 / 1.000 (1) |
| service-role-sso | 118 | 0.000 / 0.000 (20) | 118 | 0.000 / 0.000 (20) |

### budget 1/3 per identity-day

| identity | T1 events | T1 | T1new events | T1new |
|---|---|---|---|---|
| admin-sso-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| analytics-lambda-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| app-platform-role | 200 | 0.650 / 0.650 (20) | 200 | 0.625 / 0.625 (20) |
| backend-codedeploy-role | 200 | no checkpoint after the judging start | 200 | no checkpoint after the judging start |
| ecs-task-exec-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| logproc-lambda-role | 200 | 0.948 / 0.945 (20) | 200 | 0.948 / 0.945 (20) |
| marketplace-lambda-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| marketplace-resolve-role-test | 200 | 1.000 / 1.000 (6) | 200 | 1.000 / 1.000 (6) |
| monitoring-role-rds | 200 | 1.000 / 1.000 (10) | 200 | 1.000 / 1.000 (10) |
| secaudit-admin | 200 | 0.840 / 0.840 (7) | 200 | 0.845 / 0.845 (7) |
| secaudit-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| secaudit-role-b | 200 | 0.116 / 0.000 (19) | 200 | 0.052 / 0.000 (19) |
| service-role-autoscaling | 200 | 0.998 / 0.995 (20) | 200 | 0.998 / 0.995 (20) |
| service-role-devopsguru | 200 | 1.000 / 1.000 (20) | 0 | no checkpoint after the judging start |
| service-role-ecs | 200 | 0.996 / 0.915 (20) | 200 | 0.996 / 0.915 (20) |
| service-role-eks | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| service-role-elb | 200 | 1.000 / 1.000 (18) | 200 | 1.000 / 1.000 (18) |
| service-role-rds | 29 | 1.000 / 1.000 (1) | 29 | 1.000 / 1.000 (1) |
| service-role-sso | 118 | 0.000 / 0.000 (20) | 118 | 0.000 / 0.000 (20) |

### budget 1 per identity-day

| identity | T1 events | T1 | T1new events | T1new |
|---|---|---|---|---|
| admin-sso-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| analytics-lambda-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| app-platform-role | 200 | 0.755 / 0.650 (20) | 200 | 0.738 / 0.625 (20) |
| backend-codedeploy-role | 200 | 1.000 / 1.000 (11) | 200 | 1.000 / 1.000 (11) |
| ecs-task-exec-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| logproc-lambda-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| marketplace-lambda-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| marketplace-resolve-role-1 | 200 | 1.000 / 1.000 (14) | 200 | 1.000 / 1.000 (14) |
| marketplace-resolve-role-test | 200 | 1.000 / 1.000 (6) | 200 | 1.000 / 1.000 (6) |
| monitoring-role-rds | 200 | 1.000 / 1.000 (10) | 200 | 1.000 / 1.000 (10) |
| secaudit-admin | 200 | 0.903 / 0.840 (7) | 200 | 0.905 / 0.845 (7) |
| secaudit-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| secaudit-role-b | 200 | 0.419 / 0.000 (20) | 200 | 0.315 / 0.000 (20) |
| service-role-autoscaling | 200 | 1.000 / 0.995 (20) | 200 | 1.000 / 0.995 (20) |
| service-role-devopsguru | 200 | 1.000 / 1.000 (20) | 0 | no checkpoint after the judging start |
| service-role-ecs | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| service-role-eks | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| service-role-elb | 200 | 1.000 / 1.000 (18) | 200 | 1.000 / 1.000 (18) |
| service-role-rds | 29 | 1.000 / 1.000 (1) | 29 | 1.000 / 1.000 (1) |
| service-role-sso | 118 | 0.250 / 0.000 (20) | 118 | 0.250 / 0.000 (20) |

### budget 3 per identity-day

| identity | T1 events | T1 | T1new events | T1new |
|---|---|---|---|---|
| admin-sso-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| analytics-lambda-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| app-platform-role | 200 | 0.860 / 0.650 (20) | 200 | 0.850 / 0.625 (20) |
| backend-codedeploy-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| ecs-task-exec-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| logproc-lambda-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| marketplace-lambda-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| marketplace-resolve-role-1 | 200 | 1.000 / 1.000 (14) | 200 | 1.000 / 1.000 (14) |
| marketplace-resolve-role-test | 200 | 1.000 / 1.000 (6) | 200 | 1.000 / 1.000 (6) |
| monitoring-role-rds | 200 | 1.000 / 1.000 (10) | 200 | 1.000 / 1.000 (10) |
| secaudit-admin | 200 | 0.918 / 0.850 (20) | 200 | 0.918 / 0.850 (20) |
| secaudit-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| secaudit-role-b | 200 | 0.668 / 0.195 (20) | 200 | 0.534 / 0.075 (20) |
| service-role-autoscaling | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| service-role-devopsguru | 200 | 1.000 / 1.000 (20) | 0 | no checkpoint after the judging start |
| service-role-ecs | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| service-role-eks | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| service-role-elb | 200 | 1.000 / 1.000 (18) | 200 | 1.000 / 1.000 (18) |
| service-role-rds | 29 | 1.000 / 1.000 (1) | 29 | 1.000 / 1.000 (1) |
| service-role-sso | 118 | 0.250 / 0.000 (20) | 118 | 0.250 / 0.000 (20) |

### budget 10 per identity-day

| identity | T1 events | T1 | T1new events | T1new |
|---|---|---|---|---|
| admin-sso-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| analytics-lambda-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| app-platform-role | 200 | 0.930 / 0.650 (20) | 200 | 0.925 / 0.625 (20) |
| backend-codedeploy-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| ecs-task-exec-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| logproc-lambda-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| marketplace-lambda-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| marketplace-resolve-role-1 | 200 | 1.000 / 1.000 (14) | 200 | 1.000 / 1.000 (14) |
| marketplace-resolve-role-test | 200 | 1.000 / 1.000 (6) | 200 | 1.000 / 1.000 (6) |
| monitoring-role-rds | 200 | 1.000 / 1.000 (10) | 200 | 1.000 / 1.000 (10) |
| secaudit-admin | 200 | 0.925 / 0.850 (20) | 200 | 0.925 / 0.850 (20) |
| secaudit-role | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| secaudit-role-b | 200 | 0.841 / 0.470 (20) | 200 | 0.762 / 0.390 (20) |
| service-role-autoscaling | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| service-role-devopsguru | 200 | 1.000 / 1.000 (20) | 0 | no checkpoint after the judging start |
| service-role-ecs | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| service-role-eks | 200 | 1.000 / 1.000 (20) | 200 | 1.000 / 1.000 (20) |
| service-role-elb | 200 | 1.000 / 1.000 (18) | 200 | 1.000 / 1.000 (18) |
| service-role-rds | 29 | 1.000 / 1.000 (1) | 29 | 1.000 / 1.000 (1) |
| service-role-sso | 118 | 0.250 / 0.000 (20) | 118 | 0.250 / 0.000 (20) |

## 6. Per identity, action group only (mean / min (checkpoints))

| identity | T1 events | T1new events | T1 1/7 | T1new 1/7 | T1 1 | T1new 1 |
|---|---|---|---|---|---|---|
| admin-sso-role | 200 | 200 | 0.105 / 0.105 (20) | 0.105 / 0.105 (20) | 0.105 / 0.105 (20) | 0.105 / 0.105 (20) |
| analytics-lambda-role | 200 | 200 | 0.055 / 0.055 (20) | 0.055 / 0.055 (20) | 0.055 / 0.055 (20) | 0.055 / 0.055 (20) |
| app-platform-role | 200 | 200 | 0.009 / 0.000 (20) | 0.000 / 0.000 (20) | 0.010 / 0.000 (20) | 0.000 / 0.000 (20) |
| backend-codedeploy-role | 200 | 200 | no checkpoint after the judging start | no checkpoint after the judging start | 0.000 / 0.000 (20) | 0.000 / 0.000 (20) |
| ecs-task-exec-role | 200 | 200 | 0.050 / 0.050 (20) | 0.050 / 0.050 (20) | 0.050 / 0.050 (20) | 0.050 / 0.050 (20) |
| logproc-lambda-role | 200 | 200 | 0.069 / 0.050 (20) | 0.069 / 0.050 (20) | 0.105 / 0.105 (20) | 0.105 / 0.105 (20) |
| marketplace-lambda-role | 200 | 200 | 0.105 / 0.105 (20) | 0.105 / 0.105 (20) | 0.105 / 0.105 (20) | 0.105 / 0.105 (20) |
| marketplace-resolve-role-1 | 200 | 200 | 0.055 / 0.055 (14) | 0.055 / 0.055 (14) | 0.055 / 0.055 (14) | 0.055 / 0.055 (14) |
| marketplace-resolve-role-test | 200 | 200 | 0.055 / 0.055 (6) | 0.055 / 0.055 (6) | 0.055 / 0.055 (6) | 0.055 / 0.055 (6) |
| monitoring-role-rds | 200 | 200 | 0.005 / 0.005 (10) | 0.005 / 0.005 (10) | 0.005 / 0.005 (10) | 0.005 / 0.005 (10) |
| secaudit-admin | 200 | 200 | 0.001 / 0.000 (7) | 0.000 / 0.000 (7) | 0.103 / 0.000 (20) | 0.100 / 0.000 (20) |
| secaudit-role | 200 | 200 | 0.000 / 0.000 (20) | 0.000 / 0.000 (20) | 0.000 / 0.000 (20) | 0.000 / 0.000 (20) |
| secaudit-role-b | 200 | 200 | 0.004 / 0.000 (20) | 0.018 / 0.000 (20) | 0.009 / 0.000 (20) | 0.036 / 0.000 (20) |
| service-role-autoscaling | 200 | 200 | 0.000 / 0.000 (20) | 0.000 / 0.000 (20) | 0.000 / 0.000 (20) | 0.000 / 0.000 (20) |
| service-role-devopsguru | 200 | 0 | 0.000 / 0.000 (20) | no checkpoint after the judging start | 0.000 / 0.000 (20) | no checkpoint after the judging start |
| service-role-ecs | 200 | 200 | 0.105 / 0.105 (20) | 0.105 / 0.105 (20) | 0.105 / 0.105 (20) | 0.105 / 0.105 (20) |
| service-role-eks | 200 | 200 | 0.195 / 0.195 (20) | 0.105 / 0.105 (20) | 0.195 / 0.195 (20) | 0.105 / 0.105 (20) |
| service-role-elb | 200 | 200 | 0.480 / 0.480 (18) | 0.480 / 0.480 (18) | 0.480 / 0.480 (18) | 0.480 / 0.480 (18) |
| service-role-rds | 29 | 29 | 0.000 / 0.000 (1) | 0.000 / 0.000 (1) | 0.000 / 0.000 (1) | 0.000 / 0.000 (1) |
| service-role-sso | 118 | 118 | 0.000 / 0.000 (20) | 0.000 / 0.000 (20) | 0.000 / 0.000 (20) | 0.000 / 0.000 (20) |
