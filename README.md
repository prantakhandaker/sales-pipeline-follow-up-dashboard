# Sales Pipeline Follow-up Dashboard

A dbt and DuckDB project that helps Sales Operations identify active sales opportunities that need follow-up. It combines CRM opportunities, sales ownership, stage history, and CRM tasks into one governed dataset, defines reusable metrics with MetricFlow, and generates a one-page dashboard.

![Sales Pipeline Follow-up Dashboard](docs/dashboard.png)

- [Interactive dashboard (HTML)](dashboard.html): download the file and open it in a browser. GitHub displays HTML as source code.
- [Dashboard (PDF)](dashboard.pdf)
- [One-page summary (PDF)](SUMMARY.pdf)
- [Validation log](dbt_project/validation_log.md)

## Results

As of the reporting date **2026-08-20**:

| Metric | Definition | Result |
|---|---|---|
| Eligible active pipeline amount | Sum of amounts where `is_eligible_active` is true | $1,070,000 |
| Stale pipeline amount | Sum of amounts where `is_stale` is true | $739,000 |
| Stale opportunity count | Count of opportunities where `is_stale` is true | 6 |
| Stale pipeline rate | Stale pipeline amount / eligible active pipeline amount | 69.1% |
| Pipeline requiring follow-up amount | Sum of amounts where `requires_follow_up` is true | $849,000 |

Missing amounts contribute zero to the amount metrics. The dashboard uses the same definitions as the semantic metrics.

## Data and model design

The four input files are dbt seeds in `dbt_project/seeds/`:

| Seed | Contents |
|---|---|
| `src_crm_opportunities.csv` | Opportunities, owners, amounts, creation dates, and test-record flags |
| `src_sales_people.csv` | Employee names, roles, team leads, and active status |
| `src_opportunity_stage_history.csv` | Stage changes for each opportunity |
| `src_crm_tasks.csv` | CRM tasks, statuses, due dates, and completion times |

```mermaid
flowchart LR
    seeds[CSV seeds] --> staging[Staging views]
    staging --> latest[int_opportunity_latest_stage]
    staging --> tasks[int_opportunity_task_summary]
    staging --> mart[fct_sales_pipeline_health]
    latest --> mart
    tasks --> mart
    mart --> semantic[Semantic model and metrics]
    mart --> dashboard[Sales Pipeline Follow-up Dashboard]
```

1. **Staging:** casts, trims, and renames the source columns.
2. **Intermediate:** `int_opportunity_latest_stage` selects the latest stage and derives the pipeline category. `int_opportunity_task_summary` aggregates tasks per opportunity.
3. **Mart:** `fct_sales_pipeline_health` left joins the intermediate models and sales people to the opportunities. Its grain is **one row per opportunity**, with 20 rows in the supplied data.
4. **Semantic layer:** the semantic model and five metrics are defined in [`dbt_project/models/marts/_marts.yml`](dbt_project/models/marts/_marts.yml). The primary entity is `opportunity`, and the default time dimension is `opportunity_created_at`.
5. **Exposure:** [`dbt_project/models/exposures.yml`](dbt_project/models/exposures.yml) links the dashboard to the final mart in dbt lineage.

## Business rules

- **Pipeline category:** New, Qualified, Proposal, and Negotiation are `active`; On Hold is `on_hold`; Closed Won is `won`; Closed Lost is `lost`. Any other stage, or no stage history, is `unknown`.
- **Latest stage:** the most recent stage change is used. If timestamps are equal, the highest `stage_event_id` wins.
- **Eligible active opportunity:** not a test record, owned by an active Sales Representative or Sales Manager, and in the `active` pipeline category.
- **Stale:** eligible and more than 14 days since the latest stage change.
- **Open and overdue tasks:** a task is open if its status is not `Completed`. It is overdue if it is open and has a due date before the reporting date.
- **Recent follow-up:** the latest completed task is within 14 days. If no task has been completed, the latest task creation date is used instead.
- **Requires follow-up:** eligible, and at least one of the following: stale, has an overdue task, or has no recent follow-up.

Tasks that are not linked to an opportunity are excluded from task aggregation. Opportunities whose owner is missing from the sales directory remain in the mart and are marked ineligible.

## Getting started

Requires Python 3.13 (the version used to build this project). No cloud account or database server is needed.

### Windows (PowerShell)

```powershell
git clone https://github.com/prantakhandaker/sales-pipeline-follow-up-dashboard.git
cd sales-pipeline-follow-up-dashboard/dbt_project

py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

$env:DBT_PROFILES_DIR = (Get-Location).Path
$env:DBT_PROJECT_DIR = (Get-Location).Path

dbt build --profiles-dir .
python dashboard/build_dashboard.py
```

### macOS / Linux

```bash
git clone https://github.com/prantakhandaker/sales-pipeline-follow-up-dashboard.git
cd sales-pipeline-follow-up-dashboard/dbt_project

python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export DBT_PROFILES_DIR="$PWD"
export DBT_PROJECT_DIR="$PWD"

dbt build --profiles-dir .
python dashboard/build_dashboard.py
```

`dbt build` loads the seeds, creates the models, and runs all tests in a local DuckDB file, `dbt_project/sales_pipeline.duckdb`. The dashboard script writes `dbt_project/dashboard/sales_pipeline_dashboard.html`, which can be opened directly in a browser. The files at the repository root are the submitted versions and are not overwritten by this script.

### Change the reporting date

The default reporting date is set in `dbt_project/dbt_project.yml`. To override it:

```bash
dbt build --profiles-dir . --vars "{reporting_date: '2026-09-01'}"
python dashboard/build_dashboard.py
```

The same file also contains the 14-day thresholds for stale opportunities and recent follow-up.

## Validation and documentation

Run these commands from `dbt_project` with the virtual environment activated:

```bash
dbt test --profiles-dir .
mf validate-configs
mf query --metrics "eligible_active_pipeline_amount,stale_pipeline_amount,stale_opportunity_count,stale_pipeline_rate,pipeline_requiring_follow_up_amount"
mf query --metrics "stale_pipeline_amount,stale_pipeline_rate" --group-by opportunity__team_lead
dbt docs generate --profiles-dir .
dbt docs serve --profiles-dir .
```

The project has six data tests on the final mart:

- `unique` and `not_null` on `opportunity_id`, to verify the grain.
- `accepted_values` on `pipeline_category`.
- Three custom tests for eligibility, staleness, and follow-up rules.

The latest recorded run passed all six tests with no warnings or errors. MetricFlow configuration validation also completed with no errors or warnings. See the [validation log](dbt_project/validation_log.md) for details.

### Troubleshooting

- If PowerShell prevents activation of the virtual environment, call `.\.venv\Scripts\python.exe` directly instead of `python`.
- If Windows blocks the `dbt.exe` or `mf.exe` launchers, use these equivalents:
  - dbt: `python -c "from dbt.cli.main import cli; cli()" build --profiles-dir .`
  - MetricFlow: `python -c "from dbt_metricflow.cli.main import cli; cli()" validate-configs`

## Repository structure

```text
.
├── README.md
├── dashboard.html              # Submitted interactive dashboard
├── dashboard.pdf               # Submitted dashboard PDF
├── SUMMARY.pdf                 # One-page submission summary
├── docs/
│   └── dashboard.png           # Dashboard preview
└── dbt_project/
    ├── dbt_project.yml         # dbt configuration and variables
    ├── profiles.yml            # Local DuckDB connection
    ├── requirements.txt
    ├── seeds/                  # Input CSV files and column types
    ├── models/
    │   ├── staging/            # Cleaned source models
    │   ├── intermediate/       # Latest stage and task summaries
    │   ├── marts/              # Final mart, semantic model, and metrics
    │   ├── utilities/          # Time spine for MetricFlow
    │   └── exposures.yml       # Dashboard lineage
    ├── tests/                  # Business-rule tests
    ├── dashboard/
    │   └── build_dashboard.py  # Dashboard generator
    ├── SUMMARY.md
    └── validation_log.md
```

## Limitations

The mart is a snapshot for a single reporting date. Daily snapshots would be needed to track changes over time. The dashboard is static and should be regenerated after rebuilding the models. See the [summary](dbt_project/SUMMARY.md) for assumptions and recommended follow-up work.
