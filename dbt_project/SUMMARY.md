# Sales Pipeline Follow-up Dashboard: Summary

## Model design and grain

The project loads four CSV seeds into staging views, which clean and cast the data. Two intermediate views select each opportunity's latest stage and aggregate its tasks. The final table, `fct_sales_pipeline_health`, left joins these to the opportunities and sales people. Its grain is **one row per opportunity** (20 rows), including ineligible opportunities. The semantic model defines five metrics, and an exposure documents the dashboard's lineage.

## Assumptions

- The reporting date is **2026-08-20**, the latest date in the data, and can be changed through the `reporting_date` variable. Days are measured as calendar-day differences. An opportunity is stale after more than 14 days; activity within 0–14 days is recent.
- If two stage changes have the same timestamp, the highest `stage_event_id` is the latest (OPP-020 is Negotiation).
- Recent follow-up uses the latest completed task. Only opportunities with no completed tasks fall back to the latest task creation date. No tasks means no recent follow-up.
- Tasks without an opportunity are excluded. Opportunities with missing owners remain in the mart and are ineligible. Unknown stages map to `unknown`. Missing amounts contribute zero to amount metrics but still count as opportunities.
- Stale pipeline rate is stale pipeline amount divided by eligible active pipeline amount.

## Validation

- `dbt build --profiles-dir .`: PASS=18, WARN=0, ERROR=0. All six tests passed: unique and not-null on `opportunity_id`, accepted values on `pipeline_category`, and three business tests for eligibility, staleness, and follow-up.
- `mf validate-configs`: 0 errors and 0 warnings.
- `mf query` for all five metrics: eligible pipeline **1,070,000**, stale pipeline **739,000**, **6** stale opportunities, stale rate **69.1%**, and pipeline requiring follow-up **849,000**. A second query by team lead also succeeded. Results match the dashboard and an independent calculation. See `validation_log.md`.

## Limitations and follow-up

The mart is a snapshot for one reporting date; daily snapshots would allow trend analysis. Sales Operations should correct the missing owner (E404), the unmapped Discovery stage, the missing amount, and the unlinked tasks. The dashboard is a static HTML file that must be regenerated after each build.
