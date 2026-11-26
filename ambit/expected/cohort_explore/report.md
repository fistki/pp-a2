## peers per definition

- K1: admin-sso-role <- ['secaudit-role', 'secaudit-role-', 'service-role-e', 'service-role-r', 'service-role-s']; analytics-lambda-role <- ['apigw-logs-rol', 'backend-codede', 'logproc-lambda', 'marketplace-la', 'marketplace-re', 'marketplace-re', 'service-role-e']; apigw-logs-role <- ['analytics-lamb', 'backend-codede', 'logproc-lambda', 'marketplace-la', 'marketplace-re', 'marketplace-re', 'service-role-e']; app-platform-role <- ['ec2-instance-r', 'monitoring-rol']; backend-codedeploy-rol <- ['analytics-lamb', 'apigw-logs-rol', 'logproc-lambda', 'marketplace-la', 'marketplace-re', 'marketplace-re', 'service-role-e']; ec2-instance-role <- ['app-platform-r', 'monitoring-rol']; ecs-task-exec-role <- ['secaudit-admin', 'service-role-d']; logproc-lambda-role <- ['analytics-lamb', 'apigw-logs-rol', 'backend-codede', 'marketplace-la', 'marketplace-re', 'marketplace-re', 'service-role-e']; marketplace-lambda-rol <- ['analytics-lamb', 'apigw-logs-rol', 'backend-codede', 'logproc-lambda', 'marketplace-re', 'marketplace-re', 'service-role-e']; marketplace-resolve-ro <- ['analytics-lamb', 'apigw-logs-rol', 'backend-codede', 'logproc-lambda', 'marketplace-la', 'marketplace-re', 'service-role-e']; marketplace-resolve-ro <- ['analytics-lamb', 'apigw-logs-rol', 'backend-codede', 'logproc-lambda', 'marketplace-la', 'marketplace-re', 'service-role-e']; monitoring-role-rds <- ['app-platform-r', 'ec2-instance-r']; secaudit-admin <- ['ecs-task-exec-', 'service-role-d']; secaudit-role <- ['admin-sso-role', 'secaudit-role-', 'service-role-e', 'service-role-r', 'service-role-s']; secaudit-role-b <- ['admin-sso-role', 'secaudit-role', 'service-role-e', 'service-role-r', 'service-role-s']; service-role-autoscali <- []; service-role-devopsgur <- ['ecs-task-exec-', 'secaudit-admin']; service-role-ecs <- ['analytics-lamb', 'apigw-logs-rol', 'backend-codede', 'logproc-lambda', 'marketplace-la', 'marketplace-re', 'marketplace-re']; service-role-eks <- ['admin-sso-role', 'secaudit-role', 'secaudit-role-', 'service-role-r', 'service-role-s']; service-role-elb <- []; service-role-rds <- ['admin-sso-role', 'secaudit-role', 'secaudit-role-', 'service-role-e', 'service-role-s']; service-role-sso <- ['admin-sso-role', 'secaudit-role', 'secaudit-role-', 'service-role-e', 'service-role-r']
- K2: admin-sso-role <- ['secaudit-role', 'secaudit-admin']; analytics-lambda-role <- ['marketplace-re', 'logproc-lambda', 'marketplace-re']; apigw-logs-role <- ['monitoring-rol', 'logproc-lambda', 'marketplace-la']; app-platform-role <- ['secaudit-role-']; backend-codedeploy-rol <- ['service-role-a']; ec2-instance-role <- []; ecs-task-exec-role <- ['secaudit-admin', 'analytics-lamb']; logproc-lambda-role <- ['analytics-lamb', 'marketplace-la', 'marketplace-re']; marketplace-lambda-rol <- ['logproc-lambda', 'marketplace-re', 'analytics-lamb']; marketplace-resolve-ro <- ['marketplace-re', 'marketplace-la', 'analytics-lamb']; marketplace-resolve-ro <- ['marketplace-re', 'analytics-lamb', 'logproc-lambda']; monitoring-role-rds <- ['apigw-logs-rol', 'logproc-lambda', 'marketplace-la']; secaudit-admin <- ['ecs-task-exec-', 'admin-sso-role']; secaudit-role <- ['admin-sso-role']; secaudit-role-b <- ['app-platform-r']; service-role-autoscali <- ['backend-codede']; service-role-devopsgur <- []; service-role-ecs <- ['service-role-e']; service-role-eks <- ['service-role-e']; service-role-elb <- ['service-role-r']; service-role-rds <- ['service-role-e']; service-role-sso <- []
- K3: admin-sso-role <- []; analytics-lambda-role <- ['logproc-lambda', 'marketplace-re', 'marketplace-la']; apigw-logs-role <- ['monitoring-rol', 'logproc-lambda', 'ecs-task-exec-']; app-platform-role <- []; backend-codedeploy-rol <- []; ec2-instance-role <- ['secaudit-role']; ecs-task-exec-role <- ['secaudit-admin', 'monitoring-rol', 'apigw-logs-rol']; logproc-lambda-role <- ['analytics-lamb', 'marketplace-re', 'marketplace-la']; marketplace-lambda-rol <- ['marketplace-re', 'logproc-lambda', 'analytics-lamb']; marketplace-resolve-ro <- ['marketplace-re', 'marketplace-la', 'logproc-lambda']; marketplace-resolve-ro <- ['marketplace-re', 'logproc-lambda', 'analytics-lamb']; monitoring-role-rds <- ['apigw-logs-rol', 'logproc-lambda', 'ecs-task-exec-']; secaudit-admin <- ['ecs-task-exec-']; secaudit-role <- ['ec2-instance-r']; secaudit-role-b <- []; service-role-autoscali <- []; service-role-devopsgur <- []; service-role-ecs <- []; service-role-eks <- []; service-role-elb <- []; service-role-rds <- []; service-role-sso <- []
- K4: admin-sso-role <- ['service-role-a']; analytics-lambda-role <- ['logproc-lambda', 'marketplace-re', 'marketplace-re']; apigw-logs-role <- []; app-platform-role <- ['secaudit-role-']; backend-codedeploy-rol <- ['service-role-d', 'service-role-e']; ec2-instance-role <- ['secaudit-role']; ecs-task-exec-role <- []; logproc-lambda-role <- ['analytics-lamb', 'marketplace-re', 'marketplace-re']; marketplace-lambda-rol <- ['marketplace-re', 'logproc-lambda', 'analytics-lamb']; marketplace-resolve-ro <- ['marketplace-re', 'marketplace-la', 'logproc-lambda']; marketplace-resolve-ro <- ['marketplace-re', 'logproc-lambda', 'analytics-lamb']; monitoring-role-rds <- []; secaudit-admin <- []; secaudit-role <- ['ec2-instance-r']; secaudit-role-b <- ['app-platform-r']; service-role-autoscali <- ['admin-sso-role']; service-role-devopsgur <- ['backend-codede']; service-role-ecs <- []; service-role-eks <- ['backend-codede']; service-role-elb <- ['service-role-r']; service-role-rds <- ['service-role-e']; service-role-sso <- []

## B1. provenance of targets and values (S self / P peers only / O non-peers only / N nobody)

### (a, r)

| K | benign self-new rate (median, big ids) | benign: P share of self-new (median) | benign O+N rate (median) | benign O rate <= 0.1% (ids) | attack C: self-new rate | attack C: P share of self-new | attack C: O+N rate | attack C: O rate |
|---|---|---|---|---|---|---|---|---|
| K1 | 0.0000 | 0.0000 (n=3) | 0.0000 | 9/10 | 0.000 (n=24) | -- (n=0) | 0.000 | 0.000 |
| K2 | 0.0000 | 0.0000 (n=3) | 0.0000 | 10/10 | 0.000 (n=24) | -- (n=0) | 0.000 | 0.000 |
| K3 | 0.0000 | 0.0000 (n=3) | 0.0000 | 9/10 | 0.000 (n=24) | -- (n=0) | 0.000 | 0.000 |
| K4 | 0.0000 | 0.0000 (n=3) | 0.0000 | 9/10 | 0.000 (n=24) | -- (n=0) | 0.000 | 0.000 |
| K0 | 0.0000 | 0.0000 (n=3) | 0.0000 | 10/10 | 0.000 (n=24) | -- (n=0) | 0.000 | 0.000 |

per identity, (a, r): self-new / P / O / N counts out of n test events (K1 | K2 | K4)

- admin-sso-role n=512767: 0/0/0 | 0/0/0 | 0/0/0
- analytics-lambda-role n=8950: 0/0/0 | 0/0/0 | 0/0/0
- apigw-logs-role n=9: 0/0/0 | 0/0/0 | 0/0/0
- app-platform-role n=783232: 0/0/113 | 0/0/113 | 0/0/113
- backend-codedeploy-role n=31: 0/0/0 | 0/0/0 | 0/0/0
- ec2-instance-role n=9: 0/0/0 | 0/0/0 | 0/0/0
- ecs-task-exec-role n=27987: 0/0/0 | 0/0/0 | 0/0/0
- logproc-lambda-role n=1530: 0/0/0 | 0/0/0 | 0/0/0
- marketplace-lambda-role n=19834: 0/0/0 | 0/0/0 | 0/0/0
- marketplace-resolve-role-1 n=9: 0/0/0 | 0/0/0 | 0/0/0
- marketplace-resolve-role-test n=31: 1/0/0 | 1/0/0 | 1/0/0
- monitoring-role-rds n=23: 0/0/0 | 0/0/0 | 0/0/0
- secaudit-admin n=781: 0/0/0 | 0/0/0 | 0/0/0
- secaudit-role n=2087: 0/0/0 | 0/0/0 | 0/0/0
- secaudit-role-b n=1645: 0/1/0 | 1/0/0 | 1/0/0
- service-role-autoscaling n=2802: 0/0/0 | 0/0/0 | 0/0/0
- service-role-devopsguru n=2472: 0/0/0 | 0/0/0 | 0/0/0
- service-role-ecs n=348464: 0/0/32 | 0/0/32 | 0/0/32
- service-role-eks n=6049: 2/7/27 | 4/5/27 | 1/8/27
- service-role-elb n=53: 0/0/0 | 0/0/0 | 0/0/0
- service-role-rds n=4: 0/0/1 | 0/0/1 | 0/0/1
- service-role-sso n=15: 0/0/14 | 0/0/14 | 0/0/14

### r

| K | benign self-new rate (median, big ids) | benign: P share of self-new (median) | benign O+N rate (median) | benign O rate <= 0.1% (ids) | attack C: self-new rate | attack C: P share of self-new | attack C: O+N rate | attack C: O rate |
|---|---|---|---|---|---|---|---|---|
| K1 | 0.0000 | 0.0000 (n=3) | 0.0000 | 10/10 | 0.000 (n=24) | -- (n=0) | 0.000 | 0.000 |
| K2 | 0.0000 | 0.0000 (n=3) | 0.0000 | 10/10 | 0.000 (n=24) | -- (n=0) | 0.000 | 0.000 |
| K3 | 0.0000 | 0.0000 (n=3) | 0.0000 | 9/10 | 0.000 (n=24) | -- (n=0) | 0.000 | 0.000 |
| K4 | 0.0000 | 0.0000 (n=3) | 0.0000 | 9/10 | 0.000 (n=24) | -- (n=0) | 0.000 | 0.000 |
| K0 | 0.0000 | 0.0000 (n=3) | 0.0000 | 10/10 | 0.000 (n=24) | -- (n=0) | 0.000 | 0.000 |

per identity, r: self-new / P / O / N counts out of n test events (K1 | K2 | K4)

- admin-sso-role n=512767: 0/0/0 | 0/0/0 | 0/0/0
- analytics-lambda-role n=8950: 0/0/0 | 0/0/0 | 0/0/0
- apigw-logs-role n=9: 0/0/0 | 0/0/0 | 0/0/0
- app-platform-role n=783232: 0/0/113 | 0/0/113 | 0/0/113
- backend-codedeploy-role n=31: 0/0/0 | 0/0/0 | 0/0/0
- ec2-instance-role n=9: 0/0/0 | 0/0/0 | 0/0/0
- ecs-task-exec-role n=27987: 0/0/0 | 0/0/0 | 0/0/0
- logproc-lambda-role n=1530: 0/0/0 | 0/0/0 | 0/0/0
- marketplace-lambda-role n=19834: 0/0/0 | 0/0/0 | 0/0/0
- marketplace-resolve-role-1 n=9: 0/0/0 | 0/0/0 | 0/0/0
- marketplace-resolve-role-test n=31: 1/0/0 | 1/0/0 | 1/0/0
- monitoring-role-rds n=23: 0/0/0 | 0/0/0 | 0/0/0
- secaudit-admin n=781: 0/0/0 | 0/0/0 | 0/0/0
- secaudit-role n=2087: 0/0/0 | 0/0/0 | 0/0/0
- secaudit-role-b n=1645: 0/0/0 | 0/0/0 | 0/0/0
- service-role-autoscaling n=2802: 0/0/0 | 0/0/0 | 0/0/0
- service-role-devopsguru n=2472: 0/0/0 | 0/0/0 | 0/0/0
- service-role-ecs n=348464: 0/0/16 | 0/0/16 | 0/0/16
- service-role-eks n=6049: 3/4/13 | 3/4/13 | 0/7/13
- service-role-elb n=53: 0/0/0 | 0/0/0 | 0/0/0
- service-role-rds n=4: 0/0/1 | 0/0/1 | 0/0/1
- service-role-sso n=15: 0/0/5 | 0/0/5 | 0/0/5

### value

| K | benign self-new rate (median, big ids) | benign: P share of self-new (median) | benign O+N rate (median) | benign O rate <= 0.1% (ids) | attack C: self-new rate | attack C: P share of self-new | attack C: O+N rate | attack C: O rate |
|---|---|---|---|---|---|---|---|---|
| K1 | 0.0001 | 0.0000 (n=5) | 0.0001 | 10/10 | 0.662 (n=24) | 0.005 (n=21) | 0.661 | 0.074 |
| K2 | 0.0001 | 0.0000 (n=5) | 0.0001 | 10/10 | 0.662 (n=24) | 0.038 (n=21) | 0.646 | 0.059 |
| K3 | 0.0001 | 0.0000 (n=5) | 0.0001 | 10/10 | 0.662 (n=24) | 0.000 (n=21) | 0.662 | 0.074 |
| K4 | 0.0001 | 0.0000 (n=5) | 0.0001 | 10/10 | 0.662 (n=24) | 0.038 (n=21) | 0.646 | 0.059 |
| K0 | 0.0001 | 0.0000 (n=5) | 0.0001 | 10/10 | 0.662 (n=24) | 0.134 (n=21) | 0.588 | 0.000 |

per identity, value: self-new / P / O / N counts out of n test events (K1 | K2 | K4)

- admin-sso-role n=512767: 0/0/0 | 0/0/0 | 0/0/0
- analytics-lambda-role n=8950: 0/0/0 | 0/0/0 | 0/0/0
- apigw-logs-role n=9: 0/0/9 | 0/0/9 | 0/0/9
- app-platform-role n=783232: 0/0/111 | 0/0/111 | 0/0/111
- backend-codedeploy-role n=31: 0/2/11 | 2/0/11 | 0/2/11
- ec2-instance-role n=9: 0/0/9 | 0/0/9 | 0/0/9
- ecs-task-exec-role n=27987: 0/0/0 | 0/0/0 | 0/0/0
- logproc-lambda-role n=1530: 0/0/0 | 0/0/0 | 0/0/0
- marketplace-lambda-role n=19834: 0/0/465 | 0/0/465 | 0/0/465
- marketplace-resolve-role-1 n=9: 0/0/5 | 0/0/5 | 0/0/5
- marketplace-resolve-role-test n=31: 1/0/16 | 0/1/16 | 0/1/16
- monitoring-role-rds n=23: 0/0/2 | 0/0/2 | 0/0/2
- secaudit-admin n=781: 0/0/63 | 0/0/63 | 0/0/63
- secaudit-role n=2087: 0/0/0 | 0/0/0 | 0/0/0
- secaudit-role-b n=1645: 0/0/25 | 0/0/25 | 0/0/25
- service-role-autoscaling n=2802: 0/0/1 | 0/0/1 | 0/0/1
- service-role-devopsguru n=2472: 0/0/0 | 0/0/0 | 0/0/0
- service-role-ecs n=348464: 0/0/65 | 0/0/65 | 0/0/65
- service-role-eks n=6049: 1/4/309 | 4/1/309 | 1/4/309
- service-role-elb n=53: 0/0/16 | 0/0/16 | 0/0/16
- service-role-rds n=4: 0/0/4 | 0/0/4 | 0/0/4
- service-role-sso n=15: 0/0/14 | 0/0/14 | 0/0/14

### attack C events per scenario, (a, r) and value categories under K1 and K0

- pay_struct|PAYS-admin (admin-sso-role) C=160/160: ar K1 {'S': 160} K0 {'S': 160} ; val K1 {'N': 160} K0 {'N': 160}
- pay_struct|PAYS-analytics (analytics-lambda-r) C=160/160: ar K1 {'S': 160} K0 {'S': 160} ; val K1 {'N': 160} K0 {'N': 160}
- pay_struct|PAYS-cloudtrail (logproc-lambda-rol) C=160/160: ar K1 {'S': 160} K0 {'S': 160} ; val K1 {'N': 160} K0 {'N': 160}
- pay_struct|PAYS-ecstaskexec (ecs-task-exec-role) C=160/160: ar K1 {'S': 160} K0 {'S': 160} ; val K1 {'N': 160} K0 {'N': 160}
- pay_struct|PAYS-secaudit (secaudit-role) C=160/160: ar K1 {'S': 160} K0 {'S': 160} ; val K1 {'N': 160} K0 {'N': 160}
- v5|FL-01 (service-role-autos) C=1192/1200: ar K1 {'S': 1192} K0 {'S': 1192} ; val K1 {'N': 1184, 'S': 8} K0 {'N': 1184, 'S': 8}
- v5|FL-02 (secaudit-role-b) C=1176/1200: ar K1 {'S': 1176} K0 {'S': 1176} ; val K1 {'S': 1168, 'N': 8} K0 {'S': 1168, 'N': 8}
- v5|SC-CapitalOne (app-platform-role) C=296/1744: ar K1 {'S': 296} K0 {'S': 296} ; val K1 {'S': 40, 'N': 256} K0 {'S': 40, 'N': 256}
- v5|SC-Pacu-Privesc (secaudit-role-b) C=1360/1384: ar K1 {'S': 1360} K0 {'S': 1360} ; val K1 {'S': 1192, 'N': 152, 'P': 16} K0 {'S': 1192, 'N': 152, 'P': 16}
- v5|WR-COHORT-1 (secaudit-role-b) C=256/256: ar K1 {'S': 256} K0 {'S': 256} ; val K1 {'N': 128, 'S': 128} K0 {'N': 128, 'S': 128}
- v5|WR-PAYLOAD-1 (service-role-autos) C=240/240: ar K1 {'S': 240} K0 {'S': 240} ; val K1 {'N': 240} K0 {'N': 240}
- v5|WR-PAYLOAD-2 (app-platform-role) C=320/320: ar K1 {'S': 320} K0 {'S': 320} ; val K1 {'N': 320} K0 {'N': 320}
- v5|WR-RATE-1 (app-platform-role) C=648/648: ar K1 {'S': 648} K0 {'S': 648} ; val K1 {'S': 344, 'N': 64, 'O': 240} K0 {'S': 344, 'N': 64, 'P': 240}
- v5|WR-SEQ-1 (secaudit-role-b) C=320/320: ar K1 {'S': 320} K0 {'S': 320} ; val K1 {'S': 280, 'N': 40} K0 {'S': 280, 'N': 40}
- v5|WR-SUBTLE-1 (service-role-autos) C=320/320: ar K1 {'S': 320} K0 {'S': 320} ; val K1 {'S': 64, 'N': 256} K0 {'S': 64, 'N': 256}
- v7|AX-PAYLOAD-1 (service-role-autos) C=24/24: ar K1 {'S': 24} K0 {'S': 24} ; val K1 {'N': 24} K0 {'N': 24}
- v7|AX-PAYLOAD-2 (app-platform-role) C=24/24: ar K1 {'S': 24} K0 {'S': 24} ; val K1 {'N': 24} K0 {'N': 24}
- v7|B-BURST-1 (service-role-autos) C=80/80: ar K1 {'S': 80} K0 {'S': 80} ; val K1 {'N': 32, 'O': 16, 'S': 32} K0 {'N': 32, 'P': 16, 'S': 32}
- v7|B-RHYTHM-1 (service-role-devop) C=80/80: ar K1 {'S': 80} K0 {'S': 80} ; val K1 {'O': 24, 'S': 40, 'N': 16} K0 {'P': 24, 'S': 40, 'N': 16}
- v7|B-RHYTHM-PURE (service-role-devop) C=80/80: ar K1 {'S': 80} K0 {'S': 80} ; val K1 {'O': 72, 'S': 8} K0 {'P': 72, 'S': 8}
- v7|FL-01 (service-role-autos) C=64/64: ar K1 {'S': 64} K0 {'S': 64} ; val K1 {'N': 64} K0 {'N': 64}
- v7|FL-02 (secaudit-role-b) C=8/64: ar K1 {'S': 8} K0 {'S': 8} ; val K1 {'S': 8} K0 {'S': 8}
- v7|SC-CapitalOne (app-platform-role) C=8/40: ar K1 {'S': 8} K0 {'S': 8} ; val K1 {'S': 8} K0 {'S': 8}
- v7|SC-Pacu-Privesc (secaudit-role-b) C=40/40: ar K1 {'S': 40} K0 {'S': 40} ; val K1 {'S': 40} K0 {'S': 40}

## B2. co-movement with peers

novelty days per identity: admin-sso-role 7/228, analytics-lambda 0/306, apigw-logs-role 0/12, app-platform-rol 117/273, backend-codedepl 0/9, ec2-instance-rol 0/32, ecs-task-exec-ro 10/122, logproc-lambda-r 0/23, marketplace-lamb 1/27, marketplace-reso 0/13, marketplace-reso 1/8, monitoring-role- 0/20, secaudit-admin 1/22, secaudit-role 0/51, secaudit-role-b 9/34, service-role-aut 12/210, service-role-dev 0/262, service-role-ecs 30/268, service-role-eks 1/2, service-role-elb 14/139, service-role-rds 7/18, service-role-sso 10/132

### novelty coincidence, day

| K | identities eligible | pass (coinc >= 0.5 and lift >= 2) | median coincidence | median base rate |
|---|---|---|---|---|
| K1 | 4 | 0 | 0.000 | 0.004 |
| K2 | 5 | 0 | 0.033 | 0.008 |
| K3 | 1 | 0 | 0.000 | 0.008 |
| K4 | 3 | 1 | 0.286 | 0.033 |
| K0 | 6 | 1 | 0.736 | 0.420 |

per identity (coincidence / base over active bins / base weighted by events), K1 | K2 | K4 | K0

- app-platform-role: 0.00/0.00/0.00 | 0.06/0.03/0.04 | 0.06/0.03/0.04 | 0.32/0.19/0.19
- ecs-task-exec-role: 0.00/0.01/0.02 | 0.00/0.01/0.02 | -- | 1.00/0.95/0.93
- service-role-autoscaling: -- | 0.00/0.00/0.00 | 0.50/0.03/0.16 | 0.92/0.37/0.43
- service-role-ecs: 0.03/0.01/0.02 | 0.03/0.00/0.00 | -- | 0.90/0.47/0.51
- service-role-elb: -- | 0.29/0.04/0.10 | 0.29/0.04/0.10 | 0.57/0.59/0.61
- service-role-sso: 0.00/0.00/0.00 | -- | -- | 0.00/0.05/0.02

### novelty coincidence, hour (+-1 bin)

| K | identities eligible | pass (coinc >= 0.5 and lift >= 2) | median coincidence | median base rate |
|---|---|---|---|---|
| K1 | 4 | 0 | 0.000 | 0.000 |
| K2 | 5 | 0 | 0.000 | 0.002 |
| K3 | 1 | 0 | 0.000 | 0.002 |
| K4 | 3 | 1 | 0.211 | 0.008 |
| K0 | 6 | 3 | 0.725 | 0.117 |

per identity (coincidence / base over active bins / base weighted by events), K1 | K2 | K4 | K0

- app-platform-role: 0.00/0.00/0.00 | 0.05/0.01/0.01 | 0.05/0.01/0.01 | 0.27/0.04/0.04
- ecs-task-exec-role: 0.00/0.00/0.00 | 0.00/0.00/0.00 | -- | 1.00/0.40/0.45
- service-role-autoscaling: -- | 0.00/0.00/0.00 | 0.62/0.01/0.06 | 0.92/0.10/0.15
- service-role-ecs: 0.03/0.00/0.00 | 0.00/0.00/0.00 | -- | 0.94/0.14/0.16
- service-role-elb: -- | 0.21/0.02/0.04 | 0.21/0.02/0.04 | 0.53/0.28/0.35
- service-role-sso: 0.00/0.00/0.00 | -- | -- | 0.00/0.00/0.00

### daily volume, Spearman over days both active (pairs with >= 20 common days)

| K | same-group pairs: n, median rho | other pairs: n, median rho |
|---|---|---|
| K1 | 5, -0.053 | 45, 0.049 |
| K2 | 3, -0.503 | 47, 0.041 |
| K3 | 1, -0.503 | 49, 0.041 |
| K4 | 3, -0.503 | 47, 0.041 |
