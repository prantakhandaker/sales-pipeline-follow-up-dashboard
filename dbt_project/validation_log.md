# Validation log

Environment: dbt-core 1.12.8, dbt-duckdb 1.12.0, dbt-metricflow 0.16.0. Reporting date: 2026-08-20.

## `dbt build --profiles-dir .`

Exit code: 0

```text
14:30:19  Running with dbt=1.12.8
14:30:22  Registered adapter: duckdb=1.12.0
14:30:26  Unable to do partial parsing because a project config has changed
14:30:45  Found 8 models, 6 data tests, 4 seeds, 1 exposure, 5 metrics, 530 macros, 1 semantic model
14:30:45
14:30:45  Concurrency: 4 threads (target='dev')
14:30:45
14:30:47  4 of 19 OK loaded seed file main.src_opportunity_stage_history ................. [INSERT 41 in 1.24s]
14:30:47  3 of 19 OK loaded seed file main.src_crm_tasks ................................. [INSERT 28 in 1.25s]
14:30:47  1 of 19 OK created sql table model main.metricflow_time_spine .................. [OK 1095 in 1.26s]
14:30:47  2 of 19 OK loaded seed file main.src_crm_opportunities ......................... [INSERT 20 in 1.24s]
14:30:47  5 of 19 OK loaded seed file main.src_sales_people .............................. [INSERT 13 in 0.41s]
14:30:47  6 of 19 OK created sql view model main.stg_opportunity_stage_history ........... [OK in 0.47s]
14:30:47  7 of 19 OK created sql view model main.stg_crm_tasks ........................... [OK in 0.49s]
14:30:47  8 of 19 OK created sql view model main.stg_crm_opportunities ................... [OK in 0.48s]
14:30:48  9 of 19 OK created sql view model main.stg_sales_people ........................ [OK in 0.36s]
14:30:48  11 of 19 OK created sql view model main.int_opportunity_task_summary ........... [OK in 0.33s]
14:30:48  10 of 19 OK created sql view model main.int_opportunity_latest_stage ........... [OK in 0.36s]
14:30:48  12 of 19 OK created sql table model main.fct_sales_pipeline_health ............. [OK 20 in 0.28s]
14:30:48  13 of 19 NO-OP exposure sales_pipeline_follow_up_dashboard ..................... [NO-OP in 0.00s]
14:30:49  14 of 19 PASS accepted_values_fct_sales_pipeline_health_pipeline_category__active__on_hold__won__lost__unknown  [PASS in 0.56s]
14:30:49  16 of 19 PASS assert_follow_up_reason_consistent ............................... [PASS in 0.60s]
14:30:49  15 of 19 PASS assert_eligibility_rules ......................................... [PASS in 0.62s]
14:30:49  17 of 19 PASS assert_stale_threshold ........................................... [PASS in 0.51s]
14:30:49  18 of 19 PASS not_null_fct_sales_pipeline_health_opportunity_id ................ [PASS in 0.21s]
14:30:49  19 of 19 PASS unique_fct_sales_pipeline_health_opportunity_id .................. [PASS in 0.15s]
14:30:49
14:30:49  Finished running 1 exposure, 4 seeds, 2 table models, 6 data tests, 6 view models in 0 hours 0 minutes and 4.34 seconds (4.34s).
14:30:50
14:30:50  Completed successfully
14:30:50
14:30:50  Done. PASS=18 WARN=0 ERROR=0 SKIP=0 NO-OP=1 REUSED=0 TOTAL=19
```

## `mf validate-configs`

Exit code: 0

```text
(To see warnings and future-errors, run again with flag `--show-all`)

v 🎉 Successfully parsed manifest from dbt project

v 🎉 Successfully validated the semantics of built manifest (ERRORS: 0, FUTURE_ERRORS: 0, WARNINGS: 0)

v 🎉 Successfully validated semantic models against data warehouse (ERRORS: 0, FUTURE_ERRORS: 0, WARNINGS: 0)

v 🎉 Successfully validated dimensions against data warehouse (ERRORS: 0, FUTURE_ERRORS: 0, WARNINGS: 0)

v 🎉 Successfully validated entities against data warehouse (ERRORS: 0, FUTURE_ERRORS: 0, WARNINGS: 0)

v 🎉 Successfully validated measures against data warehouse (ERRORS: 0, FUTURE_ERRORS: 0, WARNINGS: 0)

v 🎉 Successfully validated metrics against data warehouse (ERRORS: 0, FUTURE_ERRORS: 0, WARNINGS: 0)
```

## `mf query --metrics "eligible_active_pipeline_amount,stale_pipeline_amount,stale_opportunity_count,stale_pipeline_rate,pipeline_requiring_follow_up_amount"`

Exit code: 0

```text
v Success 🦄 - query completed after 0.36 seconds
  eligible_active_pipeline_amount    stale_pipeline_amount    stale_opportunity_count    stale_pipeline_rate    pipeline_requiring_follow_up_amount
---------------------------------  -----------------------  -------------------------  ---------------------  -------------------------------------
                         1.07e+06                   739000                          6               0.690654                                 849000
```

## `mf query --metrics "stale_pipeline_amount,stale_pipeline_rate,pipeline_requiring_follow_up_amount" --group-by opportunity__team_lead --order opportunity__team_lead`

Exit code: 0

```text
v Success 🦄 - query completed after 0.36 seconds
opportunity__team_lead      stale_pipeline_amount    stale_pipeline_rate    pipeline_requiring_follow_up_amount
------------------------  -----------------------  ---------------------  -------------------------------------
Casey Nguyen                                59000               0.349112                                 169000
Jordan Smith                               345000               0.778781                                 345000
Morgan Lee                                 335000               0.731441                                 335000
```
