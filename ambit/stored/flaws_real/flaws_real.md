## A. flaws

- events: 17208
- aws_service_origin_events: 464
- external_events: 16744
- sessions: 783
- origins: 649
- origins_per_session_median: 1.0
- events_per_session_q: [1.0, 7.0, 699.7199999999998, 3315.0]
- allowed_actions: 6
- distinct_actions_all: 778
- error_share: 0.9587314859053989
- sessions_ge5: 121
- distinct_actions_per_session_median_ge5: 4.0
- error_share_per_session_median_ge5: 0.9957865168539326
- early_out_share: 0.9669421487603306
- first_out_index_median: 0.0
- stay_share: 0.0
- stay_events_q: None
- stay_actions: []
- stay_duration_h_median: None
- first_action: [('s3:ListBuckets', 439), ('sts:GetCallerIdentity', 127), ('iam:GetUser', 49), ('ec2:DescribeInstances', 23), ('glue:GetDatabases', 16), ('glue:GetResourcePolicy', 16)]
- top_errors: [('AccessDenied', 13049), ('Client.UnauthorizedOperation', 2537), ('ValidationException', 201), ('ForbiddenException', 80)]
- top_allowed_actions: [('sts:GetCallerIdentity', 665), ('dynamodb:DescribeEndpoints', 16), ('signin:ConsoleLogin', 5), ('s3:GetBucketPolicy', 3), ('s3:GetBucketLocation', 1), ('s3:GetBucketVersioning', 1)]
- sessions_all_events_stay: 0.070242656449553
- years: {'2017': 308, '2018': 990, '2019': 1407, '2020': 14039}

## A. aws:ec2-instance

- events: 2611
- aws_service_origin_events: 74
- external_events: 2537
- sessions: 118
- origins: 109
- origins_per_session_median: 1.0
- events_per_session_q: [3.0, 9.299999999999997, 621.1199999999992, 1070.0]
- allowed_actions: 4
- distinct_actions_all: 684
- error_share: 0.9306267244777296
- sessions_ge5: 38
- distinct_actions_per_session_median_ge5: 4.0
- error_share_per_session_median_ge5: 0.75
- early_out_share: 1.0
- first_out_index_median: 0.0
- stay_share: 0.0
- stay_events_q: None
- stay_actions: []
- stay_duration_h_median: None
- first_action: [('s3:ListBuckets', 65), ('sts:GetCallerIdentity', 31), ('iam:GetUser', 4), ('ec2:DescribeInstances', 3), ('iam:GetAccountAuthorizationDetails', 2), ('glue:GetCatalogImportStatus', 2)]
- top_errors: [('AccessDenied', 1944), ('Client.UnauthorizedOperation', 354), ('ValidationException', 30), ('ForbiddenException', 15)]
- top_allowed_actions: [('sts:GetCallerIdentity', 169), ('dynamodb:DescribeEndpoints', 3), ('elasticbeanstalk:ListAvailableSolutionStacks', 2), ('route53:GetCheckerIpRanges', 2)]
- sessions_all_events_stay: 0.06779661016949153
- years: {'2019': 228, '2020': 2309}

## B. per identity (>= 100 events)

| identity | events | active days / span | actions | new action share (last 20%) | new (a, r) share | most frequent action (share) | level per hour | k* 1h (30d) | type |
|---|---|---|---|---|---|---|---|---|---|
| backup | 915834 | 1220 / 1333 | 1041 | 0.0443 | 0.2040 | RunInstances (0.78) | 360 | 2 | periodic |
| level6 | 905082 | 897 / 1319 | 910 | 0.0071 | 0.0216 | RunInstances (0.79) | 9016 | 1 | periodic |
| service_ec2.amazonaws.com | 44315 | 1302 / 1323 | 1 | 0.0000 | 0.0000 | AssumeRole (1.00) | 1 | 3 | periodic |
| flaws | 17208 | 471 / 1316 | 726 | 0.0282 | 0.0320 | ListBuckets (0.07) | 1 | 4 | periodic |
| SecurityMonkey | 16347 | 2 / 1 | 74 | 0.0000 | 0.0000 | ListEntitiesForPolicy (0.18) | nan | nan | no baseline |
| arn_aws_iam__811596193553_root | 10997 | 70 / 1333 | 266 | 0.1691 | 0.2618 | GetStages (0.06) | nan | nan | unknown |
| service_config.amazonaws.com | 7599 | 1198 / 1227 | 1 | 0.0000 | 0.0000 | AssumeRole (1.00) | 1 | 6 | periodic |
| service_lambda.amazonaws.com | 5338 | 1127 / 1322 | 1 | 0.0000 | 0.0000 | AssumeRole (1.00) | 2 | 6 | periodic |
| SecurityMokey | 4522 | 2 / 1 | 1 | 0.0000 | 0.0000 | AssumeRole (1.00) | nan | nan | no baseline |
| Level6__2 | 4190 | 1143 / 1319 | 2 | 0.0000 | 0.0000 | CreateLogStream (1.00) | 1 | 6 | periodic |
| aws_ec2-instance | 2611 | 88 / 590 | 633 | 0.0612 | 0.0784 | ListBuckets (0.09) | 2 | 3 | periodic |
| AWSAccount_ | 1125 | 47 / 53 | 20 | 0.0000 | 0.0000 | GetBucketLocation (0.08) | nan | nan | unknown |
| SummitRouteAudit | 839 | 5 / 460 | 78 | 0.8452 | 0.8452 | DescribeLoadBalancers (0.04) | nan | nan | no baseline |
| AWSAccount_null | 603 | 136 / 180 | 2 | 0.0000 | 0.0000 | SharedSnapshotVolumeCr (0.92) | 1 | 11 | event-driven |
| Cloudsploit | 568 | 1 / 0 | 34 | 0.0000 | 0.0000 | DescribeConfigurationR (0.06) | nan | nan | no baseline |
| AWSAccount_372138444324 | 371 | 2 / 13 | 7 | 0.0000 | 0.0000 | GetBucketPolicy (0.15) | nan | nan | no baseline |
| config-role-us-west-2 | 360 | 3 / 774 | 48 | 0.1111 | 0.1111 | GetBucketLocation (0.08) | nan | nan | no baseline |
| AWSAccount_AIDAS6VXHZ3PBMIBVP1P2 | 241 | 11 / 10 | 1 | 0.0000 | 0.0000 | AssumeRole (1.00) | nan | nan | no baseline |
| service_config-multiaccountsetup.amazonaws.c | 210 | 205 / 453 | 1 | 0.0000 | 0.0000 | AssumeRole (1.00) | 1 | 2 | periodic |
| piper | 143 | 7 / 505 | 38 | 0.4138 | 0.6207 | ListAccessKeys (0.11) | nan | nan | no baseline |
| service_support.amazonaws.com | 120 | 3 / 40 | 1 | 0.0000 | 0.0000 | AssumeRole (1.00) | nan | nan | no baseline |
| AWSServiceRoleForSupport | 114 | 3 / 40 | 5 | 0.0000 | 0.0000 | DescribeInstances (0.82) | nan | nan | no baseline |