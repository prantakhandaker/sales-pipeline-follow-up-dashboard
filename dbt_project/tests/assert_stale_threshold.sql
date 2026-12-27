-- Only eligible opportunities with more than 14 days in the current stage are stale.
select opportunity_id, days_in_current_stage, is_stale
from {{ ref('fct_sales_pipeline_health') }}
where is_stale is distinct from coalesce(
    is_eligible_active and days_in_current_stage > {{ var('stale_threshold_days') }},
    false
)