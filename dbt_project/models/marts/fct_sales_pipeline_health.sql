{% set stale_threshold_days = var('stale_threshold_days') %}
{% set recent_window_days = var('recent_follow_up_window_days') %}

with opportunities as (

    select * from {{ ref('stg_crm_opportunities') }}

),

sales_people as (

    select * from {{ ref('stg_sales_people') }}

),

latest_stage as (

    select * from {{ ref('int_opportunity_latest_stage') }}

),

task_summary as (

    select * from {{ ref('int_opportunity_task_summary') }}

),

joined as (

    select
        o.opportunity_id,
        o.opportunity_name,
        o.owner_id,
        sp.employee_name                                    as owner_name,
        sp.employee_role                                    as owner_role,
        coalesce(sp.is_active, false)                       as owner_is_active,
        sp.employee_id is not null                          as owner_found_in_directory,
        sp.team_lead,
        ls.latest_stage,
        coalesce(ls.pipeline_category, 'unknown')           as pipeline_category,
        o.amount,
        o.opportunity_created_at,
        o.is_test_record,
        ls.latest_stage_changed_at,
        coalesce(ls.stage_change_count, 0)                  as stage_change_count,
        date_diff('day', cast(ls.latest_stage_changed_at as date), cast('{{ var("reporting_date") }}' as date))
                                                            as days_in_current_stage,
        coalesce(ts.task_count, 0)                          as task_count,
        coalesce(ts.open_task_count, 0)                     as open_task_count,
        coalesce(ts.overdue_task_count, 0)                  as overdue_task_count,
        coalesce(ts.completed_task_count, 0)                as completed_task_count,
        ts.latest_task_activity_at,
        ts.latest_task_activity_source,
        date_diff('day', cast(ts.latest_task_activity_at as date), cast('{{ var("reporting_date") }}' as date))
                                                            as days_since_last_task_activity
    from opportunities as o
    left join sales_people as sp
        on o.owner_id = sp.employee_id
    left join latest_stage as ls
        on o.opportunity_id = ls.opportunity_id
    left join task_summary as ts
        on o.opportunity_id = ts.opportunity_id

),

eligibility as (

    select
        *,
        (
            not is_test_record
            and owner_is_active
            and owner_role in ('Sales Representative', 'Sales Manager')
            and pipeline_category = 'active'
        )                                                   as is_eligible_active
    from joined

),

flags as (

    select
        *,
        is_eligible_active
            and coalesce(days_in_current_stage > {{ stale_threshold_days }}, false)
                                                            as is_stale,
        overdue_task_count > 0                              as has_overdue_tasks,
        -- No task activity at all counts as no recent follow-up
        coalesce(days_since_last_task_activity <= {{ recent_window_days }}, false)
                                                            as has_recent_follow_up
    from eligibility

),

final as (

    select
        *,
        is_eligible_active
            and (is_stale or has_overdue_tasks or not has_recent_follow_up)
                                                            as requires_follow_up
    from flags

)

select
    opportunity_id,
    opportunity_name,
    owner_id,
    owner_name,
    owner_role,
    owner_is_active,
    owner_found_in_directory,
    team_lead,
    latest_stage,
    pipeline_category,
    amount,
    opportunity_created_at,
    is_test_record,
    latest_stage_changed_at,
    stage_change_count,
    days_in_current_stage,
    is_eligible_active,
    is_stale,
    task_count,
    open_task_count,
    overdue_task_count,
    completed_task_count,
    has_overdue_tasks,
    latest_task_activity_at,
    latest_task_activity_source,
    days_since_last_task_activity,
    has_recent_follow_up,
    requires_follow_up,
    case
        when requires_follow_up then concat_ws(
            '; ',
            case when is_stale then 'Stale: ' || days_in_current_stage || ' days in stage' end,
            case when has_overdue_tasks then overdue_task_count || ' overdue task(s)' end,
            case when not has_recent_follow_up then 'No recent follow-up' end
        )
    end                                                     as follow_up_reason,
    case
        when not is_eligible_active then 'Not eligible'
        when requires_follow_up then 'Requires follow-up'
        else 'On track'
    end                                                     as follow_up_status,
    cast('{{ var("reporting_date") }}' as date)                                  as reporting_date
from final
