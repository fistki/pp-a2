## budget 0.143: common set = 19 identities judged by full
| variant | own judged | incidents | expl. share | within 2b before / after | scen (n) | foreign (n) |
|---|---|---|---|---|---|---|
| full | 19 | 99 | 0.38 | 18/19 / 19/19 | 0.855 (11) | 0.824 (18) |
| act_only | 20 | 38 | 0.32 | 18/19 / 19/19 | 0.535 (11) | 0.069 (18) |
| verbatim | 19 | 1784 | 0.12 | 10/19 / 12/19 | 0.795 (11) | 0.803 (18) |
| freq | 19 | 2311 | 0.02 | 13/19 / 15/19 | 0.904 (11) | 0.839 (18) |
| merged | 20 | 233 | 0.24 | 15/19 / 17/19 | 0.850 (11) | 0.826 (18) |
| excl | 19 | 967 | 0.06 | 15/19 / 15/19 | 0.869 (11) | 0.835 (18) |

## budget 1.000: common set = 20 identities judged by full
| variant | own judged | incidents | expl. share | within 2b before / after | scen (n) | foreign (n) |
|---|---|---|---|---|---|---|
| full | 20 | 487 | 0.23 | 19/20 / 19/20 | 0.879 (11) | 0.916 (20) |
| act_only | 20 | 67 | 0.39 | 20/20 / 20/20 | 0.551 (11) | 0.072 (20) |
| verbatim | 20 | 2449 | 0.11 | 17/20 / 18/20 | 0.845 (11) | 0.890 (20) |
| freq | 20 | 3712 | 0.03 | 17/20 / 18/20 | 0.931 (11) | 0.924 (20) |
| merged | 20 | 1099 | 0.14 | 19/20 / 19/20 | 0.876 (11) | 0.901 (20) |
| excl | 20 | 2375 | 0.10 | 17/20 / 18/20 | 0.895 (11) | 0.986 (20) |

## uniform 0.1% per event: judged 13 identities
| system on the uniform set | incidents | expl. share | scen (n) | foreign (n) |
|---|---|---|---|---|
| uniform 0.1% | 1922 | 0.08 | 0.890 (11) | 0.946 (13) |
| full 1/7 | 76 | 0.45 | 0.855 (11) | 0.834 (13) |
| full 1 | 452 | 0.24 | 0.879 (11) | 0.929 (13) |

## per identity: events per day (n / span), alerts per 30 days after attribution, foreign-target detection
| identity | events/day | uniform | full 1/7 | full 1 | foreign uniform / 1/7 / 1 |
|---|---|---|---|---|---|
| app-platform-role | 20586.0 | 100.9 | 2.0 | 11.8 | 0.96 / 0.65 / 0.76 |
| service-role-ecs | 9878.3 | 94.0 | 1.6 | 21.6 | 1.00 / 0.99 / 1.00 |
| admin-sso-role | 2947.8 | 1.2 | 0.4 | 1.2 | 1.00 / 1.00 / 1.00 |
| secaudit-role-b | 2576.2 | 10.6 | 0.6 | 3.9 | 0.75 / 0.05 / 0.42 |
| service-role-autoscaling | 242.3 | 0.4 | 0.3 | 0.5 | 0.96 / 0.54 / 1.00 |
| ecs-task-exec-role | 191.6 | 0.0 | 0.0 | 0.1 | 0.99 / 1.00 / 1.00 |
| analytics-lambda-role | 159.9 | 0.3 | 0.2 | 0.2 | 1.00 / 1.00 / 1.00 |
| secaudit-role | 480.8 | 0.0 | 0.0 | 0.0 | 1.00 / 1.00 / 1.00 |
| marketplace-lambda-role | 171.2 | 0.0 | 1.5 | 7.3 | 0.98 / 1.00 / 1.00 |
| service-role-devopsguru | 71.9 | 0.0 | 0.0 | 0.0 | 1.00 / 1.00 / 1.00 |
| service-role-eks | 97.4 | 0.0 | 0.0 | 141.1 | 0.83 / 0.83 / 1.00 |
| secaudit-admin | 110.1 | 0.6 | 0.0 | 2.6 | 0.87 / 0.84 / 0.90 |
| logproc-lambda-role | 119.3 | 0.0 | 0.0 | 0.0 | 0.94 / 0.95 / 1.00 |
| backend-codedeploy-role | 66.6 | -- | 0.0 | 5.1 | -- / -- / 1.00 |
| service-role-sso | 5.5 | -- | 0.0 | 0.3 | -- / 0.00 / 0.25 |
| service-role-elb | 0.9 | -- | 1.7 | 2.0 | -- / 1.00 / 1.00 |
| marketplace-resolve-role-1 | 1.8 | -- | -- | 1.5 | -- / -- / 1.00 |
| monitoring-role-rds | 0.6 | -- | 0.3 | 0.3 | -- / 1.00 / 1.00 |
| marketplace-resolve-role-t | 3.5 | -- | 5.0 | 5.0 | -- / 1.00 / 1.00 |
| service-role-rds | 0.4 | -- | 0.0 | 0.0 | -- / 1.00 / 1.00 |
| ec2-instance-role | 0.3 | -- | -- | -- | -- / -- / -- |
| apigw-logs-role | 0.6 | -- | -- | -- | -- / -- / -- |
