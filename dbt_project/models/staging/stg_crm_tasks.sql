with source as (

    select * from {{ ref('src_crm_tasks') }}

)

select
    trim(task_id)                       as task_id,
    nullif(trim(opportunity_id), '')    as opportunity_id,
    trim(task_status)                   as task_status,
    cast(created_at as timestamp)       as task_created_at,
    cast(due_date as date)              as task_due_date,
    cast(completed_at as timestamp)     as task_completed_at
from source
