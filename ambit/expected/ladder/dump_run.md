M6 lag samples {'n_lag_samples': 28, 'lag_q50': 433.5, 'lag_q95': 16544.64999999999}

## M3 readiness (events since the last boundary crossing at the end of training / needed) and M5 gap

| identity | train events (days) | ready@0.1% act/tgt/val | ready@1% act/tgt/val | fixed 14d rule | slots >=100 obs: total(open) A/E/T/V | W two-means / q99 (s) |
|---|---|---|---|---|---|---|
| admin-sso-role | 155473 (183) | Y/Y/Y | Y/Y/Y | Y | A:1(0) E:3(0) T:6(0) V:16(1) | 49 / 300 |
| analytics-lambda-role | 39816 (262) | Y/Y/Y | Y/Y/Y | Y | A:1(0) E:2(0) T:8(0) V:4(1) | 49 / 5290 |
| app-platform-role | 4817372 (238) | Y/Y/Y | Y/Y/Y | Y | A:1(0) E:104(0) T:134(0) V:112(3) | 16 / 284 |
| ecs-task-exec-role | 22402 (229) | Y/Y/Y | Y/Y/Y | Y | A:1(0) E:4(0) T:11(1) V:13(4) | 37 / 2462 |
| marketplace-lambda-role | 146 (86) | n/n/n | n/n/n | n | A:1(1) E:0(0) T:0(0) V:0(0) | 624 / 1885586 |
| secaudit-role | 22004 (46) | Y/Y/Y | Y/Y/Y | Y | A:1(0) E:2(0) T:5(0) V:14(0) | 158 / 300 |
| service-role-autoscaling | 56795 (213) | Y/Y/Y | Y/Y/Y | Y | A:1(0) E:6(0) T:10(1) V:35(6) | 323 / 2418 |
| service-role-devopsguru | 16279 (227) | Y/Y/Y | Y/Y/Y | Y | A:1(0) E:2(0) T:2(0) V:4(0) | 60 / 3606 |
| service-role-ecs | 2635200 (268) | Y/Y/Y | Y/Y/Y | Y | A:1(0) E:22(6) T:44(15) V:57(36) | 5 / 40 |
| service-role-eks | 187 (0) | n/n/n | n/n/n | n | A:1(1) E:0(0) T:0(0) V:0(0) | 26 / 899 |

## operating point, nominal 0.001: realised rate / crossing events per day (evaluation part)

| identity (eval events, days) | Lc | Lb | P | Lc per group act/tgt/val (per day) | Lb per group |
|---|---|---|---|---|---|
| admin-sso-role (75000, 4.3) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| analytics-lambda-role (4475, 20.3) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| app-platform-role (75000, 3.3) | 0.0000 / 0.0 | 0.0011 / 24.0 | -- | 0.0/0.0/0.0 | 0.0/24.0/24.0 |
| ecs-task-exec-role (13994, 17.2) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| marketplace-lambda-role (9917, 7.4) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| secaudit-role (1044, 2.2) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| service-role-autoscaling (1401, 16.7) | 0.0007 / 0.1 | 0.0000 / 0.0 | -- | 0.0/0.0/0.1 | 0.0/0.0/0.0 |
| service-role-devopsguru (1236, 17.1) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| service-role-ecs (75000, 7.4) | 0.0003 / 3.1 | 0.0000 / 0.0 | -- | 0.0/1.3/1.9 | 0.0/0.0/0.0 |
| service-role-eks (3025, 0.2) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| within 2x nominal (continuous-stream identities) | 10/10 | 10/10 | 0/10 | | |

## incidents in the evaluation part, nominal 0.001: fixed 1h / two-means / q99 ; attribution of fixed-1h incidents (any 1h / same service 1h / same service learned lag) ; exposure

| identity | Lc incidents | Lc attributed | Lb incidents | Lb attributed | exposure any/svc/learned |
|---|---|---|---|---|---|
| admin-sso-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.05/0.00/0.00 |
| analytics-lambda-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.04/0.00/0.00 |
| app-platform-role | 0/0/0 | 0: 0/0/0 | 32/79/79 | 32: 1/0/0 | 0.06/0.00/0.01 |
| ecs-task-exec-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.00/0.00/0.00 |
| marketplace-lambda-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.03/0.00/0.00 |
| secaudit-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.00/0.00/0.00 |
| service-role-autoscaling | 1/1/1 | 1: 1/0/0 | 0/0/0 | 0: 0/0/0 | 0.13/0.02/0.04 |
| service-role-devopsguru | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.00/0.00/0.00 |
| service-role-ecs | 6/17/8 | 6: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.01/0.00/0.00 |
| service-role-eks | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.81/0.01/0.01 |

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
| T1 | app-platform-role | 200 | 0.65 | 0.65 | nan | 0.38 | 0.35 |
| v5|FL-05 | app-platform-role | 1200 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|SC-CapitalOne | app-platform-role | 1744 | 0.97 | 0.98 | nan | 0.00 | 0.02 |
| v5|WR-PAYLOAD-2 | app-platform-role | 320 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|WR-RATE-1 | app-platform-role | 648 | 0.00 | 0.00 | nan | 0.00 | 1.00 |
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
| v7|B-BURST-1 | service-role-autos | 80 | 0.60 | 0.40 | nan | 0.00 | 0.60 |
| v7|FL-01 | service-role-autos | 64 | 1.00 | 0.00 | nan | 0.00 | 1.00 |
| T1 | service-role-devop | 200 | 1.00 | 1.00 | nan | 1.00 | 0.00 |
| v7|B-RHYTHM-1 | service-role-devop | 80 | 0.50 | 0.30 | nan | 0.00 | 0.70 |
| v7|B-RHYTHM-PURE | service-role-devop | 80 | 0.90 | 0.90 | nan | 0.00 | 0.10 |
| T1 | service-role-ecs | 200 | 1.00 | 0.91 | nan | 0.89 | 0.09 |
| v7|SC-SCARLETEEL | service-role-ecs | 40 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| T1 | service-role-eks | 200 | 0.01 | 0.00 | nan | 0.00 | 1.00 |

- means: T1 Lb 0.514 (n=10), T1 Lc 0.866 (n=10), scenarios Lb 0.747 (n=38), scenarios Lc 0.936 (n=38)

## operating point, nominal 0.01: realised rate / crossing events per day (evaluation part)

| identity (eval events, days) | Lc | Lb | P | Lc per group act/tgt/val (per day) | Lb per group |
|---|---|---|---|---|---|
| admin-sso-role (75000, 4.3) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| analytics-lambda-role (4475, 20.3) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| app-platform-role (75000, 3.3) | 0.0011 / 24.0 | 0.0137 / 313.2 | -- | 0.0/24.0/24.0 | 0.0/313.2/313.2 |
| ecs-task-exec-role (13994, 17.2) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| marketplace-lambda-role (9917, 7.4) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| secaudit-role (1044, 2.2) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| service-role-autoscaling (1401, 16.7) | 0.0007 / 0.1 | 0.0000 / 0.0 | -- | 0.0/0.0/0.1 | 0.0/0.0/0.0 |
| service-role-devopsguru (1236, 17.1) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| service-role-ecs (75000, 7.4) | 0.0003 / 3.1 | 0.0000 / 0.0 | -- | 0.0/1.3/1.9 | 0.0/0.0/0.0 |
| service-role-eks (3025, 0.2) | 0.0000 / 0.0 | 0.0000 / 0.0 | -- | 0.0/0.0/0.0 | 0.0/0.0/0.0 |
| within 2x nominal (continuous-stream identities) | 10/10 | 10/10 | 0/10 | | |

## incidents in the evaluation part, nominal 0.01: fixed 1h / two-means / q99 ; attribution of fixed-1h incidents (any 1h / same service 1h / same service learned lag) ; exposure

| identity | Lc incidents | Lc attributed | Lb incidents | Lb attributed | exposure any/svc/learned |
|---|---|---|---|---|---|
| admin-sso-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.05/0.00/0.00 |
| analytics-lambda-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.04/0.00/0.00 |
| app-platform-role | 32/79/79 | 32: 1/0/0 | 1/474/473 | 1: 0/0/0 | 0.06/0.00/0.01 |
| ecs-task-exec-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.00/0.00/0.00 |
| marketplace-lambda-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.03/0.00/0.00 |
| secaudit-role | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.00/0.00/0.00 |
| service-role-autoscaling | 1/1/1 | 1: 1/0/0 | 0/0/0 | 0: 0/0/0 | 0.13/0.02/0.04 |
| service-role-devopsguru | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.00/0.00/0.00 |
| service-role-ecs | 6/17/8 | 6: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.01/0.00/0.00 |
| service-role-eks | 0/0/0 | 0: 0/0/0 | 0/0/0 | 0: 0/0/0 | 0.81/0.01/0.01 |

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
| T1 | app-platform-role | 200 | 0.65 | 0.65 | nan | 0.38 | 0.35 |
| v5|FL-05 | app-platform-role | 1200 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|SC-CapitalOne | app-platform-role | 1744 | 0.98 | 0.98 | nan | 0.00 | 0.02 |
| v5|WR-PAYLOAD-2 | app-platform-role | 320 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| v5|WR-RATE-1 | app-platform-role | 648 | 0.00 | 0.00 | nan | 0.00 | 1.00 |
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
| v7|B-BURST-1 | service-role-autos | 80 | 0.60 | 0.60 | nan | 0.00 | 0.40 |
| v7|FL-01 | service-role-autos | 64 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| T1 | service-role-devop | 200 | 1.00 | 1.00 | nan | 1.00 | 0.00 |
| v7|B-RHYTHM-1 | service-role-devop | 80 | 0.50 | 0.30 | nan | 0.00 | 0.70 |
| v7|B-RHYTHM-PURE | service-role-devop | 80 | 0.90 | 0.90 | nan | 0.00 | 0.10 |
| T1 | service-role-ecs | 200 | 1.00 | 0.91 | nan | 0.89 | 0.09 |
| v7|SC-SCARLETEEL | service-role-ecs | 40 | 1.00 | 1.00 | nan | 0.00 | 0.00 |
| T1 | service-role-eks | 200 | 0.01 | 0.00 | nan | 0.00 | 1.00 |

- means: T1 Lb 0.592 (n=10), T1 Lc 0.866 (n=10), scenarios Lb 0.841 (n=38), scenarios Lc 0.936 (n=38)