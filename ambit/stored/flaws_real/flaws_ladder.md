stolen-credential events available 17208, sampled 500

## budget 0.143 per identity-day: judged 8/14

| identity | events (active days / span) | actions | judged from event, days | incidents (per 30d) | within 2x | real stolen-credential events detected: mean / min over checkpoints |
|---|---|---|---|---|---|---|
| service_ec2.amazonaws.com | 44315 (1302 / 1323) | 1 | 600, 1298 | 0 (0.0) | True | 1.00 / 1.00 (20) |
| SecurityMonkey | 16347 (2 / 1) | 74 | not judged | | | |
| service_config.amazonaws.com | 7599 (1198 / 1227) | 1 | 400, 1203 | 1 (0.0) | True | 1.00 / 1.00 (20) |
| service_lambda.amazonaws.com | 5338 (1127 / 1322) | 1 | 200, 1246 | 0 (0.0) | True | 1.00 / 1.00 (20) |
| SecurityMokey | 4522 (2 / 1) | 1 | not judged | | | |
| Level6__2 | 4190 (1143 / 1319) | 2 | 200, 1293 | 715 (16.6) | False | 1.00 / 1.00 (20) |
| SummitRouteAudit | 839 (5 / 460) | 78 | 100, 58 | 3 (1.6) | True | 0.86 / 0.16 (20) |
| AWSAccount_null | 603 (136 / 180) | 2 | 100, 138 | 0 (0.0) | True | 1.00 / 1.00 (20) |
| Cloudsploit | 568 (1 / 0) | 34 | not judged | | | |
| config-role-us-west-2 | 360 (3 / 774) | 48 | not judged | | | |
| AWSAccount_AIDAS6VXHZ3PBMIBVP1P2 | 241 (11 / 10) | 1 | not judged | | | |
| service_config-multiaccountsetup.amazona | 210 (205 / 453) | 1 | 100, 109 | 0 (0.0) | True | 1.00 / 1.00 (16) |
| service_support.amazonaws.com | 120 (3 / 40) | 1 | not judged | | | |
| AWSServiceRoleForSupport | 114 (3 / 40) | 5 | 100, 0 | 0 (0.0) | True | 0.99 / 0.99 (2) |

- within 2x budget: 7/8; detection of real stolen-credential events, mean over identities: 0.981 (n=8)

## budget 1.000 per identity-day: judged 10/14

| identity | events (active days / span) | actions | judged from event, days | incidents (per 30d) | within 2x | real stolen-credential events detected: mean / min over checkpoints |
|---|---|---|---|---|---|---|
| service_ec2.amazonaws.com | 44315 (1302 / 1323) | 1 | 100, 1318 | 0 (0.0) | True | 1.00 / 1.00 (20) |
| SecurityMonkey | 16347 (2 / 1) | 74 | not judged | | | |
| service_config.amazonaws.com | 7599 (1198 / 1227) | 1 | 100, 1215 | 1 (0.0) | True | 1.00 / 1.00 (20) |
| service_lambda.amazonaws.com | 5338 (1127 / 1322) | 1 | 100, 1303 | 0 (0.0) | True | 1.00 / 1.00 (20) |
| SecurityMokey | 4522 (2 / 1) | 1 | not judged | | | |
| Level6__2 | 4190 (1143 / 1319) | 2 | 100, 1309 | 731 (16.8) | True | 1.00 / 1.00 (20) |
| SummitRouteAudit | 839 (5 / 460) | 78 | 100, 58 | 3 (1.6) | True | 0.96 / 0.96 (20) |
| AWSAccount_null | 603 (136 / 180) | 2 | 100, 138 | 0 (0.0) | True | 1.00 / 1.00 (20) |
| Cloudsploit | 568 (1 / 0) | 34 | not judged | | | |
| config-role-us-west-2 | 360 (3 / 774) | 48 | not judged | | | |
| AWSAccount_AIDAS6VXHZ3PBMIBVP1P2 | 241 (11 / 10) | 1 | 100, 6 | 0 (0.0) | True | 1.00 / 1.00 (17) |
| service_config-multiaccountsetup.amazona | 210 (205 / 453) | 1 | 100, 109 | 0 (0.0) | True | 1.00 / 1.00 (16) |
| service_support.amazonaws.com | 120 (3 / 40) | 1 | 100, 0 | 0 (0.0) | True | 1.00 / 1.00 (2) |
| AWSServiceRoleForSupport | 114 (3 / 40) | 5 | 100, 0 | 0 (0.0) | True | 1.00 / 1.00 (2) |

- within 2x budget: 10/10; detection of real stolen-credential events, mean over identities: 0.996 (n=10)
