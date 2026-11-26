## nominal 0.14285714285714285: judged identities 19/22

| identity | events (span d) | judged from event (day), days | Lu incidents (act/tgt/val) | Lu explained any / svc | Lu per 30d: all -> after svc | Lc incidents | Lc explained svc | Lc per 30d: all -> after svc |
|---|---|---|---|---|---|---|---|---|
| admin-sso-role | 668240 (227) | 12200 (21), 206 | 3 (1/0/2) | 0 / 0 | 0.4 -> 0.4 | 0 | 0 | 0.0 -> 0.0 |
| analytics-lambda-role | 48766 (305) | 600 (32), 273 | 2 (0/0/2) | 1 / 0 | 0.2 -> 0.2 | 0 | 0 | 0.0 -> 0.0 |
| app-platform-role | 5600604 (272) | 377000 (21), 251 | 29 (8/21/19) | 16 / 12 | 3.5 -> 2.0 | 0 | 0 | 0.0 -> 0.0 |
| backend-codedeploy-role | 1403 (21) | 1400 (21), 0 | 0 (0/0/0) | 0 / 0 | 0.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| ecs-task-exec-role | 50389 (263) | 1100 (23), 240 | 4 (0/4/4) | 4 / 4 | 0.5 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| logproc-lambda-role | 3341 (28) | 2300 (21), 7 | 0 (0/0/0) | 0 / 0 | 0.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| marketplace-lambda-role | 19980 (117) | 100 (55), 62 | 3 (1/0/2) | 3 / 0 | 1.5 -> 1.5 | 0 | 0 | 0.0 -> 0.0 |
| marketplace-resolve-role-t | 124 (35) | 100 (23), 12 | 2 (0/0/2) | 2 / 0 | 5.0 -> 5.0 | 0 | 0 | 0.0 -> 0.0 |
| monitoring-role-rds | 152 (260) | 100 (42), 219 | 2 (0/0/2) | 2 / 0 | 0.3 -> 0.3 | 0 | 0 | 0.0 -> 0.0 |
| secaudit-admin | 5708 (52) | 5000 (27), 25 | 0 (0/0/0) | 0 / 0 | 0.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| secaudit-role | 24091 (50) | 10200 (21), 29 | 0 (0/0/0) | 0 / 0 | 0.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| secaudit-role-b | 187360 (73) | 131000 (21), 52 | 1 (1/0/0) | 0 / 0 | 0.6 -> 0.6 | 0 | 0 | 0.0 -> 0.0 |
| service-role-autoscaling | 59597 (246) | 4900 (41), 205 | 3 (2/0/2) | 3 / 1 | 0.4 -> 0.3 | 0 | 0 | 0.0 -> 0.0 |
| service-role-devopsguru | 18751 (261) | 1500 (21), 240 | 0 (0/0/0) | 0 / 0 | 0.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-ecs | 2983664 (302) | 100 (37), 265 | 29 (11/17/19) | 24 / 15 | 3.3 -> 1.6 | 0 | 0 | 0.0 -> 0.0 |
| service-role-eks | 6236 (64) | 200 (64), 0 | 2 (2/1/2) | 2 / 2 | 141.1 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-elb | 337 (391) | 100 (133), 258 | 16 (3/4/16) | 4 / 1 | 1.9 -> 1.7 | 0 | 0 | 0.0 -> 0.0 |
| service-role-rds | 105 (275) | 100 (249), 26 | 2 (0/1/1) | 2 / 2 | 2.3 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-sso | 768 (140) | 100 (39), 101 | 1 (1/1/1) | 1 / 1 | 0.3 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |

- pooled Lu: incidents 99, explained any 64 (0.65), svc 38 (0.38); identities within 2x the budget (per 30 days): before 18/19, after svc attribution 19/19
- pooled Lc: incidents 0, explained svc 0 (0.00)

### detection over checkpoints, nominal 0.14285714285714285 (mean / min over checkpoints; scenarios averaged per identity)

| identity | scenarios n | Lu scenarios | Lu T1 | Lc scenarios | Lc T1 | attribution gap: scenarios median / T1 / any |
|---|---|---|---|---|---|---|
| admin-sso-role | 5 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.10 |
| analytics-lambda-role | 9 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.15 |
| app-platform-role | 8 | 0.77 / 0.00 | 0.64 / 0.38 | -- | -- | 0.00 / 0.04 / 0.08 |
| ecs-task-exec-role | 3 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.13 / 0.15 |
| logproc-lambda-role | 2 | 1.00 / 1.00 | 0.95 / 0.94 | -- | -- | 0.00 / 0.01 / 0.02 |
| marketplace-lambda-role | 3 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.00 / 0.02 |
| marketplace-resolve-role-t | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.00 / 0.89 |
| monitoring-role-rds | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.00 / 0.68 |
| secaudit-admin | 0 | -- | 0.84 / 0.84 | -- | -- | nan / 0.89 / 0.91 |
| secaudit-role | 1 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.03 |
| secaudit-role-b | 6 | 0.16 / 0.00 | 0.05 / 0.03 | -- | -- | 0.00 / 0.38 / 0.49 |
| service-role-autoscaling | 6 | 0.84 / 0.40 | 0.60 / 0.29 | -- | -- | 0.00 / 0.06 / 0.18 |
| service-role-devopsguru | 2 | 0.70 / 0.40 | 1.00 / 1.00 | -- | -- | 0.00 / 0.00 / 0.08 |
| service-role-ecs | 1 | 0.87 / 0.00 | 0.98 / 0.89 | -- | -- | 0.00 / 0.02 / 0.10 |
| service-role-eks | 0 | -- | 0.83 / 0.74 | -- | -- | nan / 0.38 / 0.83 |
| service-role-elb | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.27 / 0.36 |
| service-role-rds | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.70 / 1.00 |
| service-role-sso | 0 | -- | 0.00 / 0.00 | -- | -- | nan / 0.39 / 0.52 |

- identity means: Lus 0.849 (n=11), Lut 0.827 (n=18)

## nominal 1.0: judged identities 20/22

| identity | events (span d) | judged from event (day), days | Lu incidents (act/tgt/val) | Lu explained any / svc | Lu per 30d: all -> after svc | Lc incidents | Lc explained svc | Lc per 30d: all -> after svc |
|---|---|---|---|---|---|---|---|---|
| admin-sso-role | 668240 (227) | 1500 (3), 224 | 12 (4/5/10) | 9 / 3 | 1.6 -> 1.2 | 0 | 0 | 0.0 -> 0.0 |
| analytics-lambda-role | 48766 (305) | 200 (7), 298 | 2 (0/0/2) | 1 / 0 | 0.2 -> 0.2 | 0 | 0 | 0.0 -> 0.0 |
| app-platform-role | 5600604 (272) | 68000 (3), 269 | 159 (13/128/140) | 63 / 53 | 17.7 -> 11.8 | 0 | 0 | 0.0 -> 0.0 |
| backend-codedeploy-role | 1403 (21) | 900 (3), 18 | 3 (0/0/3) | 3 / 0 | 5.1 -> 5.1 | 0 | 0 | 0.0 -> 0.0 |
| ecs-task-exec-role | 50389 (263) | 200 (4), 259 | 17 (0/11/16) | 17 / 16 | 2.0 -> 0.1 | 0 | 0 | 0.0 -> 0.0 |
| logproc-lambda-role | 3341 (28) | 100 (8), 20 | 0 (0/0/0) | 0 / 0 | 0.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| marketplace-lambda-role | 19980 (117) | 100 (55), 62 | 15 (1/0/15) | 5 / 0 | 7.3 -> 7.3 | 0 | 0 | 0.0 -> 0.0 |
| marketplace-resolve-role-1 | 195 (110) | 100 (7), 103 | 5 (1/0/4) | 4 / 0 | 1.5 -> 1.5 | 0 | 0 | 0.0 -> 0.0 |
| marketplace-resolve-role-t | 124 (35) | 100 (23), 12 | 2 (1/0/2) | 2 / 0 | 5.0 -> 5.0 | 0 | 0 | 0.0 -> 0.0 |
| monitoring-role-rds | 152 (260) | 100 (42), 219 | 2 (0/0/2) | 2 / 0 | 0.3 -> 0.3 | 0 | 0 | 0.0 -> 0.0 |
| secaudit-admin | 5708 (52) | 4100 (6), 46 | 4 (4/0/0) | 2 / 0 | 2.6 -> 2.6 | 0 | 0 | 0.0 -> 0.0 |
| secaudit-role | 24091 (50) | 1500 (3), 47 | 2 (0/0/2) | 2 / 2 | 1.3 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| secaudit-role-b | 187360 (73) | 9800 (3), 70 | 12 (3/6/10) | 5 / 3 | 5.2 -> 3.9 | 0 | 0 | 0.0 -> 0.0 |
| service-role-autoscaling | 59597 (246) | 3200 (3), 243 | 17 (5/12/11) | 17 / 13 | 2.1 -> 0.5 | 0 | 0 | 0.0 -> 0.0 |
| service-role-devopsguru | 18751 (261) | 200 (3), 258 | 0 (0/0/0) | 0 / 0 | 0.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-ecs | 2983664 (302) | 100 (37), 265 | 208 (11/31/196) | 101 / 17 | 23.5 -> 21.6 | 0 | 0 | 0.0 -> 0.0 |
| service-role-eks | 6236 (64) | 200 (64), 0 | 4 (2/2/4) | 4 / 2 | 282.3 -> 141.1 | 0 | 0 | 0.0 -> 0.0 |
| service-role-elb | 337 (391) | 100 (133), 258 | 18 (3/4/18) | 4 / 1 | 2.1 -> 2.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-rds | 105 (275) | 100 (249), 26 | 2 (0/1/1) | 2 / 2 | 2.3 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-sso | 768 (140) | 100 (39), 101 | 3 (1/3/3) | 3 / 2 | 0.9 -> 0.3 | 0 | 0 | 0.0 -> 0.0 |

- pooled Lu: incidents 487, explained any 246 (0.51), svc 114 (0.23); identities within 2x the budget (per 30 days): before 19/20, after svc attribution 19/20
- pooled Lc: incidents 0, explained svc 0 (0.00)

### detection over checkpoints, nominal 1.0 (mean / min over checkpoints; scenarios averaged per identity)

| identity | scenarios n | Lu scenarios | Lu T1 | Lc scenarios | Lc T1 | attribution gap: scenarios median / T1 / any |
|---|---|---|---|---|---|---|
| admin-sso-role | 5 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.10 |
| analytics-lambda-role | 9 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.15 |
| app-platform-role | 8 | 0.83 / 0.00 | 0.73 / 0.65 | -- | -- | 0.00 / 0.04 / 0.08 |
| backend-codedeploy-role | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.05 / 1.00 |
| ecs-task-exec-role | 3 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.13 / 0.15 |
| logproc-lambda-role | 2 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.02 |
| marketplace-lambda-role | 3 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.00 / 0.02 |
| marketplace-resolve-role-1 | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.27 / 0.98 |
| marketplace-resolve-role-t | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.00 / 0.89 |
| monitoring-role-rds | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.00 / 0.68 |
| secaudit-admin | 0 | -- | 0.91 / 0.84 | -- | -- | nan / 0.89 / 0.91 |
| secaudit-role | 1 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.03 |
| secaudit-role-b | 6 | 0.26 / 0.00 | 0.42 / 0.00 | -- | -- | 0.00 / 0.38 / 0.49 |
| service-role-autoscaling | 6 | 0.88 / 0.40 | 1.00 / 0.99 | -- | -- | 0.00 / 0.06 / 0.18 |
| service-role-devopsguru | 2 | 0.70 / 0.50 | 1.00 / 1.00 | -- | -- | 0.00 / 0.00 / 0.08 |
| service-role-ecs | 1 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.02 / 0.10 |
| service-role-eks | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.38 / 0.83 |
| service-role-elb | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.27 / 0.36 |
| service-role-rds | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.70 / 1.00 |
| service-role-sso | 0 | -- | 0.28 / 0.00 | -- | -- | nan / 0.39 / 0.52 |

- identity means: Lus 0.879 (n=11), Lut 0.917 (n=20)
