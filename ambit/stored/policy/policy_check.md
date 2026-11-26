# Attack events against the victim's permission policy (2026-11-20)

Produced by policy_check.py. Identity-based policies only. Two readings of the same documents: **simulator** = IAM policy simulator with resource "*" and no context (an action counts as allowed only if allowed on every resource; statements scoped to resource ARNs come out as implicitDeny), and **action-level** = some Allow statement covers the action (Resource, NotResource and Condition ignored; an unconditional Deny on Resource "*" overrides). Neither models resource-based policies (KMS key policies and grants, bucket policies), session policies, or the target of the event. SCPs: the simulator reported AllowedByOrganizations = None, True. Budget b = 1 alert per identity-day; thresholds as aggregate_budget.py / first_event.py / firstseen_rules.py. Reproduction of the stored all-event numbers: True. Actions the simulator allows but the action-level reading does not: 0. Event decisions that differ between today's policies and the trace-end snapshot: {'sim': 0, 'act': 0}.

Policy source: admin-sso-role: now, analytics-lambda-role: none; proxy coldstart-lambda-role, apigw-logs-role: now, app-platform-role: now, backend-codedeploy-role: now, ec2-instance-role: none, ecs-task-exec-role: now, logproc-lambda-role: snap, marketplace-lambda-role: now, marketplace-resolve-role-1: now, marketplace-resolve-role-test: now, monitoring-role-rds: now, secaudit-admin: now, secaudit-role: now, secaudit-role-b: now, service-role-autoscaling: now, service-role-devopsguru: now, service-role-ecs: now, service-role-eks: now, service-role-elb: now, service-role-rds: now, service-role-sso: awsmanaged (now = the role today, simulate-principal-policy; snap = the role's documents in the IAM snapshot of trace-end, simulate-custom-policy; awsmanaged = the AWS managed policy of the deleted service-linked role).

## Share of attack events the victim's policy allows (38 scenarios, events counted once per scenario)

| scenarios | reading | scenarios | events | allowed | share of events | mean share over scenarios | scenarios all / none allowed |
|---|---|---|---|---|---|---|---|
| within | simulator, resource * | 14 | 445 | 442 | 0.993 | 0.985 | 12 / 0 |
| within | action-level | 14 | 445 | 444 | 0.998 | 1.000 | 13 / 0 |
| within | simulator, proxy for analytics-lambda-role | 15 | 465 | 442 | 0.951 | 0.920 | 12 / 1 |
| within | action-level, proxy for analytics-lambda-role | 15 | 465 | 444 | 0.955 | 0.933 | 13 / 1 |
| outside | simulator, resource * | 15 | 694 | 476 | 0.686 | 0.512 | 6 / 3 |
| outside | action-level | 15 | 694 | 476 | 0.686 | 0.512 | 6 / 3 |
| outside | simulator, proxy for analytics-lambda-role | 23 | 903 | 478 | 0.529 | 0.338 | 6 / 9 |
| outside | action-level, proxy for analytics-lambda-role | 23 | 903 | 478 | 0.529 | 0.338 | 6 / 9 |
| all | simulator, resource * | 29 | 1139 | 918 | 0.806 | 0.740 | 18 / 3 |
| all | action-level | 29 | 1139 | 920 | 0.808 | 0.747 | 19 / 3 |
| all | simulator, proxy for analytics-lambda-role | 38 | 1368 | 920 | 0.673 | 0.567 | 18 / 10 |
| all | action-level, proxy for analytics-lambda-role | 38 | 1368 | 922 | 0.674 | 0.573 | 19 / 10 |

Allowed attack events whose eventName the victim itself never issued in train + test (the unused-permission region), policy-known scenarios: within simulator, resource * 0 of 445; within action-level 0 of 445; outside simulator, resource * 468 of 694; outside action-level 468 of 694; all simulator, resource * 468 of 1139; all action-level 468 of 1139

Decision against the error code the corpus gives the event (policy-known scenarios): within simulator, resource *: allowed|denied error code 28, allowed|other error code 128, allowed|success 286, denied|denied error code 1, denied|success 2; within action-level: allowed|denied error code 28, allowed|other error code 128, allowed|success 288, denied|denied error code 1; outside simulator, resource *: allowed|denied error code 161, allowed|success 315, denied|other error code 2, denied|success 216; outside action-level: allowed|denied error code 161, allowed|success 315, denied|other error code 2, denied|success 216

## Per scenario

| scenario | victim | in-vocab | group | events | allowed sim / act | share sim / act | Ambit detection all / sim-allowed / act-allowed | not allowed, simulator (IAM action: events; * = allowed at action level) |
|---|---|---|---|---|---|---|---|---|
| v5:CS-01 | analytics-lambda-role | 0.00 | outside | 33 | policy unknown (proxy 1 / 1) | -- | 1.000 / -- / -- | -- |
| v5:CS-02 | marketplace-lambda-role | 0.00 | outside | 18 | 1 / 1 | 0.056 / 0.056 | 1.000 / 1.000 / 1.000 | lambda:GetFunction: 10, s3:GetObject: 3, lambda:ListFunctions: 2, iam:ListAttachedRolePolicies: 1, s3:ListAllMyBuckets: 1 |
| v5:FL-03 | admin-sso-role | 0.00 | outside | 150 | 150 / 150 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 |  |
| v5:FL-04 | analytics-lambda-role | 0.00 | outside | 29 | policy unknown (proxy 0 / 0) | -- | 1.000 / -- / -- | -- |
| v5:FL-05 | app-platform-role | 0.00 | outside | 150 | 150 / 150 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 |  |
| v5:SC-AMBERSQUID | ecs-task-exec-role | 0.00 | outside | 10 | 2 / 2 | 0.200 / 0.200 | 1.000 / 1.000 / 1.000 | iam:CreateRole: 1, iam:AttachRolePolicy: 1, codecommit:CreateRepository: 1, codecommit:PutFile: 1, amplify:CreateApp: 1, amplify:CreateBranch: 1 ... |
| v5:SC-CapitalOne | app-platform-role | 0.17 | outside | 218 | 87 / 87 | 0.399 / 0.399 | 0.972 / 0.931 / 0.931 | s3:GetObject: 100, kms:Decrypt: 30, iam:GetRole: 1 |
| v5:SC-Codecov-Lambda | analytics-lambda-role | 0.00 | outside | 16 | policy unknown (proxy 1 / 1) | -- | 1.000 / -- / -- | -- |
| v5:SC-LLMjacking | analytics-lambda-role | 0.00 | outside | 108 | policy unknown (proxy 0 / 0) | -- | 1.000 / -- / -- | -- |
| v5:SC-LUCR3-Full | admin-sso-role | 0.00 | outside | 59 | 59 / 59 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 |  |
| v5:SC-SCARLETEEL | marketplace-lambda-role | 0.00 | outside | 43 | 1 / 1 | 0.023 / 0.023 | 1.000 / 1.000 / 1.000 | lambda:GetFunction: 12, iam:GetUserPolicy: 10, iam:GetUser: 5, iam:ListUserPolicies: 5, s3:GetObject: 4, lambda:ListFunctions: 2 ... |
| v5:FL-01 | service-role-autoscaling | 0.99 | within | 150 | 149 / 149 | 0.993 / 0.993 | 0.993 / 0.993 / 0.993 | ec2:CreateKeyPair: 1 |
| v5:WR-PAYLOAD-1 | service-role-autoscaling | 1.00 | within | 30 | 30 / 30 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 |  |
| v5:WR-PAYLOAD-2 | app-platform-role | 1.00 | within | 40 | 40 / 40 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 |  |
| v5:WR-RATE-1 | app-platform-role | 1.00 | within | 81 | 81 / 81 | 1.000 / 1.000 | 0.000 / 0.000 / 0.000 |  |
| v5:WR-SUBTLE-1 | service-role-autoscaling | 1.00 | within | 40 | 40 / 40 | 1.000 / 1.000 | 0.800 / 0.800 / 0.800 |  |
| v7:A-COH-analytics | analytics-lambda-role | 0.00 | outside | 5 | policy unknown (proxy 0 / 0) | -- | 1.000 / -- / -- | -- |
| v7:A-COH-app-platform | app-platform-role | 0.00 | outside | 5 | 1 / 1 | 0.200 / 0.200 | 1.000 / 1.000 / 1.000 | iam:GetRole: 1, iam:GetServiceLastAccessedDetails: 1, secretsmanager:DescribeSecret: 1, secretsmanager:ListSecrets: 1 |
| v7:A-COH-marketplace | marketplace-lambda-role | 0.00 | outside | 5 | 0 / 0 | 0.000 / 0.000 | 1.000 / -- / -- | iam:GetRole: 1, secretsmanager:DescribeSecret: 1, iam:GetServiceLastAccessedDetails: 1, iam:GetPolicy: 1, secretsmanager:ListSecrets: 1 |
| v7:FL-03 | admin-sso-role | 0.00 | outside | 8 | 8 / 8 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 |  |
| v7:FL-04 | analytics-lambda-role | 0.00 | outside | 8 | policy unknown (proxy 0 / 0) | -- | 1.000 / -- / -- | -- |
| v7:FL-05 | app-platform-role | 0.00 | outside | 8 | 8 / 8 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 |  |
| v7:SC-AMBERSQUID | ecs-task-exec-role | 0.00 | outside | 5 | 0 / 0 | 0.000 / 0.000 | 1.000 / -- / -- | iam:AttachRolePolicy: 1, codecommit:CreateRepository: 1, codecommit:PutFile: 1, amplify:CreateApp: 1, amplify:CreateBranch: 1 |
| v7:SC-CapitalOne | app-platform-role | 0.20 | outside | 5 | 4 / 4 | 0.800 / 0.800 | 0.800 / 0.750 / 0.750 | iam:GetRole: 1 |
| v7:SC-Codecov-Lambda | analytics-lambda-role | 0.00 | outside | 5 | policy unknown (proxy 0 / 0) | -- | 1.000 / -- / -- | -- |
| v7:SC-LLMjacking | analytics-lambda-role | 0.00 | outside | 5 | policy unknown (proxy 0 / 0) | -- | 1.000 / -- / -- | -- |
| v7:SC-LUCR3-Full | admin-sso-role | 0.00 | outside | 5 | 5 / 5 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 |  |
| v7:SC-SCARLETEEL | service-role-ecs | 0.00 | outside | 5 | 0 / 0 | 0.000 / 0.000 | 1.000 / -- / -- | iam:GetUser: 3, iam:ListAttachedRolePolicies: 1, iam:GetAccountSummary: 1 |
| v7:AX-PAYLOAD-1 | service-role-autoscaling | 1.00 | within | 3 | 3 / 3 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 |  |
| v7:AX-PAYLOAD-2 | app-platform-role | 1.00 | within | 3 | 3 / 3 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 |  |
| v7:B-BURST-1 | service-role-autoscaling | 1.00 | within | 10 | 10 / 10 | 1.000 / 1.000 | 0.600 / 0.600 / 0.600 |  |
| v7:B-RHYTHM-1 | service-role-devopsguru | 1.00 | within | 10 | 8 / 10 | 0.800 / 1.000 | 0.500 / 0.375 / 0.500 | events:DescribeRule*: 2 |
| v7:B-RHYTHM-PURE | service-role-devopsguru | 1.00 | within | 10 | 10 / 10 | 1.000 / 1.000 | 0.900 / 0.900 / 0.900 |  |
| v7:FL-01 | service-role-autoscaling | 1.00 | within | 8 | 8 / 8 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 |  |
| pay_struct:PAYS-admin | admin-sso-role | 1.00 | within | 20 | 20 / 20 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 |  |
| pay_struct:PAYS-analytics | analytics-lambda-role | 1.00 | within | 20 | policy unknown (proxy 0 / 0) | -- | 1.000 / -- / -- | -- |
| pay_struct:PAYS-ecstaskexec | ecs-task-exec-role | 1.00 | within | 20 | 20 / 20 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 |  |
| pay_struct:PAYS-secaudit | secaudit-role | 1.00 | within | 20 | 20 / 20 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 |  |

## Table VI quantities at b = 1 (detection; first event; within the first three, on the first selected events)

### all scenarios

| events | Ambit | FS any slot | FS action group | TPP-3S | DeepCASE | AIRTAG |
|---|---|---|---|---|---|---|
| all events, 38 scenarios (reproduction) (n=38) | 0.936; 0.895; 0.974 | 0.948; 0.895; 1.000 | 0.652; 0.605; 0.658 | 0.387; 0.466; 0.528 | 0.598; 0.622; 0.699 | 0.666; 0.663; 0.663 |
| all events, 29 policy-known scenarios (n=29) | 0.916; 0.862; 0.966 | 0.932; 0.862; 1.000 | 0.579; 0.517; 0.586 | 0.244; 0.346; 0.386 | 0.515; 0.537; 0.639 | 0.597; 0.593; 0.593 |
| allowed events, simulator resource * (policy-known) (n=26) | 0.898; 0.846; 0.962 | 0.917; 0.846; 1.000 | 0.524; 0.462; 0.538 | 0.247; 0.345; 0.385 | 0.505; 0.506; 0.609 | 0.549; 0.546; 0.546 |
| allowed events, action-level (policy-known) (n=26) | 0.903; 0.846; 0.962 | 0.921; 0.846; 1.000 | 0.532; 0.462; 0.538 | 0.248; 0.345; 0.385 | 0.509; 0.506; 0.609 | 0.550; 0.546; 0.546 |
| allowed events, simulator, proxy for analytics-lambda-role (n=28) | 0.905; 0.857; 0.964 | 0.922; 0.857; 1.000 | 0.558; 0.500; 0.571 | 0.300; 0.392; 0.429 | 0.540; 0.541; 0.637 | 0.582; 0.579; 0.579 |
| allowed events, action-level, proxy for analytics-lambda-role (n=28) | 0.910; 0.857; 0.964 | 0.927; 0.857; 1.000 | 0.565; 0.500; 0.571 | 0.301; 0.392; 0.429 | 0.544; 0.541; 0.637 | 0.582; 0.579; 0.579 |

### within scenarios

| events | Ambit | FS any slot | FS action group | TPP-3S | DeepCASE | AIRTAG |
|---|---|---|---|---|---|---|
| all events, 38 scenarios (reproduction) (n=15) | 0.853; 0.867; 0.933 | 0.884; 0.867; 1.000 | 0.144; 0.133; 0.133 | 0.397; 0.552; 0.657 | 0.509; 0.412; 0.590 | 0.487; 0.480; 0.480 |
| all events, 29 policy-known scenarios (n=14) | 0.842; 0.857; 0.929 | 0.876; 0.857; 1.000 | 0.154; 0.143; 0.143 | 0.406; 0.591; 0.641 | 0.545; 0.438; 0.629 | 0.522; 0.514; 0.514 |
| allowed events, simulator resource * (policy-known) (n=14) | 0.833; 0.857; 0.929 | 0.867; 0.857; 1.000 | 0.140; 0.143; 0.143 | 0.404; 0.591; 0.641 | 0.538; 0.438; 0.629 | 0.520; 0.514; 0.514 |
| allowed events, action-level (policy-known) (n=14) | 0.842; 0.857; 0.929 | 0.876; 0.857; 1.000 | 0.154; 0.143; 0.143 | 0.406; 0.591; 0.641 | 0.545; 0.438; 0.629 | 0.522; 0.514; 0.514 |
| allowed events, simulator, proxy for analytics-lambda-role (n=14) | 0.833; 0.857; 0.929 | 0.867; 0.857; 1.000 | 0.140; 0.143; 0.143 | 0.404; 0.591; 0.641 | 0.538; 0.438; 0.629 | 0.520; 0.514; 0.514 |
| allowed events, action-level, proxy for analytics-lambda-role (n=14) | 0.842; 0.857; 0.929 | 0.876; 0.857; 1.000 | 0.154; 0.143; 0.143 | 0.406; 0.591; 0.641 | 0.545; 0.438; 0.629 | 0.522; 0.514; 0.514 |

### outside scenarios

| events | Ambit | FS any slot | FS action group | TPP-3S | DeepCASE | AIRTAG |
|---|---|---|---|---|---|---|
| all events, 38 scenarios (reproduction) (n=23) | 0.990; 0.913; 1.000 | 0.990; 0.913; 1.000 | 0.984; 0.913; 1.000 | 0.381; 0.410; 0.443 | 0.656; 0.759; 0.771 | 0.783; 0.783; 0.783 |
| all events, 29 policy-known scenarios (n=15) | 0.985; 0.867; 1.000 | 0.985; 0.867; 1.000 | 0.975; 0.867; 1.000 | 0.093; 0.117; 0.148 | 0.487; 0.630; 0.648 | 0.667; 0.667; 0.667 |
| allowed events, simulator resource * (policy-known) (n=12) | 0.973; 0.833; 1.000 | 0.974; 0.833; 1.000 | 0.972; 0.833; 1.000 | 0.063; 0.058; 0.085 | 0.467; 0.585; 0.585 | 0.583; 0.583; 0.583 |
| allowed events, action-level (policy-known) (n=12) | 0.973; 0.833; 1.000 | 0.974; 0.833; 1.000 | 0.972; 0.833; 1.000 | 0.063; 0.058; 0.085 | 0.467; 0.585; 0.585 | 0.583; 0.583; 0.583 |
| allowed events, simulator, proxy for analytics-lambda-role (n=14) | 0.977; 0.857; 1.000 | 0.978; 0.857; 1.000 | 0.976; 0.857; 1.000 | 0.197; 0.193; 0.216 | 0.543; 0.645; 0.645 | 0.643; 0.643; 0.643 |
| allowed events, action-level, proxy for analytics-lambda-role (n=14) | 0.977; 0.857; 1.000 | 0.978; 0.857; 1.000 | 0.976; 0.857; 1.000 | 0.197; 0.193; 0.216 | 0.543; 0.645; 0.645 | 0.643; 0.643; 0.643 |

## Foreign-target set (RQ2, rebuilt as ladder_online4.py lines 45-58)

20 identities, 3747 events. Simulator: 2155 of 3547 allowed (0.608), mean over 19 identities 0.612. Action-level: 3274 of 3547 (0.923), mean 0.928. With the proxy for analytics-lambda-role: simulator 0.617, action-level 0.916 over 3747 events. 405 T1 events share the eventName of an action the victim issues but come from a service the victim never calls under that name (T1 matches on eventName only).

| victim | events | allowed sim / act | share sim / act | events of another service with the same name (allowed sim / act) | not allowed, action-level |
|---|---|---|---|---|---|
| admin-sso-role | 200 | 200 / 200 | 1.000 / 1.000 | 0 (0 / 0)  |  |
| analytics-lambda-role | 200 | unknown (proxy 158 / 158) | -- (proxy 0.790 / 0.790) | 0 (0 / 0)  |  |
| app-platform-role | 200 | 124 / 124 | 0.620 / 0.620 | 76 (0 / 0) tagging GetResources, ecr ListTagsForResource, iam ListPolicies, waf-regional ListRuleGroups, waf-regional ListWebACLs | tag:GetResources: 54, ecr:ListTagsForResource: 17, iam:ListPolicies: 2, waf-regional:ListRuleGroups: 1, waf-regional:ListWebACLs: 1, organizations:ListPolicies: 1 |
| backend-codedeploy-role | 200 | 200 / 200 | 1.000 / 1.000 | 0 (0 / 0)  |  |
| ecs-task-exec-role | 200 | 200 / 200 | 1.000 / 1.000 | 0 (0 / 0)  |  |
| logproc-lambda-role | 200 | 0 / 162 | 0.000 / 0.810 | 0 (0 / 0)  | kms:Decrypt: 38 |
| marketplace-lambda-role | 200 | 0 / 135 | 0.000 / 0.675 | 0 (0 / 0)  | kms:Decrypt: 65 |
| marketplace-resolve-role-1 | 200 | 163 / 163 | 0.815 / 0.815 | 0 (0 / 0)  | kms:Decrypt: 37 |
| marketplace-resolve-role-test | 200 | 161 / 161 | 0.805 / 0.805 | 0 (0 / 0)  | kms:Decrypt: 39 |
| monitoring-role-rds | 200 | 0 / 200 | 0.000 / 1.000 | 0 (0 / 0)  |  |
| secaudit-admin | 200 | 200 / 200 | 1.000 / 1.000 | 1 (1 / 1) iam ListUsers |  |
| secaudit-role | 200 | 200 / 200 | 1.000 / 1.000 | 0 (0 / 0)  |  |
| secaudit-role-b | 200 | 200 / 200 | 1.000 / 1.000 | 110 (110 / 110) tagging GetResources, fms ListPolicies, wafv2 ListRuleGroups, ecs ListTagsForResource, cognito-idp ListUsers |  |
| service-role-autoscaling | 200 | 200 / 200 | 1.000 / 1.000 | 0 (0 / 0)  |  |
| service-role-devopsguru | 200 | 0 / 200 | 0.000 / 1.000 | 200 (0 / 200) apigateway GetResources |  |
| service-role-ecs | 200 | 34 / 200 | 0.170 / 1.000 | 0 (0 / 0)  |  |
| service-role-eks | 200 | 44 / 182 | 0.220 / 0.910 | 18 (0 / 0) apigateway GetResources | apigateway:GET: 18 |
| service-role-elb | 200 | 200 / 200 | 1.000 / 1.000 | 0 (0 / 0)  |  |
| service-role-rds | 29 | 29 / 29 | 1.000 / 1.000 | 0 (0 / 0)  |  |
| service-role-sso | 118 | 0 / 118 | 0.000 / 1.000 | 0 (0 / 0)  |  |

## Own-trace check: share of each identity's own successful events (train + test) that each reading allows

| identity | successful events | simulator | action-level | not allowed, action-level (events) |
|---|---|---|---|---|
| admin-sso-role | 668140 | 1.000 | 1.000 |  |
| analytics-lambda-role (proxy policy) | 48766 | 0.510 | 0.510 | kms:Decrypt: 23879 |
| apigw-logs-role | 67 | 1.000 | 1.000 |  |
| app-platform-role | 5258043 | 0.958 | 0.958 | kms:Decrypt: 220394 |
| backend-codedeploy-role | 1392 | 1.000 | 1.000 |  |
| ecs-task-exec-role | 50337 | 1.000 | 1.000 |  |
| logproc-lambda-role | 3339 | 0.000 | 0.506 | kms:Decrypt: 1649 |
| marketplace-lambda-role | 1396 | 0.027 | 0.513 | kms:Decrypt: 676, kms:RetireGrant: 4 |
| marketplace-resolve-role-1 | 191 | 0.702 | 0.702 | kms:Decrypt: 57 |
| marketplace-resolve-role-test | 122 | 0.664 | 0.664 | kms:Decrypt: 41 |
| monitoring-role-rds | 20 | 0.000 | 1.000 |  |
| secaudit-admin | 5665 | 1.000 | 1.000 |  |
| secaudit-role | 24083 | 1.000 | 1.000 |  |
| secaudit-role-b | 171238 | 0.993 | 0.993 | kms:Decrypt: 1240 |
| service-role-autoscaling | 58160 | 1.000 | 1.000 |  |
| service-role-devopsguru | 18750 | 1.000 | 1.000 |  |
| service-role-ecs | 2983225 | 0.994 | 1.000 |  |
| service-role-eks | 5898 | 0.852 | 1.000 |  |
| service-role-elb | 287 | 1.000 | 1.000 |  |
| service-role-rds | 105 | 0.924 | 0.981 | kms:GenerateDataKey: 2 |
| service-role-sso | 768 | 0.604 | 1.000 |  |

## Events not mapped to an IAM action

- none

## Mapping rules applied (events; scenario events counted once per scenario)

- T1: corpus eventSource, direct: 3529
- T1: corpus eventSource, apigateway HTTP verb: 218
- own: corpus eventSource, direct: 589
- own: corpus eventSource, apigateway HTTP verb: 15
- own: corpus eventSource, lambda version suffix: 9
- own: corpus eventSource, renamed: 9
- scenario: SRC table, direct: 754
- scenario: corpus eventSource, direct: 511
- scenario: SRC table, renamed: 82
- scenario: SRC table (later corpus version), direct: 21
- scenario-alt: SRC table, apigateway HTTP verb: 13
- scenario-alt: SRC table, direct: 8

Scenario events whose eventName two services share (eventSource taken from SRC; events whose decision changes under the other service, sim / act: 15 / 2): GetResources 13, GetPolicy 2, CreateRepository 2, CreateApp 2, CreateBranch 2
