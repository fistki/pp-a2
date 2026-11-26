M6 lag samples {'n_lag_samples': 29, 'lag_q50': 527.0, 'lag_q95': 16184.599999999984}

## M3 readiness (events since the last boundary crossing at the end of training / needed) and M5 gap

| identity | train events (days) | ready@0.1% act/tgt/val | ready@1% act/tgt/val | fixed 14d rule | slots >=100 obs: total(open) A/E/T/V | W two-means / q99 (s) |
|---|---|---|---|---|---|---|
| admin-sso-role | 155473 (183) | Y/Y/Y | Y/Y/Y | Y | A:1(0) E:3(0) T:6(0) V:16(1) | 49 / 300 |
| analytics-lambda-role | 39816 (262) | Y/Y/Y | Y/Y/Y | Y | A:1(0) E:2(0) T:8(0) V:4(1) | 49 / 5290 |
| apigw-logs-role | 58 (42) | n/n/n | n/n/n | n | A:0(0) E:0(0) T:0(0) V:0(0) | 4979 / 1355791 |
| app-platform-role | 4817372 (238) | Y/Y/Y | Y/Y/Y | Y | A:1(0) E:104(0) T:134(0) V:112(3) | 16 / 284 |
| backend-codedeploy-role | 1372 (6) | n/n/n | Y/Y/Y | n | A:1(0) E:2(0) T:5(0) V:3(2) | 78 / 2630 |
| ec2-instance-role | 88 (316) | n/n/n | n/n/n | n | A:0(0) E:0(0) T:0(0) V:0(0) | 7682 / 5693958 |
| ecs-task-exec-role | 22402 (229) | Y/Y/Y | Y/Y/Y | Y | A:1(0) E:4(0) T:11(1) V:13(4) | 37 / 2462 |
| logproc-lambda-role | 1811 (18) | n/n/n | Y/Y/Y | Y | A:1(0) E:2(0) T:8(0) V:4(1) | 49 / 3289 |
| marketplace-lambda-role | 146 (86) | n/n/n | n/n/n | n | A:1(1) E:0(0) T:0(0) V:0(0) | 624 / 1885586 |
| marketplace-resolve-role-1 | 186 (66) | n/n/n | n/n/n | n | A:1(1) E:0(0) T:0(0) V:0(0) | 78 / 478743 |
| marketplace-resolve-role-tes | 93 (6) | n/n/n | n/n/n | n | A:0(0) E:0(0) T:0(0) V:0(0) | 88 / 151915 |
| monitoring-role-rds | 129 (161) | n/n/n | n/n/n | n | A:1(1) E:0(0) T:0(0) V:0(0) | 2712 / 2559401 |
| secaudit-admin | 4927 (21) | n/n/n | n/Y/Y | Y | A:1(0) E:4(0) T:13(1) V:13(4) | 17 / 656 |
| secaudit-role | 22004 (46) | Y/Y/Y | Y/Y/Y | Y | A:1(0) E:2(0) T:5(0) V:14(0) | 158 / 300 |
| secaudit-role-b | 185715 (63) | Y/Y/Y | Y/Y/Y | Y | A:1(0) E:143(43) T:254(107) V:200(133) | 17 / 2 |
| service-role-autoscaling | 56795 (213) | Y/Y/Y | Y/Y/Y | Y | A:1(0) E:6(0) T:10(1) V:35(6) | 323 / 2418 |
| service-role-devopsguru | 16279 (227) | Y/Y/Y | Y/Y/Y | Y | A:1(0) E:2(0) T:2(0) V:4(0) | 60 / 3606 |
| service-role-ecs | 2635200 (268) | Y/Y/Y | Y/Y/Y | Y | A:1(0) E:22(6) T:44(15) V:57(36) | 5 / 40 |
| service-role-eks | 187 (0) | n/n/n | n/n/n | n | A:1(1) E:0(0) T:0(0) V:0(0) | 26 / 899 |
| service-role-elb | 284 (356) | n/n/n | n/n/n | n | A:1(1) E:1(1) T:1(1) V:1(1) | 1875 / 1450728 |
| service-role-rds | 101 (249) | n/n/n | n/n/n | n | A:1(1) E:0(0) T:0(0) V:0(0) | 2806 / 2945170 |
| service-role-sso | 753 (140) | n/n/n | n/n/n | n | A:1(0) E:1(0) T:1(0) V:1(0) | 384 / 29532 |

## operating point, nominal 0.001: realised rate / crossing events per day (evaluation part)

| identity (eval events, days) | Lc | Lb | P | Lc per group act/tgt/val (per day) | Lb per group |
|---|---|---|---|---|---|
| admin-sso-role (75000, 4.3) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| analytics-lambda-role (4475, 20.3) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| apigw-logs-role (9, 1.0) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| app-platform-role (75000, 3.3) | 0.0003 / 5.8 | 0.0011 / 24.0 | -- | 5.8/0.0/0.0 | 0.0/24.0/24.0 |
| backend-codedeploy-role (31, 1.9) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| ec2-instance-role (9, 26.2) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| ecs-task-exec-role (13994, 17.2) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| logproc-lambda-role (1530, 9.7) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| marketplace-lambda-role (9917, 7.4) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| marketplace-resolve-role-1 (9, 1.0) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| marketplace-resolve-role-t (31, 12.0) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| monitoring-role-rds (23, 54.0) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| secaudit-admin (781, 25.9) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| secaudit-role (1044, 2.2) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| secaudit-role-b (1645, 0.0) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| service-role-autoscaling (1401, 16.7) | 0.0014 / 0.1 | 0.0000 / 0.0 | -- | 0.1/0.1/0.0 | 0.0/0.0/0.0 |
| service-role-devopsguru (1236, 17.1) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| service-role-ecs (75000, 7.4) | 0.0007 / 7.2 | 0.0000 / 0.0 | -- | 1.3/0.5/5.3 | 0.0/0.0/0.0 |
| service-role-eks (3025, 0.2) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| service-role-elb (53, 34.0) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| service-role-rds (4, 0.0) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| service-role-sso (15, 0.2) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| within 2x nominal (continuous-stream identities) | 10/10 | 10/10 | 0/10 | | |

## incidents in the evaluation part, nominal 0.001: fixed 1h / two-means / q99 ; attribution of fixed-1h incidents (any 1h / same service 1h / same service learned lag) ; exposure

| identity | Lc incidents | Lc attributed | Lb incidents | Lb attributed | exposure any/svc/learned |
|---|---|---|---|---|---|
| admin-sso-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.05/0.00/0.00 |
| analytics-lambda-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.04/0.00/0.00 |
| apigw-logs-role | -- | -- | 0/0/0 | 0: 0/0/0 | 1.00/0.00/0.00 |
| app-platform-role | 16/16/16 | 16: 0/0/0 | 32/79/79 | 32: 1/0/0 | 0.06/0.00/0.01 |
| backend-codedeploy-role | -- | -- | 0/0/0 | 0: 0/0/0 | 1.00/0.23/0.61 |
| ec2-instance-role | -- | -- | 0/0/0 | 0: 0/0/0 | 1.00/0.78/0.78 |
| ecs-task-exec-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.00/0.00/0.00 |
| logproc-lambda-role | -- | -- | 0/0/0 | 0: 0/0/0 | 0.02/0.00/0.00 |
| marketplace-lambda-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.03/0.00/0.00 |
| marketplace-resolve-role-1 | -- | -- | 0/0/0 | 0: 0/0/0 | 1.00/0.00/0.00 |
| marketplace-resolve-role-t | -- | -- | 0/0/0 | 0: 0/0/0 | 0.81/0.00/0.00 |
| monitoring-role-rds | -- | -- | 0/0/0 | 0: 0/0/0 | 0.22/0.00/0.22 |
| secaudit-admin | -- | -- | 0/0/0 | 0: 0/0/0 | 0.52/0.50/0.50 |
| secaudit-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.00/0.00/0.00 |
| secaudit-role-b | -- | -- | 0/0/0 | 0: 0/0/0 | 0.00/0.00/0.00 |
| service-role-autoscaling | 1/1/1 | 1: 1/0/0 | 0/0/0 | 0: 0/0/0 | 0.13/0.02/0.04 |
| service-role-devopsguru | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.00/0.00/0.00 |
| service-role-ecs | 16/48/22 | 16: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.01/0.00/0.00 |
| service-role-eks | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.81/0.01/0.01 |
| service-role-elb | -- | -- | 0/0/0 | 0: 0/0/0 | 0.00/0.00/0.00 |
| service-role-rds | -- | -- | 0/0/0 | 0: 0/0/0 | 1.00/1.00/1.00 |
| service-role-sso | -- | -- | 0/0/0 | 0: 0/0/0 | 0.93/0.93/0.93 |

## attack event detection, nominal 0.001

| scenario | victim | n | Lc | Lb | P | Lb target group | no group fires (Lb) |
|---|---|---|---|---|---|---|---|
| T1 | admin-sso-role | 200 | 1.00 | 0.09 | nan | 0.00 | 0.92 |
| pay_struct|PAYS-admin | admin-sso-role | 160 | 1.00 | 0.00 | nan | 0.00 | 1.00 |
| v5|FL-03 | admin-sso-role | 1200 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|SC-LUCR3-Full | admin-sso-role | 472 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|FL-03 | admin-sso-role | 64 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|SC-LUCR3-Full | admin-sso-role | 40 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| T1 | analytics-lambda-r | 200 | 1.00 | 1.00 | nan | 1.00 | 0.00 |
| pay_struct|PAYS-analytics | analytics-lambda-r | 160 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|CS-01 | analytics-lambda-r | 264 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|FL-04 | analytics-lambda-r | 232 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|SC-Codecov-Lambda | analytics-lambda-r | 128 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|SC-LLMjacking | analytics-lambda-r | 864 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|A-COH-analytics | analytics-lambda-r | 40 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|FL-04 | analytics-lambda-r | 64 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|SC-Codecov-Lambda | analytics-lambda-r | 40 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|SC-LLMjacking | analytics-lambda-r | 40 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| T1 | app-platform-role | 200 | 1.00 | 0.65 | nan | 0.38 | 0.35 |
| v5|FL-05 | app-platform-role | 1200 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|SC-CapitalOne | app-platform-role | 1744 | 0.97 | 0.98 | nan | 0.00 | 0.02 |
| v5|WR-PAYLOAD-2 | app-platform-role | 320 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|WR-RATE-1 | app-platform-role | 648 | 0.99 | 0.00 | nan | 0.00 | 1.00 |
| v7|A-COH-app-platform | app-platform-role | 40 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|AX-PAYLOAD-2 | app-platform-role | 24 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|FL-05 | app-platform-role | 64 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|SC-CapitalOne | app-platform-role | 40 | 0.80 | 0.80 | nan | 0.00 | 0.20 |
| T1 | ecs-task-exec-role | 200 | 1.00 | 0.20 | nan | 0.20 | 0.80 |
| pay_struct|PAYS-ecstaskexec | ecs-task-exec-role | 160 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|SC-AMBERSQUID | ecs-task-exec-role | 80 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|SC-AMBERSQUID | ecs-task-exec-role | 40 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| T1 | marketplace-lambda | 200 | 1.00 | 0.00 | nan | 0.00 | 1.00 |
| v5|CS-02 | marketplace-lambda | 144 | 1.00 | 0.00 | nan | 0.00 | 1.00 |
| v5|SC-SCARLETEEL | marketplace-lambda | 344 | 1.00 | 0.00 | nan | 0.00 | 1.00 |
| v7|A-COH-marketplace | marketplace-lambda | 40 | 1.00 | 0.00 | nan | 0.00 | 1.00 |
| T1 | secaudit-role | 200 | 1.00 | 1.00 | nan | 1.00 | 0.00 |
| pay_struct|PAYS-secaudit | secaudit-role | 160 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| T1 | service-role-autos | 200 | 1.00 | 0.29 | nan | 0.29 | 0.71 |
| v5|FL-01 | service-role-autos | 1200 | 0.99 | 0.00 | nan | 0.00 | 1.00 |
| v5|WR-PAYLOAD-1 | service-role-autos | 240 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|WR-SUBTLE-1 | service-role-autos | 320 | 0.80 | 0.00 | nan | 0.00 | 1.00 |
| v7|AX-PAYLOAD-1 | service-role-autos | 24 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|B-BURST-1 | service-role-autos | 80 | 0.70 | 0.40 | nan | 0.00 | 0.60 |
| v7|FL-01 | service-role-autos | 64 | 1.00 | 0.00 | nan | 0.00 | 1.00 |
| T1 | service-role-devop | 200 | 1.00 | 1.00 | nan | 1.00 | 0.00 |
| v7|B-RHYTHM-1 | service-role-devop | 80 | 0.70 | 0.30 | nan | 0.00 | 0.70 |
| v7|B-RHYTHM-PURE | service-role-devop | 80 | 0.90 | 0.90 | nan | 0.00 | 0.10 |
| T1 | service-role-ecs | 200 | 0.98 | 0.91 | nan | 0.89 | 0.09 |
| v7|SC-SCARLETEEL | service-role-ecs | 40 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| T1 | service-role-eks | 200 | 0.01 | 0.00 | nan | 0.00 | 1.00 |

- means: T1 Lb 0.514 (n=10), T1 Lc 0.899 (n=10), scenarios Lb 0.747 (n=38), scenarios Lc 0.970 (n=38)

## operating point, nominal 0.01: realised rate / crossing events per day (evaluation part)

| identity (eval events, days) | Lc | Lb | P | Lc per group act/tgt/val (per day) | Lb per group |
|---|---|---|---|---|---|
| admin-sso-role (75000, 4.3) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| analytics-lambda-role (4475, 20.3) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| apigw-logs-role (9, 1.0) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| app-platform-role (75000, 3.3) | 0.0036 / 81.5 | 0.0137 / 313.2 | -- | 53.5/28.0/24.0 | 0.0/313.2/313.2 |
| backend-codedeploy-role (31, 1.9) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| ec2-instance-role (9, 26.2) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| ecs-task-exec-role (13994, 17.2) | 0.0026 / 2.1 | 0.0000 / 0.0 | -- | 0.0/2.1/2.1 | 0.0/0.0/0.0 |
| logproc-lambda-role (1530, 9.7) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| marketplace-lambda-role (9917, 7.4) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| marketplace-resolve-role-1 (9, 1.0) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| marketplace-resolve-role-t (31, 12.0) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| monitoring-role-rds (23, 54.0) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| secaudit-admin (781, 25.9) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| secaudit-role (1044, 2.2) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| secaudit-role-b (1645, 0.0) | -- | 0.0030 / 1505.2 | -- | -- | 1505.2/0.0/0.0 |
| service-role-autoscaling (1401, 16.7) | 0.0014 / 0.1 | 0.0000 / 0.0 | -- | 0.1/0.1/0.0 | 0.0/0.0/0.0 |
| service-role-devopsguru (1236, 17.1) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| service-role-ecs (75000, 7.4) | 0.0013 / 13.1 | 0.0000 / 0.0 | -- | 5.1/0.5/7.4 | 0.0/0.0/0.0 |
| service-role-eks (3025, 0.2) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| service-role-elb (53, 34.0) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| service-role-rds (4, 0.0) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| service-role-sso (15, 0.2) | -- | 0.0000 / 0.0 | -- | -- | 0.0/0.0/0.0 |
| within 2x nominal (continuous-stream identities) | 10/10 | 10/10 | 0/10 | | |

## incidents in the evaluation part, nominal 0.01: fixed 1h / two-means / q99 ; attribution of fixed-1h incidents (any 1h / same service 1h / same service learned lag) ; exposure

| identity | Lc incidents | Lc attributed | Lb incidents | Lb attributed | exposure any/svc/learned |
|---|---|---|---|---|---|
| admin-sso-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.05/0.00/0.00 |
| analytics-lambda-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.04/0.00/0.00 |
| apigw-logs-role | -- | -- | 0/0/0 | 0: 0/0/0 | 1.00/0.00/0.00 |
| app-platform-role | 1/226/205 | 1: 0/0/0 | 1/474/473 | 1: 0/0/0 | 0.06/0.00/0.01 |
| backend-codedeploy-role | -- | -- | 0/0/0 | 0: 0/0/0 | 1.00/0.23/0.61 |
| ec2-instance-role | -- | -- | 0/0/0 | 0: 0/0/0 | 1.00/0.78/0.78 |
| ecs-task-exec-role | 2/2/2 | 2: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.00/0.00/0.00 |
| logproc-lambda-role | -- | -- | 0/0/0 | 0: 0/0/0 | 0.02/0.00/0.00 |
| marketplace-lambda-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.03/0.00/0.00 |
| marketplace-resolve-role-1 | -- | -- | 0/0/0 | 0: 0/0/0 | 1.00/0.00/0.00 |
| marketplace-resolve-role-t | -- | -- | 0/0/0 | 0: 0/0/0 | 0.81/0.00/0.00 |
| monitoring-role-rds | -- | -- | 0/0/0 | 0: 0/0/0 | 0.22/0.00/0.22 |
| secaudit-admin | -- | -- | 0/0/0 | 0: 0/0/0 | 0.52/0.50/0.50 |
| secaudit-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.00/0.00/0.00 |
| secaudit-role-b | -- | -- | 1/1/1 | 1: 0/0/0 | 0.00/0.00/0.00 |
| service-role-autoscaling | 1/1/1 | 1: 1/0/0 | 0/0/0 | 0: 0/0/0 | 0.13/0.02/0.04 |
| service-role-devopsguru | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.00/0.00/0.00 |
| service-role-ecs | 18/68/27 | 18: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.01/0.00/0.00 |
| service-role-eks | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.81/0.01/0.01 |
| service-role-elb | -- | -- | 0/0/0 | 0: 0/0/0 | 0.00/0.00/0.00 |
| service-role-rds | -- | -- | 0/0/0 | 0: 0/0/0 | 1.00/1.00/1.00 |
| service-role-sso | -- | -- | 0/0/0 | 0: 0/0/0 | 0.93/0.93/0.93 |

## attack event detection, nominal 0.01

| scenario | victim | n | Lc | Lb | P | Lb target group | no group fires (Lb) |
|---|---|---|---|---|---|---|---|
| T1 | admin-sso-role | 200 | 1.00 | 0.17 | nan | 0.17 | 0.83 |
| pay_struct|PAYS-admin | admin-sso-role | 160 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|FL-03 | admin-sso-role | 1200 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|SC-LUCR3-Full | admin-sso-role | 472 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|FL-03 | admin-sso-role | 64 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|SC-LUCR3-Full | admin-sso-role | 40 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| T1 | analytics-lambda-r | 200 | 1.00 | 1.00 | nan | 1.00 | 0.00 |
| pay_struct|PAYS-analytics | analytics-lambda-r | 160 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|CS-01 | analytics-lambda-r | 264 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|FL-04 | analytics-lambda-r | 232 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|SC-Codecov-Lambda | analytics-lambda-r | 128 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|SC-LLMjacking | analytics-lambda-r | 864 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|A-COH-analytics | analytics-lambda-r | 40 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|FL-04 | analytics-lambda-r | 64 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|SC-Codecov-Lambda | analytics-lambda-r | 40 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|SC-LLMjacking | analytics-lambda-r | 40 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| T1 | app-platform-role | 200 | 1.00 | 0.65 | nan | 0.38 | 0.35 |
| v5|FL-05 | app-platform-role | 1200 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|SC-CapitalOne | app-platform-role | 1744 | 0.98 | 0.98 | nan | 0.00 | 0.02 |
| v5|WR-PAYLOAD-2 | app-platform-role | 320 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|WR-RATE-1 | app-platform-role | 648 | 0.99 | 0.00 | nan | 0.00 | 1.00 |
| v7|A-COH-app-platform | app-platform-role | 40 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|AX-PAYLOAD-2 | app-platform-role | 24 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|FL-05 | app-platform-role | 64 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|SC-CapitalOne | app-platform-role | 40 | 0.80 | 0.80 | nan | 0.00 | 0.20 |
| T1 | ecs-task-exec-role | 200 | 1.00 | 0.90 | nan | 0.90 | 0.10 |
| pay_struct|PAYS-ecstaskexec | ecs-task-exec-role | 160 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|SC-AMBERSQUID | ecs-task-exec-role | 80 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|SC-AMBERSQUID | ecs-task-exec-role | 40 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| T1 | marketplace-lambda | 200 | 1.00 | 0.00 | nan | 0.00 | 1.00 |
| v5|CS-02 | marketplace-lambda | 144 | 1.00 | 0.00 | nan | 0.00 | 1.00 |
| v5|SC-SCARLETEEL | marketplace-lambda | 344 | 1.00 | 0.00 | nan | 0.00 | 1.00 |
| v7|A-COH-marketplace | marketplace-lambda | 40 | 1.00 | 0.00 | nan | 0.00 | 1.00 |
| T1 | secaudit-role | 200 | 1.00 | 1.00 | nan | 1.00 | 0.00 |
| pay_struct|PAYS-secaudit | secaudit-role | 160 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| T1 | service-role-autos | 200 | 1.00 | 0.29 | nan | 0.29 | 0.71 |
| v5|FL-01 | service-role-autos | 1200 | 0.99 | 0.99 | nan | 0.00 | 0.01 |
| v5|WR-PAYLOAD-1 | service-role-autos | 240 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|WR-SUBTLE-1 | service-role-autos | 320 | 0.80 | 0.40 | nan | 0.00 | 0.60 |
| v7|AX-PAYLOAD-1 | service-role-autos | 24 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v7|B-BURST-1 | service-role-autos | 80 | 0.70 | 0.60 | nan | 0.00 | 0.40 |
| v7|FL-01 | service-role-autos | 64 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| T1 | service-role-devop | 200 | 1.00 | 1.00 | nan | 1.00 | 0.00 |
| v7|B-RHYTHM-1 | service-role-devop | 80 | 0.70 | 0.30 | nan | 0.00 | 0.70 |
| v7|B-RHYTHM-PURE | service-role-devop | 80 | 0.90 | 0.90 | nan | 0.00 | 0.10 |
| T1 | service-role-ecs | 200 | 1.00 | 0.91 | nan | 0.89 | 0.09 |
| v7|SC-SCARLETEEL | service-role-ecs | 40 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| T1 | service-role-eks | 200 | 0.01 | 0.00 | nan | 0.00 | 1.00 |

- means: T1 Lb 0.592 (n=10), T1 Lc 0.901 (n=10), scenarios Lb 0.841 (n=38), scenarios Lc 0.970 (n=38)