## budget 0.143 alert events per identity-day

| identity (cal days, eval days) | TPP-3S: eval alerts/day (budget broken) | DeepCASE: eval alerts/day (budget broken) | AIRTAG: eval alerts/day (budget broken) | Ours: eval alerts/day (budget broken) |
|---|---|---|---|---|
| admin-sso-role (23.6, 4.3) | 0.42 (4/5) | 0.00 (0/5) | 0.00 (0/5) | 0.00 (0/1) |
| analytics-lambda-role (23.1, 20.3) | 0.08 (0/5) | 0.05 (0/5) | 44.43 (5/5) | 0.00 (0/1) |
| app-platform-role (3.3, 3.3) | 0.00 (0/5) | 0.49 (2/5) | 0.00 (0/5) | 0.00 (0/1) |
| ecs-task-exec-role (17.1, 17.2) | 3.45 (5/5) | 0.17 (1/5) | 0.12 (0/5) | 0.00 (0/1) |
| marketplace-lambda-role (7.6, 7.4) | 0.22 (2/5) | 0.00 (0/5) | 0.00 (0/5) | 0.00 (0/1) |
| secaudit-role (2.2, 2.2) | 0.00 (0/5) | 1.10 (3/5) | 0.00 (0/5) | 0.00 (0/1) |
| service-role-autoscaling (16.7, 16.7) | 0.33 (4/5) | 0.39 (2/5) | 0.12 (0/5) | 0.06 (0/1) |
| service-role-devopsguru (17.1, 17.1) | 0.36 (4/5) | 0.47 (2/5) | 0.00 (0/5) | 0.00 (0/1) |
| service-role-ecs (7.3, 7.4) | 0.16 (0/5) | 0.22 (2/5) | 0.49 (3/5) | 0.00 (0/1) |
| service-role-eks (0.2, 0.2) | 1.80 (0/5) | 0.90 (0/5) | 26.97 (5/5) | 0.00 (0/1) |
| budget broken (identity x seed) | 19/50 | 12/50 | 13/50 | 0/10 |

| scenario | victim | in-vocab | TPP-3S | DeepCASE | AIRTAG | Ours |
|---|---|---|---|---|---|---|
| v5:WR-PAYLOAD-2 | app-platform-rol | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| v5:WR-RATE-1 | app-platform-rol | 1.00 | 0.00 | 0.01 | 0.00 | 0.00 |
| v5:WR-PAYLOAD-1 | service-role-aut | 1.00 | 0.32 | 0.15 | 1.00 | 1.00 |
| v5:WR-SUBTLE-1 | service-role-aut | 1.00 | 0.47 | 0.80 | 0.88 | 0.80 |
| v5:FL-01 | service-role-aut | 0.99 | 0.15 | 0.67 | 1.00 | 0.99 |
| v5:SC-CapitalOne | app-platform-rol | 0.17 | 0.00 | 0.01 | 0.00 | 0.97 |
| v5:FL-03 | admin-sso-role | 0.00 | 0.00 | 0.22 | 1.00 | 1.00 |
| v5:SC-LUCR3-Full | admin-sso-role | 0.00 | 0.00 | 0.97 | 1.00 | 1.00 |
| v5:CS-01 | analytics-lambda | 0.00 | 0.47 | 1.00 | 1.00 | 1.00 |
| v5:FL-04 | analytics-lambda | 0.00 | 0.53 | 1.00 | 1.00 | 1.00 |
| v5:SC-Codecov-Lambda | analytics-lambda | 0.00 | 0.79 | 0.89 | 1.00 | 1.00 |
| v5:SC-LLMjacking | analytics-lambda | 0.00 | 0.05 | 1.00 | 1.00 | 1.00 |
| v5:FL-05 | app-platform-rol | 0.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| v5:SC-AMBERSQUID | ecs-task-exec-ro | 0.00 | 0.63 | 1.00 | 1.00 | 1.00 |
| v5:CS-02 | marketplace-lamb | 0.00 | 0.00 | 0.58 | 1.00 | 1.00 |
| v5:SC-SCARLETEEL | marketplace-lamb | 0.00 | 0.00 | 0.70 | 1.00 | 1.00 |
| v7:AX-PAYLOAD-2 | app-platform-rol | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| v7:AX-PAYLOAD-1 | service-role-aut | 1.00 | 0.53 | 0.78 | 1.00 | 1.00 |
| v7:B-BURST-1 | service-role-aut | 1.00 | 0.40 | 0.84 | 0.58 | 0.60 |
| v7:FL-01 | service-role-aut | 1.00 | 0.55 | 0.78 | 1.00 | 1.00 |
| v7:B-RHYTHM-1 | service-role-dev | 1.00 | 0.88 | 0.56 | 0.90 | 0.50 |
| v7:B-RHYTHM-PURE | service-role-dev | 1.00 | 0.74 | 0.62 | 0.90 | 0.90 |
| v7:SC-CapitalOne | app-platform-rol | 0.20 | 0.00 | 0.00 | 0.00 | 0.80 |
| v7:FL-03 | admin-sso-role | 0.00 | 0.00 | 0.56 | 1.00 | 1.00 |
| v7:SC-LUCR3-Full | admin-sso-role | 0.00 | 0.00 | 0.80 | 1.00 | 1.00 |
| v7:A-COH-analytics | analytics-lambda | 0.00 | 0.97 | 1.00 | 1.00 | 1.00 |
| v7:FL-04 | analytics-lambda | 0.00 | 0.93 | 1.00 | 1.00 | 1.00 |
| v7:SC-Codecov-Lambda | analytics-lambda | 0.00 | 1.00 | 0.89 | 1.00 | 1.00 |
| v7:SC-LLMjacking | analytics-lambda | 0.00 | 0.99 | 1.00 | 1.00 | 1.00 |
| v7:A-COH-app-platform | app-platform-rol | 0.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| v7:FL-05 | app-platform-rol | 0.00 | 0.01 | 0.00 | 0.00 | 1.00 |
| v7:SC-AMBERSQUID | ecs-task-exec-ro | 0.00 | 0.55 | 1.00 | 1.00 | 1.00 |
| v7:A-COH-marketplace | marketplace-lamb | 0.00 | 0.00 | 0.74 | 1.00 | 1.00 |
| v7:SC-SCARLETEEL | service-role-ecs | 0.00 | 0.00 | 0.24 | 1.00 | 1.00 |
| pay_struct:PAYS-admin | admin-sso-role | 1.00 | 0.00 | 0.00 | 0.05 | 1.00 |
| pay_struct:PAYS-analytics | analytics-lambda | 1.00 | 0.12 | 0.00 | 0.00 | 1.00 |
| pay_struct:PAYS-ecstaskexec | ecs-task-exec-ro | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| pay_struct:PAYS-secaudit | secaudit-role | 1.00 | 0.00 | 0.50 | 0.00 | 1.00 |

- mean over within-range (n=15): TPP-3S 0.278, DeepCASE 0.381, AIRTAG 0.487, Ours 0.853
- mean over out-of-range (n=23): TPP-3S 0.301, DeepCASE 0.634, AIRTAG 0.783, Ours 0.990
- mean over all (n=38): TPP-3S 0.292, DeepCASE 0.534, AIRTAG 0.666, Ours 0.936

## budget 1.000 alert events per identity-day

| identity (cal days, eval days) | TPP-3S: eval alerts/day (budget broken) | DeepCASE: eval alerts/day (budget broken) | AIRTAG: eval alerts/day (budget broken) | Ours: eval alerts/day (budget broken) |
|---|---|---|---|---|
| admin-sso-role (23.6, 4.3) | 5.59 (5/5) | 0.00 (0/5) | 0.00 (0/5) | 0.00 (0/1) |
| analytics-lambda-role (23.1, 20.3) | 1.08 (0/5) | 0.22 (0/5) | 44.43 (5/5) | 0.00 (0/1) |
| app-platform-role (3.3, 3.3) | 0.18 (0/5) | 1.64 (1/5) | 0.00 (0/5) | 0.00 (0/1) |
| ecs-task-exec-role (17.1, 17.2) | 6.24 (5/5) | 1.25 (0/5) | 0.12 (0/5) | 0.00 (0/1) |
| marketplace-lambda-role (7.6, 7.4) | 1.83 (2/5) | 0.62 (0/5) | 0.00 (0/5) | 0.00 (0/1) |
| secaudit-role (2.2, 2.2) | 45.18 (5/5) | 1.10 (0/5) | 0.00 (0/5) | 0.00 (0/1) |
| service-role-autoscaling (16.7, 16.7) | 1.15 (0/5) | 0.96 (0/5) | 0.12 (0/5) | 0.06 (0/1) |
| service-role-devopsguru (17.1, 17.1) | 3.41 (4/5) | 1.78 (1/5) | 0.00 (0/5) | 0.00 (0/1) |
| service-role-ecs (7.3, 7.4) | 1.05 (0/5) | 0.51 (0/5) | 1.73 (2/5) | 0.00 (0/1) |
| service-role-eks (0.2, 0.2) | 1.80 (0/5) | 0.90 (0/5) | 26.97 (5/5) | 0.00 (0/1) |
| budget broken (identity x seed) | 21/50 | 2/50 | 12/50 | 0/10 |

| scenario | victim | in-vocab | TPP-3S | DeepCASE | AIRTAG | Ours |
|---|---|---|---|---|---|---|
| v5:WR-PAYLOAD-2 | app-platform-rol | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| v5:WR-RATE-1 | app-platform-rol | 1.00 | 0.00 | 0.12 | 0.00 | 0.00 |
| v5:WR-PAYLOAD-1 | service-role-aut | 1.00 | 0.37 | 0.82 | 1.00 | 1.00 |
| v5:WR-SUBTLE-1 | service-role-aut | 1.00 | 0.66 | 0.99 | 0.88 | 0.80 |
| v5:FL-01 | service-role-aut | 0.99 | 0.32 | 0.99 | 1.00 | 0.99 |
| v5:SC-CapitalOne | app-platform-rol | 0.17 | 0.00 | 0.02 | 0.00 | 0.97 |
| v5:FL-03 | admin-sso-role | 0.00 | 0.00 | 0.22 | 1.00 | 1.00 |
| v5:SC-LUCR3-Full | admin-sso-role | 0.00 | 0.00 | 0.97 | 1.00 | 1.00 |
| v5:CS-01 | analytics-lambda | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| v5:FL-04 | analytics-lambda | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| v5:SC-Codecov-Lambda | analytics-lambda | 0.00 | 1.00 | 0.90 | 1.00 | 1.00 |
| v5:SC-LLMjacking | analytics-lambda | 0.00 | 0.37 | 1.00 | 1.00 | 1.00 |
| v5:FL-05 | app-platform-rol | 0.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| v5:SC-AMBERSQUID | ecs-task-exec-ro | 0.00 | 0.68 | 1.00 | 1.00 | 1.00 |
| v5:CS-02 | marketplace-lamb | 0.00 | 0.02 | 0.80 | 1.00 | 1.00 |
| v5:SC-SCARLETEEL | marketplace-lamb | 0.00 | 0.02 | 0.78 | 1.00 | 1.00 |
| v7:AX-PAYLOAD-2 | app-platform-rol | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| v7:AX-PAYLOAD-1 | service-role-aut | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 |
| v7:B-BURST-1 | service-role-aut | 1.00 | 0.50 | 1.00 | 0.58 | 0.60 |
| v7:FL-01 | service-role-aut | 1.00 | 0.82 | 0.99 | 1.00 | 1.00 |
| v7:B-RHYTHM-1 | service-role-dev | 1.00 | 0.89 | 0.58 | 0.90 | 0.50 |
| v7:B-RHYTHM-PURE | service-role-dev | 1.00 | 0.80 | 0.62 | 0.90 | 0.90 |
| v7:SC-CapitalOne | app-platform-rol | 0.20 | 0.01 | 0.01 | 0.00 | 0.80 |
| v7:FL-03 | admin-sso-role | 0.00 | 0.00 | 0.56 | 1.00 | 1.00 |
| v7:SC-LUCR3-Full | admin-sso-role | 0.00 | 0.00 | 0.80 | 1.00 | 1.00 |
| v7:A-COH-analytics | analytics-lambda | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| v7:FL-04 | analytics-lambda | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| v7:SC-Codecov-Lambda | analytics-lambda | 0.00 | 1.00 | 0.89 | 1.00 | 1.00 |
| v7:SC-LLMjacking | analytics-lambda | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| v7:A-COH-app-platform | app-platform-rol | 0.00 | 0.03 | 0.00 | 0.00 | 1.00 |
| v7:FL-05 | app-platform-rol | 0.00 | 0.02 | 0.00 | 0.00 | 1.00 |
| v7:SC-AMBERSQUID | ecs-task-exec-ro | 0.00 | 0.57 | 1.00 | 1.00 | 1.00 |
| v7:A-COH-marketplace | marketplace-lamb | 0.00 | 0.03 | 0.82 | 1.00 | 1.00 |
| v7:SC-SCARLETEEL | service-role-ecs | 0.00 | 0.01 | 0.33 | 1.00 | 1.00 |
| pay_struct:PAYS-admin | admin-sso-role | 1.00 | 0.00 | 0.00 | 0.05 | 1.00 |
| pay_struct:PAYS-analytics | analytics-lambda | 1.00 | 0.27 | 0.01 | 0.00 | 1.00 |
| pay_struct:PAYS-ecstaskexec | ecs-task-exec-ro | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| pay_struct:PAYS-secaudit | secaudit-role | 1.00 | 0.64 | 0.50 | 0.00 | 1.00 |

- mean over within-range (n=15): TPP-3S 0.397, DeepCASE 0.509, AIRTAG 0.487, Ours 0.853
- mean over out-of-range (n=23): TPP-3S 0.381, DeepCASE 0.656, AIRTAG 0.783, Ours 0.990
- mean over all (n=38): TPP-3S 0.387, DeepCASE 0.598, AIRTAG 0.666, Ours 0.936

## budget 10.000 alert events per identity-day

| identity (cal days, eval days) | TPP-3S: eval alerts/day (budget broken) | DeepCASE: eval alerts/day (budget broken) | AIRTAG: eval alerts/day (budget broken) | Ours: eval alerts/day (budget broken) |
|---|---|---|---|---|
| admin-sso-role (23.6, 4.3) | 10.39 (1/5) | 0.00 (0/5) | 19.81 (0/5) | 0.00 (0/1) |
| analytics-lambda-role (23.1, 20.3) | 11.79 (0/5) | 12.06 (0/5) | 53.40 (5/5) | 0.00 (0/1) |
| app-platform-role (3.3, 3.3) | 8.94 (0/5) | 11.01 (0/5) | 1.52 (0/5) | 0.00 (0/1) |
| ecs-task-exec-role (17.1, 17.2) | 8.41 (0/5) | 11.29 (0/5) | 0.12 (0/5) | 0.00 (0/1) |
| marketplace-lambda-role (7.6, 7.4) | 7.78 (0/5) | 2.29 (0/5) | 0.00 (0/5) | 0.00 (0/1) |
| secaudit-role (2.2, 2.2) | 47.02 (5/5) | 1.10 (0/5) | 0.00 (0/5) | 0.00 (0/1) |
| service-role-autoscaling (16.7, 16.7) | 9.56 (0/5) | 0.97 (0/5) | 0.12 (0/5) | 0.06 (0/1) |
| service-role-devopsguru (17.1, 17.1) | 12.65 (0/5) | 18.00 (2/5) | 0.00 (0/5) | 0.00 (0/1) |
| service-role-ecs (7.3, 7.4) | 10.39 (0/5) | 2.94 (0/5) | 6.13 (0/5) | 3.10 (0/1) |
| service-role-eks (0.2, 0.2) | 8.09 (0/5) | 6.29 (0/5) | 26.97 (5/5) | 0.00 (0/1) |
| budget broken (identity x seed) | 6/50 | 2/50 | 10/50 | 0/10 |

| scenario | victim | in-vocab | TPP-3S | DeepCASE | AIRTAG | Ours |
|---|---|---|---|---|---|---|
| v5:WR-PAYLOAD-2 | app-platform-rol | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| v5:WR-RATE-1 | app-platform-rol | 1.00 | 0.00 | 0.45 | 0.00 | 0.00 |
| v5:WR-PAYLOAD-1 | service-role-aut | 1.00 | 0.75 | 0.83 | 1.00 | 1.00 |
| v5:WR-SUBTLE-1 | service-role-aut | 1.00 | 0.88 | 0.99 | 0.88 | 0.80 |
| v5:FL-01 | service-role-aut | 0.99 | 0.98 | 0.99 | 1.00 | 0.99 |
| v5:SC-CapitalOne | app-platform-rol | 0.17 | 0.00 | 0.04 | 0.00 | 0.97 |
| v5:FL-03 | admin-sso-role | 0.00 | 0.80 | 0.22 | 1.00 | 1.00 |
| v5:SC-LUCR3-Full | admin-sso-role | 0.00 | 0.91 | 0.97 | 1.00 | 1.00 |
| v5:CS-01 | analytics-lambda | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| v5:FL-04 | analytics-lambda | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| v5:SC-Codecov-Lambda | analytics-lambda | 0.00 | 1.00 | 0.98 | 1.00 | 1.00 |
| v5:SC-LLMjacking | analytics-lambda | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| v5:FL-05 | app-platform-rol | 0.00 | 0.00 | 0.03 | 0.00 | 1.00 |
| v5:SC-AMBERSQUID | ecs-task-exec-ro | 0.00 | 0.69 | 1.00 | 1.00 | 1.00 |
| v5:CS-02 | marketplace-lamb | 0.00 | 0.06 | 0.83 | 1.00 | 1.00 |
| v5:SC-SCARLETEEL | marketplace-lamb | 0.00 | 0.05 | 0.81 | 1.00 | 1.00 |
| v7:AX-PAYLOAD-2 | app-platform-rol | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| v7:AX-PAYLOAD-1 | service-role-aut | 1.00 | 0.92 | 1.00 | 1.00 | 1.00 |
| v7:B-BURST-1 | service-role-aut | 1.00 | 0.78 | 1.00 | 0.58 | 0.60 |
| v7:FL-01 | service-role-aut | 1.00 | 1.00 | 0.99 | 1.00 | 1.00 |
| v7:B-RHYTHM-1 | service-role-dev | 1.00 | 0.96 | 0.77 | 0.90 | 0.50 |
| v7:B-RHYTHM-PURE | service-role-dev | 1.00 | 0.83 | 0.82 | 0.90 | 0.90 |
| v7:SC-CapitalOne | app-platform-rol | 0.20 | 0.14 | 0.16 | 0.00 | 0.80 |
| v7:FL-03 | admin-sso-role | 0.00 | 1.00 | 0.56 | 1.00 | 1.00 |
| v7:SC-LUCR3-Full | admin-sso-role | 0.00 | 1.00 | 0.80 | 1.00 | 1.00 |
| v7:A-COH-analytics | analytics-lambda | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| v7:FL-04 | analytics-lambda | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| v7:SC-Codecov-Lambda | analytics-lambda | 0.00 | 1.00 | 0.98 | 1.00 | 1.00 |
| v7:SC-LLMjacking | analytics-lambda | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| v7:A-COH-app-platform | app-platform-rol | 0.00 | 0.20 | 0.17 | 0.00 | 1.00 |
| v7:FL-05 | app-platform-rol | 0.00 | 0.10 | 0.06 | 0.00 | 1.00 |
| v7:SC-AMBERSQUID | ecs-task-exec-ro | 0.00 | 0.59 | 1.00 | 1.00 | 1.00 |
| v7:A-COH-marketplace | marketplace-lamb | 0.00 | 0.07 | 0.82 | 1.00 | 1.00 |
| v7:SC-SCARLETEEL | service-role-ecs | 0.00 | 0.56 | 0.49 | 1.00 | 1.00 |
| pay_struct:PAYS-admin | admin-sso-role | 1.00 | 0.12 | 0.00 | 0.12 | 1.00 |
| pay_struct:PAYS-analytics | analytics-lambda | 1.00 | 0.41 | 0.17 | 0.00 | 1.00 |
| pay_struct:PAYS-ecstaskexec | ecs-task-exec-ro | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| pay_struct:PAYS-secaudit | secaudit-role | 1.00 | 0.64 | 0.50 | 0.00 | 1.00 |

- mean over within-range (n=15): TPP-3S 0.551, DeepCASE 0.567, AIRTAG 0.492, Ours 0.853
- mean over out-of-range (n=23): TPP-3S 0.616, DeepCASE 0.692, AIRTAG 0.783, Ours 0.990
- mean over all (n=38): TPP-3S 0.590, DeepCASE 0.643, AIRTAG 0.668, Ours 0.936
