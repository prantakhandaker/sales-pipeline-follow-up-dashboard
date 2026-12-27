with stage_history as (

    select * from {{ ref('stg_opportunity_stage_history') }}

),

ranked as (

    select
        *,
        -- stage_event_id breaks ties when two stage changes share the same timestamp
        row_number() over (
            partition by opportunity_id
            order by stage_changed_at desc, stage_event_id desc
        ) as stage_recency_rank,
        count(*) over (partition by opportunity_id) as stage_change_count
    from stage_history

)

select
    opportunity_id,
    stage_event_id     as latest_stage_event_id,
    stage_name         as latest_stage,
    stage_changed_at   as latest_stage_changed_at,
    stage_change_count,
    case
        when stage_name in ('New', 'Qualified', 'Proposal', 'Negotiation') then 'active'
        when stage_name = 'On Hold' then 'on_hold'
        when stage_name = 'Closed Won' then 'won'
        when stage_name = 'Closed Lost' then 'lost'
        else 'unknown'
    end                as pipeline_category
from ranked
where stage_recency_rank = 1
