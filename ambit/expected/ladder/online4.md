## nominal 0.03333333333333333: judged identities 11/22

| identity | events (span d) | judged from event (day), days | Lu incidents (act/tgt/val) | Lu explained any / svc | Lu per 30d: all -> after svc | Lc incidents | Lc explained svc | Lc per 30d: all -> after svc |
|---|---|---|---|---|---|---|---|---|
| admin-sso-role | 668240 (227) | 108000 (91), 136 | 1 (0/0/1) | 0 / 0 | 0.2 -> 0.2 | 0 | 0 | 0.0 -> 0.0 |
| analytics-lambda-role | 48766 (305) | 1800 (91), 214 | 0 (0/0/0) | 0 / 0 | 0.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| app-platform-role | 5600604 (272) | 1789000 (90), 182 | 5 (2/2/3) | 3 / 1 | 0.8 -> 0.7 | 0 | 0 | 0.0 -> 0.0 |
| ecs-task-exec-role | 50389 (263) | 6100 (103), 160 | 1 (0/1/1) | 1 / 1 | 0.2 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| marketplace-lambda-role | 19980 (117) | 200 (103), 14 | 0 (0/0/0) | 0 / 0 | 0.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-autoscaling | 59597 (246) | 47000 (96), 150 | 0 (0/0/0) | 0 / 0 | 0.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-devopsguru | 18751 (261) | 6500 (91), 170 | 0 (0/0/0) | 0 / 0 | 0.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-ecs | 2983664 (302) | 637000 (90), 212 | 8 (4/5/5) | 6 / 6 | 1.1 -> 0.3 | 0 | 0 | 0.0 -> 0.0 |
| service-role-elb | 337 (391) | 100 (133), 258 | 6 (3/1/3) | 3 / 1 | 0.7 -> 0.6 | 0 | 0 | 0.0 -> 0.0 |
| service-role-rds | 105 (275) | 100 (249), 26 | 1 (0/0/1) | 1 / 1 | 1.1 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-sso | 768 (140) | 600 (91), 50 | 1 (1/0/0) | 1 / 1 | 0.6 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |

- pooled Lu: incidents 23, explained any 15 (0.65), svc 11 (0.48); identities within 2x the budget (per 30 days): before 11/11, after svc attribution 11/11
- pooled Lc: incidents 0, explained svc 0 (0.00)

### detection over checkpoints, nominal 0.03333333333333333 (mean / min over checkpoints; scenarios averaged per identity)

| identity | scenarios n | Lu scenarios | Lu T1 | Lc scenarios | Lc T1 | attribution gap: scenarios median / T1 / any |
|---|---|---|---|---|---|---|
| admin-sso-role | 5 | 0.82 / 0.00 | 0.08 / 0.09 | -- | -- | 0.00 / 0.01 / 0.10 |
| analytics-lambda-role | 9 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.15 |
| app-platform-role | 8 | 0.63 / 0.00 | 0.43 / 0.38 | -- | -- | 0.00 / 0.04 / 0.08 |
| ecs-task-exec-role | 3 | 1.00 / 1.00 | 0.89 / 0.90 | -- | -- | 0.00 / 0.13 / 0.15 |
| marketplace-lambda-role | 3 | 1.00 / 1.00 | 0.94 / 0.94 | -- | -- | 0.00 / 0.00 / 0.02 |
| service-role-autoscaling | 6 | 0.83 / 0.40 | 0.29 / 0.29 | -- | -- | 0.00 / 0.06 / 0.18 |
| service-role-devopsguru | 2 | 0.65 / 0.40 | 1.00 / 1.00 | -- | -- | 0.00 / 0.00 / 0.08 |
| service-role-ecs | 1 | 0.89 / 0.00 | 0.12 / 0.12 | -- | -- | 0.00 / 0.02 / 0.10 |
| service-role-elb | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.27 / 0.36 |
| service-role-rds | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.70 / 1.00 |
| service-role-sso | 0 | -- | 0.00 / 0.00 | -- | -- | nan / 0.39 / 0.52 |

- identity means: Lus 0.853 (n=8), Lut 0.616 (n=11)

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
| app-platform-role | 8 | 0.76 / 0.00 | 0.65 / 0.65 | -- | -- | 0.00 / 0.04 / 0.08 |
| ecs-task-exec-role | 3 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.13 / 0.15 |
| logproc-lambda-role | 2 | 1.00 / 1.00 | 0.95 / 0.94 | -- | -- | 0.00 / 0.01 / 0.02 |
| marketplace-lambda-role | 3 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.00 / 0.02 |
| marketplace-resolve-role-t | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.00 / 0.89 |
| monitoring-role-rds | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.00 / 0.68 |
| secaudit-admin | 0 | -- | 0.84 / 0.84 | -- | -- | nan / 0.89 / 0.91 |
| secaudit-role | 1 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.03 |
| secaudit-role-b | 6 | 0.16 / 0.00 | 0.05 / 0.03 | -- | -- | 0.00 / 0.38 / 0.49 |
| service-role-autoscaling | 6 | 0.84 / 0.40 | 0.54 / 0.29 | -- | -- | 0.00 / 0.06 / 0.18 |
| service-role-devopsguru | 2 | 0.70 / 0.40 | 1.00 / 1.00 | -- | -- | 0.00 / 0.00 / 0.08 |
| service-role-ecs | 1 | 0.95 / 0.00 | 0.99 / 0.89 | -- | -- | 0.00 / 0.02 / 0.10 |
| service-role-eks | 0 | -- | 0.83 / 0.83 | -- | -- | nan / 0.38 / 0.83 |
| service-role-elb | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.27 / 0.36 |
| service-role-rds | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.70 / 1.00 |
| service-role-sso | 0 | -- | 0.00 / 0.00 | -- | -- | nan / 0.39 / 0.52 |

- identity means: Lus 0.855 (n=11), Lut 0.824 (n=18)

## nominal 0.3333333333333333: judged identities 19/22

| identity | events (span d) | judged from event (day), days | Lu incidents (act/tgt/val) | Lu explained any / svc | Lu per 30d: all -> after svc | Lc incidents | Lc explained svc | Lc per 30d: all -> after svc |
|---|---|---|---|---|---|---|---|---|
| admin-sso-role | 668240 (227) | 4400 (9), 218 | 9 (4/4/6) | 6 / 3 | 1.2 -> 0.8 | 0 | 0 | 0.0 -> 0.0 |
| analytics-lambda-role | 48766 (305) | 400 (10), 295 | 2 (0/0/2) | 1 / 0 | 0.2 -> 0.2 | 0 | 0 | 0.0 -> 0.0 |
| app-platform-role | 5600604 (272) | 165000 (9), 263 | 89 (11/80/72) | 31 / 25 | 10.2 -> 7.3 | 0 | 0 | 0.0 -> 0.0 |
| backend-codedeploy-role | 1403 (21) | 1400 (21), 0 | 0 (0/0/0) | 0 / 0 | 0.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| ecs-task-exec-role | 50389 (263) | 1100 (23), 240 | 8 (0/8/8) | 8 / 8 | 1.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| logproc-lambda-role | 3341 (28) | 300 (9), 19 | 0 (0/0/0) | 0 / 0 | 0.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| marketplace-lambda-role | 19980 (117) | 100 (55), 62 | 5 (1/0/5) | 3 / 0 | 2.4 -> 2.4 | 0 | 0 | 0.0 -> 0.0 |
| marketplace-resolve-role-t | 124 (35) | 100 (23), 12 | 2 (0/0/2) | 2 / 0 | 5.0 -> 5.0 | 0 | 0 | 0.0 -> 0.0 |
| monitoring-role-rds | 152 (260) | 100 (42), 219 | 2 (0/0/2) | 2 / 0 | 0.3 -> 0.3 | 0 | 0 | 0.0 -> 0.0 |
| secaudit-admin | 5708 (52) | 4300 (11), 41 | 1 (1/0/0) | 0 / 0 | 0.7 -> 0.7 | 0 | 0 | 0.0 -> 0.0 |
| secaudit-role | 24091 (50) | 4400 (9), 41 | 0 (0/0/0) | 0 / 0 | 0.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| secaudit-role-b | 187360 (73) | 44000 (10), 63 | 4 (1/3/1) | 3 / 3 | 1.9 -> 0.5 | 0 | 0 | 0.0 -> 0.0 |
| service-role-autoscaling | 59597 (246) | 4200 (12), 234 | 8 (2/4/5) | 8 / 4 | 1.0 -> 0.5 | 0 | 0 | 0.0 -> 0.0 |
| service-role-devopsguru | 18751 (261) | 700 (10), 251 | 0 (0/0/0) | 0 / 0 | 0.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-ecs | 2983664 (302) | 100 (37), 265 | 69 (11/18/61) | 50 / 15 | 7.8 -> 6.1 | 0 | 0 | 0.0 -> 0.0 |
| service-role-eks | 6236 (64) | 200 (64), 0 | 3 (2/2/3) | 3 / 2 | 211.7 -> 70.6 | 0 | 0 | 0.0 -> 0.0 |
| service-role-elb | 337 (391) | 100 (133), 258 | 18 (3/4/18) | 4 / 1 | 2.1 -> 2.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-rds | 105 (275) | 100 (249), 26 | 2 (0/1/1) | 2 / 2 | 2.3 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-sso | 768 (140) | 100 (39), 101 | 1 (1/1/1) | 1 / 1 | 0.3 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |

- pooled Lu: incidents 223, explained any 124 (0.56), svc 64 (0.29); identities within 2x the budget (per 30 days): before 18/19, after svc attribution 18/19
- pooled Lc: incidents 0, explained svc 0 (0.00)

### detection over checkpoints, nominal 0.3333333333333333 (mean / min over checkpoints; scenarios averaged per identity)

| identity | scenarios n | Lu scenarios | Lu T1 | Lc scenarios | Lc T1 | attribution gap: scenarios median / T1 / any |
|---|---|---|---|---|---|---|
| admin-sso-role | 5 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.10 |
| analytics-lambda-role | 9 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.15 |
| app-platform-role | 8 | 0.76 / 0.00 | 0.65 / 0.65 | -- | -- | 0.00 / 0.04 / 0.08 |
| ecs-task-exec-role | 3 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.13 / 0.15 |
| logproc-lambda-role | 2 | 1.00 / 1.00 | 0.95 / 0.94 | -- | -- | 0.00 / 0.01 / 0.02 |
| marketplace-lambda-role | 3 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.00 / 0.02 |
| marketplace-resolve-role-t | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.00 / 0.89 |
| monitoring-role-rds | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.00 / 0.68 |
| secaudit-admin | 0 | -- | 0.84 / 0.84 | -- | -- | nan / 0.89 / 0.91 |
| secaudit-role | 1 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.03 |
| secaudit-role-b | 6 | 0.14 / 0.00 | 0.12 / 0.00 | -- | -- | 0.00 / 0.38 / 0.49 |
| service-role-autoscaling | 6 | 0.86 / 0.40 | 1.00 / 0.99 | -- | -- | 0.00 / 0.06 / 0.18 |
| service-role-devopsguru | 2 | 0.70 / 0.50 | 1.00 / 1.00 | -- | -- | 0.00 / 0.00 / 0.08 |
| service-role-ecs | 1 | 0.95 / 0.00 | 1.00 / 0.92 | -- | -- | 0.00 / 0.02 / 0.10 |
| service-role-eks | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.38 / 0.83 |
| service-role-elb | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.27 / 0.36 |
| service-role-rds | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.70 / 1.00 |
| service-role-sso | 0 | -- | 0.00 / 0.00 | -- | -- | nan / 0.39 / 0.52 |

- identity means: Lus 0.855 (n=11), Lut 0.864 (n=18)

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
| app-platform-role | 8 | 0.82 / 0.00 | 0.76 / 0.65 | -- | -- | 0.00 / 0.04 / 0.08 |
| backend-codedeploy-role | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.05 / 1.00 |
| ecs-task-exec-role | 3 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.13 / 0.15 |
| logproc-lambda-role | 2 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.02 |
| marketplace-lambda-role | 3 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.00 / 0.02 |
| marketplace-resolve-role-1 | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.27 / 0.98 |
| marketplace-resolve-role-t | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.00 / 0.89 |
| monitoring-role-rds | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.00 / 0.68 |
| secaudit-admin | 0 | -- | 0.90 / 0.84 | -- | -- | nan / 0.89 / 0.91 |
| secaudit-role | 1 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.03 |
| secaudit-role-b | 6 | 0.26 / 0.00 | 0.42 / 0.00 | -- | -- | 0.00 / 0.38 / 0.49 |
| service-role-autoscaling | 6 | 0.89 / 0.40 | 1.00 / 0.99 | -- | -- | 0.00 / 0.06 / 0.18 |
| service-role-devopsguru | 2 | 0.70 / 0.50 | 1.00 / 1.00 | -- | -- | 0.00 / 0.00 / 0.08 |
| service-role-ecs | 1 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.02 / 0.10 |
| service-role-eks | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.38 / 0.83 |
| service-role-elb | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.27 / 0.36 |
| service-role-rds | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.70 / 1.00 |
| service-role-sso | 0 | -- | 0.25 / 0.00 | -- | -- | nan / 0.39 / 0.52 |

- identity means: Lus 0.879 (n=11), Lut 0.916 (n=20)

## nominal 3.0: judged identities 20/22

| identity | events (span d) | judged from event (day), days | Lu incidents (act/tgt/val) | Lu explained any / svc | Lu per 30d: all -> after svc | Lc incidents | Lc explained svc | Lc per 30d: all -> after svc |
|---|---|---|---|---|---|---|---|---|
| admin-sso-role | 668240 (227) | 100 (0), 226 | 16 (7/5/12) | 11 / 4 | 2.1 -> 1.6 | 0 | 0 | 0.0 -> 0.0 |
| analytics-lambda-role | 48766 (305) | 100 (1), 304 | 2 (0/0/2) | 1 / 0 | 0.2 -> 0.2 | 0 | 0 | 0.0 -> 0.0 |
| app-platform-role | 5600604 (272) | 100 (0), 272 | 342 (17/163/320) | 96 / 73 | 37.7 -> 29.7 | 0 | 0 | 0.0 -> 0.0 |
| backend-codedeploy-role | 1403 (21) | 100 (1), 20 | 5 (0/0/5) | 5 / 0 | 7.5 -> 7.5 | 0 | 0 | 0.0 -> 0.0 |
| ecs-task-exec-role | 50389 (263) | 100 (1), 262 | 32 (1/14/32) | 32 / 31 | 3.7 -> 0.1 | 0 | 0 | 0.0 -> 0.0 |
| logproc-lambda-role | 3341 (28) | 100 (8), 20 | 1 (0/0/1) | 1 / 0 | 1.5 -> 1.5 | 0 | 0 | 0.0 -> 0.0 |
| marketplace-lambda-role | 19980 (117) | 100 (55), 62 | 28 (1/0/28) | 5 / 0 | 13.6 -> 13.6 | 0 | 0 | 0.0 -> 0.0 |
| marketplace-resolve-role-1 | 195 (110) | 100 (7), 103 | 8 (1/0/8) | 7 / 0 | 2.3 -> 2.3 | 0 | 0 | 0.0 -> 0.0 |
| marketplace-resolve-role-t | 124 (35) | 100 (23), 12 | 2 (1/0/2) | 2 / 0 | 5.0 -> 5.0 | 0 | 0 | 0.0 -> 0.0 |
| monitoring-role-rds | 152 (260) | 100 (42), 219 | 2 (0/0/2) | 2 / 0 | 0.3 -> 0.3 | 0 | 0 | 0.0 -> 0.0 |
| secaudit-admin | 5708 (52) | 100 (0), 52 | 12 (5/5/8) | 10 / 8 | 6.9 -> 2.3 | 0 | 0 | 0.0 -> 0.0 |
| secaudit-role | 24091 (50) | 100 (0), 50 | 5 (0/0/5) | 5 / 5 | 3.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| secaudit-role-b | 187360 (73) | 100 (0), 73 | 33 (10/16/28) | 16 / 10 | 13.6 -> 9.5 | 0 | 0 | 0.0 -> 0.0 |
| service-role-autoscaling | 59597 (246) | 100 (0), 246 | 25 (7/20/16) | 25 / 19 | 3.0 -> 0.7 | 0 | 0 | 0.0 -> 0.0 |
| service-role-devopsguru | 18751 (261) | 100 (2), 259 | 0 (0/0/0) | 0 / 0 | 0.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-ecs | 2983664 (302) | 100 (37), 265 | 582 (11/37/576) | 128 / 16 | 65.9 -> 64.1 | 0 | 0 | 0.0 -> 0.0 |
| service-role-eks | 6236 (64) | 100 (0), 64 | 1 (1/1/1) | 1 / 1 | 0.5 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-elb | 337 (391) | 100 (133), 258 | 18 (3/4/18) | 4 / 1 | 2.1 -> 2.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-rds | 105 (275) | 100 (249), 26 | 2 (0/1/1) | 2 / 2 | 2.3 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-sso | 768 (140) | 100 (39), 101 | 3 (1/3/3) | 3 / 2 | 0.9 -> 0.3 | 0 | 0 | 0.0 -> 0.0 |

- pooled Lu: incidents 1119, explained any 356 (0.32), svc 172 (0.15); identities within 2x the budget (per 30 days): before 20/20, after svc attribution 20/20
- pooled Lc: incidents 0, explained svc 0 (0.00)

### detection over checkpoints, nominal 3.0 (mean / min over checkpoints; scenarios averaged per identity)

| identity | scenarios n | Lu scenarios | Lu T1 | Lc scenarios | Lc T1 | attribution gap: scenarios median / T1 / any |
|---|---|---|---|---|---|---|
| admin-sso-role | 5 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.10 |
| analytics-lambda-role | 9 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.15 |
| app-platform-role | 8 | 0.84 / 0.00 | 0.86 / 0.65 | -- | -- | 0.00 / 0.04 / 0.08 |
| backend-codedeploy-role | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.05 / 1.00 |
| ecs-task-exec-role | 3 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.13 / 0.15 |
| logproc-lambda-role | 2 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.02 |
| marketplace-lambda-role | 3 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.00 / 0.02 |
| marketplace-resolve-role-1 | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.27 / 0.98 |
| marketplace-resolve-role-t | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.00 / 0.89 |
| monitoring-role-rds | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.00 / 0.68 |
| secaudit-admin | 0 | -- | 0.92 / 0.85 | -- | -- | nan / 0.89 / 0.91 |
| secaudit-role | 1 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.03 |
| secaudit-role-b | 6 | 0.34 / 0.00 | 0.67 / 0.20 | -- | -- | 0.00 / 0.38 / 0.49 |
| service-role-autoscaling | 6 | 0.89 / 0.40 | 1.00 / 1.00 | -- | -- | 0.00 / 0.06 / 0.18 |
| service-role-devopsguru | 2 | 0.70 / 0.50 | 1.00 / 1.00 | -- | -- | 0.00 / 0.00 / 0.08 |
| service-role-ecs | 1 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.02 / 0.10 |
| service-role-eks | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.38 / 0.83 |
| service-role-elb | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.27 / 0.36 |
| service-role-rds | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.70 / 1.00 |
| service-role-sso | 0 | -- | 0.25 / 0.00 | -- | -- | nan / 0.39 / 0.52 |

- identity means: Lus 0.888 (n=11), Lut 0.935 (n=20)

## nominal 10.0: judged identities 20/22

| identity | events (span d) | judged from event (day), days | Lu incidents (act/tgt/val) | Lu explained any / svc | Lu per 30d: all -> after svc | Lc incidents | Lc explained svc | Lc per 30d: all -> after svc |
|---|---|---|---|---|---|---|---|---|
| admin-sso-role | 668240 (227) | 100 (0), 226 | 19 (7/10/17) | 14 / 3 | 2.5 -> 2.1 | 0 | 0 | 0.0 -> 0.0 |
| analytics-lambda-role | 48766 (305) | 100 (1), 304 | 2 (0/0/2) | 1 / 0 | 0.2 -> 0.2 | 0 | 0 | 0.0 -> 0.0 |
| app-platform-role | 5600604 (272) | 100 (0), 272 | 785 (17/208/769) | 139 / 101 | 86.6 -> 75.4 | 0 | 0 | 0.0 -> 0.0 |
| backend-codedeploy-role | 1403 (21) | 100 (1), 20 | 6 (1/0/6) | 6 / 2 | 9.0 -> 6.0 | 0 | 0 | 0.0 -> 0.0 |
| ecs-task-exec-role | 50389 (263) | 100 (1), 262 | 100 (1/14/100) | 79 / 69 | 11.4 -> 3.5 | 0 | 0 | 0.0 -> 0.0 |
| logproc-lambda-role | 3341 (28) | 100 (8), 20 | 1 (0/0/1) | 1 / 0 | 1.5 -> 1.5 | 0 | 0 | 0.0 -> 0.0 |
| marketplace-lambda-role | 19980 (117) | 100 (55), 62 | 84 (1/0/84) | 5 / 0 | 40.9 -> 40.9 | 0 | 0 | 0.0 -> 0.0 |
| marketplace-resolve-role-1 | 195 (110) | 100 (7), 103 | 8 (1/0/8) | 7 / 0 | 2.3 -> 2.3 | 0 | 0 | 0.0 -> 0.0 |
| marketplace-resolve-role-t | 124 (35) | 100 (23), 12 | 2 (1/0/2) | 2 / 0 | 5.0 -> 5.0 | 0 | 0 | 0.0 -> 0.0 |
| monitoring-role-rds | 152 (260) | 100 (42), 219 | 2 (0/0/2) | 2 / 0 | 0.3 -> 0.3 | 0 | 0 | 0.0 -> 0.0 |
| secaudit-admin | 5708 (52) | 100 (0), 52 | 14 (6/5/9) | 12 / 9 | 8.1 -> 2.9 | 0 | 0 | 0.0 -> 0.0 |
| secaudit-role | 24091 (50) | 100 (0), 50 | 6 (0/0/6) | 6 / 6 | 3.6 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| secaudit-role-b | 187360 (73) | 100 (0), 73 | 41 (10/24/36) | 18 / 11 | 16.9 -> 12.4 | 0 | 0 | 0.0 -> 0.0 |
| service-role-autoscaling | 59597 (246) | 100 (0), 246 | 24 (8/22/18) | 24 / 18 | 2.9 -> 0.7 | 0 | 0 | 0.0 -> 0.0 |
| service-role-devopsguru | 18751 (261) | 100 (2), 259 | 0 (0/0/0) | 0 / 0 | 0.0 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-ecs | 2983664 (302) | 100 (37), 265 | 875 (12/44/869) | 137 / 15 | 99.1 -> 97.4 | 0 | 0 | 0.0 -> 0.0 |
| service-role-eks | 6236 (64) | 100 (0), 64 | 1 (1/1/1) | 1 / 1 | 0.5 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-elb | 337 (391) | 100 (133), 258 | 18 (3/4/18) | 4 / 1 | 2.1 -> 2.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-rds | 105 (275) | 100 (249), 26 | 2 (0/1/1) | 2 / 2 | 2.3 -> 0.0 | 0 | 0 | 0.0 -> 0.0 |
| service-role-sso | 768 (140) | 100 (39), 101 | 3 (1/3/3) | 3 / 2 | 0.9 -> 0.3 | 0 | 0 | 0.0 -> 0.0 |

- pooled Lu: incidents 1993, explained any 463 (0.23), svc 240 (0.12); identities within 2x the budget (per 30 days): before 20/20, after svc attribution 20/20
- pooled Lc: incidents 0, explained svc 0 (0.00)

### detection over checkpoints, nominal 10.0 (mean / min over checkpoints; scenarios averaged per identity)

| identity | scenarios n | Lu scenarios | Lu T1 | Lc scenarios | Lc T1 | attribution gap: scenarios median / T1 / any |
|---|---|---|---|---|---|---|
| admin-sso-role | 5 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.10 |
| analytics-lambda-role | 9 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.15 |
| app-platform-role | 8 | 0.88 / 0.00 | 0.93 / 0.65 | -- | -- | 0.00 / 0.04 / 0.08 |
| backend-codedeploy-role | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.05 / 1.00 |
| ecs-task-exec-role | 3 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.13 / 0.15 |
| logproc-lambda-role | 2 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.02 |
| marketplace-lambda-role | 3 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.00 / 0.02 |
| marketplace-resolve-role-1 | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.27 / 0.98 |
| marketplace-resolve-role-t | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.00 / 0.89 |
| monitoring-role-rds | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.00 / 0.68 |
| secaudit-admin | 0 | -- | 0.93 / 0.85 | -- | -- | nan / 0.89 / 0.91 |
| secaudit-role | 1 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.01 / 0.03 |
| secaudit-role-b | 6 | 0.36 / 0.00 | 0.84 / 0.47 | -- | -- | 0.00 / 0.38 / 0.49 |
| service-role-autoscaling | 6 | 0.89 / 0.40 | 1.00 / 1.00 | -- | -- | 0.00 / 0.06 / 0.18 |
| service-role-devopsguru | 2 | 0.70 / 0.50 | 1.00 / 1.00 | -- | -- | 0.00 / 0.00 / 0.08 |
| service-role-ecs | 1 | 1.00 / 1.00 | 1.00 / 1.00 | -- | -- | 0.00 / 0.02 / 0.10 |
| service-role-eks | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.38 / 0.83 |
| service-role-elb | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.27 / 0.36 |
| service-role-rds | 0 | -- | 1.00 / 1.00 | -- | -- | nan / 0.70 / 1.00 |
| service-role-sso | 0 | -- | 0.25 / 0.00 | -- | -- | nan / 0.39 / 0.52 |

- identity means: Lus 0.893 (n=11), Lut 0.947 (n=20)

## AT-2 poisoning (mean over checkpoints): C0 Y clean | C1 Y, X-again (X scores in calibration) | C2 Y, X-again (X absorbed)

| identity | budget | X first | C0 | C1 Y | C1 X again | C2 Y | C2 X again | checkpoints |
|---|---|---|---|---|---|---|---|---|
| admin-sso-role | 0.143 | SCfirst | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 20 |
| admin-sso-role | 1.000 | SCfirst | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 20 |
| admin-sso-role | 0.143 | T1first | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | 20 |
| admin-sso-role | 1.000 | T1first | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | 20 |
| analytics-lambda-role | 0.143 | SCfirst | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 20 |
| analytics-lambda-role | 1.000 | SCfirst | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 20 |
| analytics-lambda-role | 0.143 | T1first | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | 20 |
| analytics-lambda-role | 1.000 | T1first | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | 20 |
| app-platform-role | 0.143 | SCfirst | 0.65 | 0.65 | 0.00 | 0.65 | 0.00 | 20 |
| app-platform-role | 1.000 | SCfirst | 0.76 | 0.76 | 0.00 | 0.76 | 0.00 | 20 |
| app-platform-role | 0.143 | T1first | 0.85 | 0.85 | 0.00 | 0.85 | 0.00 | 20 |
| app-platform-role | 1.000 | T1first | 0.95 | 0.95 | 0.01 | 0.95 | 0.00 | 20 |
| ecs-task-exec-role | 0.143 | SCfirst | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 20 |
| ecs-task-exec-role | 1.000 | SCfirst | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 20 |
| ecs-task-exec-role | 0.143 | T1first | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 20 |
| ecs-task-exec-role | 1.000 | T1first | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 20 |
| logproc-lambda-role | 0.143 | SCfirst | 0.95 | 0.95 | 0.00 | 0.95 | 0.00 | 7 |
| logproc-lambda-role | 1.000 | SCfirst | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 20 |
| logproc-lambda-role | 0.143 | T1first | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | 7 |
| logproc-lambda-role | 1.000 | T1first | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | 20 |
| marketplace-lambda-role | 0.143 | SCfirst | 1.00 | 0.95 | 0.00 | 0.95 | 0.00 | 20 |
| marketplace-lambda-role | 1.000 | SCfirst | 1.00 | 0.95 | 0.00 | 0.95 | 0.00 | 20 |
| marketplace-lambda-role | 0.143 | T1first | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 20 |
| marketplace-lambda-role | 1.000 | T1first | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 20 |
| secaudit-role | 0.143 | SCfirst | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 14 |
| secaudit-role | 1.000 | SCfirst | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 20 |
| secaudit-role | 0.143 | T1first | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | 14 |
| secaudit-role | 1.000 | T1first | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | 20 |
| secaudit-role-b | 0.143 | SCfirst | 0.05 | 0.05 | 0.00 | 0.05 | 0.00 | 10 |
| secaudit-role-b | 1.000 | SCfirst | 0.42 | 0.35 | 0.00 | 0.35 | 0.00 | 20 |
| secaudit-role-b | 0.143 | T1first | 0.02 | 0.02 | 0.00 | 0.02 | 0.00 | 10 |
| secaudit-role-b | 1.000 | T1first | 0.33 | 0.25 | 0.01 | 0.25 | 0.00 | 20 |
| service-role-autoscaling | 0.143 | SCfirst | 0.54 | 0.54 | 0.01 | 0.54 | 0.00 | 20 |
| service-role-autoscaling | 1.000 | SCfirst | 1.00 | 1.00 | 0.01 | 1.00 | 0.00 | 20 |
| service-role-autoscaling | 0.143 | T1first | 0.99 | 0.49 | 0.00 | 0.49 | 0.00 | 20 |
| service-role-autoscaling | 1.000 | T1first | 0.99 | 0.96 | 0.00 | 0.96 | 0.00 | 20 |
| service-role-devopsguru | 0.143 | SCfirst | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 20 |
| service-role-devopsguru | 1.000 | SCfirst | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 20 |
| service-role-devopsguru | 0.143 | T1first | 0.49 | 0.19 | 0.00 | 0.19 | 0.00 | 20 |
| service-role-devopsguru | 1.000 | T1first | 0.50 | 0.20 | 0.00 | 0.20 | 0.00 | 20 |
| service-role-ecs | 0.143 | SCfirst | 0.99 | 0.98 | 0.00 | 0.98 | 0.00 | 20 |
| service-role-ecs | 1.000 | SCfirst | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 20 |
| service-role-ecs | 0.143 | T1first | 0.95 | 0.95 | 0.00 | 0.95 | 0.00 | 20 |
| service-role-ecs | 1.000 | T1first | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 20 |