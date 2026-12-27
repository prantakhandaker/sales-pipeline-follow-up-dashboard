-- Follow-up flag and reason must match the business definition.
select opportunity_id
from {{ ref('fct_sales_pipeline_health') }}
where requires_follow_up is distinct from coalesce(
        is_eligible_active
        and (
            is_stale
            or overdue_task_count > 0
            or not coalesce(days_since_last_task_activity <= {{ var('recent_follow_up_window_days') }}, false)
        ),
        false
      )
   or (requires_follow_up and follow_up_reason is null)
   or (not requires_follow_up and follow_up_reason is not null)