-- Eligibility must match all four business rules.
select opportunity_id
from {{ ref('fct_sales_pipeline_health') }}
where is_eligible_active is distinct from coalesce(
    not is_test_record
    and owner_is_active
    and owner_role in ('Sales Representative', 'Sales Manager')
    and pipeline_category = 'active',
    false
)