with tasks as (

    select * from {{ ref('stg_crm_tasks') }}
    where opportunity_id is not null

),

flagged as (

    select
        *,
        task_status = 'Completed' as is_completed,
        task_status <> 'Completed' as is_open,
        task_status <> 'Completed'
            and task_due_date is not null
            and task_due_date < cast('{{ var("reporting_date") }}' as date) as is_overdue
    from tasks

),

aggregated as (

    select
        opportunity_id,
        count(*)                                                as task_count,
        count(*) filter (where is_open)                         as open_task_count,
        count(*) filter (where is_overdue)                      as overdue_task_count,
        count(*) filter (where is_completed)                    as completed_task_count,
        max(task_completed_at) filter (where is_completed)      as last_task_completed_at,
        max(task_created_at)                                    as last_task_created_at
    from flagged
    group by opportunity_id

)

select
    *,
    -- Completion is the follow-up signal; fall back to task creation only when nothing was ever completed
    case
        when completed_task_count > 0 then last_task_completed_at
        else last_task_created_at
    end as latest_task_activity_at,
    case
        when completed_task_count > 0 then 'last_task_completed'
        else 'last_task_created'
    end as latest_task_activity_source
from aggregated
