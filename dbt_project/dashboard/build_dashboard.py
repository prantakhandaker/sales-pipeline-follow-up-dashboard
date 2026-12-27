"""Build the one-page Sales Pipeline Follow-up dashboard as a self-contained HTML file.

Reads main.fct_sales_pipeline_health from the local DuckDB file produced by `dbt build`.
Every KPI uses the same filter as the matching dbt semantic-layer metric
(see models/marts/_marts.yml), so dashboard numbers reconcile with `mf query`.

Usage (from the dbt project root):
    .venv\\Scripts\\python.exe dashboard\\build_dashboard.py
"""

from __future__ import annotations

import html
from pathlib import Path

import duckdb
import plotly.graph_objects as go
from plotly.subplots import make_subplots

PROJECT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_DIR / "sales_pipeline.duckdb"
OUTPUT_PATH = Path(__file__).resolve().parent / "sales_pipeline_dashboard.html"
MART = "main.fct_sales_pipeline_health"

STAGE_ORDER = ["New", "Qualified", "Proposal", "Negotiation"]

# Same definitions as the semantic metrics on fct_sales_pipeline_health.
KPI_SQL = f"""
select
    any_value(reporting_date)                                                as reporting_date,
    coalesce(sum(amount) filter (where is_eligible_active), 0)               as eligible_active_pipeline_amount,
    count(*) filter (where is_eligible_active)                               as eligible_active_opportunity_count,
    coalesce(sum(amount) filter (where is_stale), 0)                         as stale_pipeline_amount,
    count(*) filter (where is_stale)                                         as stale_opportunity_count,
    coalesce(sum(amount) filter (where is_stale), 0)
        / nullif(sum(amount) filter (where is_eligible_active), 0)           as stale_pipeline_rate,
    coalesce(sum(amount) filter (where requires_follow_up), 0)               as pipeline_requiring_follow_up_amount,
    count(*) filter (where requires_follow_up)                               as follow_up_opportunity_count
from {MART}
"""

TEAM_LEAD_SQL = f"""
select
    team_lead,
    coalesce(sum(amount) filter (where is_eligible_active), 0)               as eligible_amount,
    coalesce(sum(amount) filter (where is_stale), 0)                         as stale_amount,
    coalesce(sum(amount) filter (where is_stale), 0)
        / nullif(sum(amount) filter (where is_eligible_active), 0)           as stale_rate,
    coalesce(sum(amount) filter (where requires_follow_up), 0)               as follow_up_amount,
    count(*) filter (where requires_follow_up)                               as follow_up_count
from {MART}
where is_eligible_active
group by team_lead
order by stale_amount desc
"""

STAGE_SQL = f"""
select
    latest_stage,
    count(*)                                                                 as opportunity_count,
    coalesce(sum(amount), 0)                                                 as eligible_amount,
    coalesce(sum(amount) filter (where is_stale), 0)                         as stale_amount,
    coalesce(sum(amount) filter (where not is_stale), 0)                     as fresh_amount,
    round(avg(days_in_current_stage), 1)                                     as avg_days_in_stage,
    max(days_in_current_stage)                                               as max_days_in_stage
from {MART}
where is_eligible_active
group by latest_stage
"""

QUEUE_SQL = f"""
select
    opportunity_id,
    opportunity_name,
    owner_name,
    team_lead,
    latest_stage,
    amount,
    days_in_current_stage,
    open_task_count,
    overdue_task_count,
    days_since_last_task_activity,
    follow_up_reason
from {MART}
where requires_follow_up
order by amount desc nulls last, days_in_current_stage desc
"""

EXCLUDED_ACTIVE_SQL = f"""
select
    count(*)                                                                 as n,
    coalesce(sum(amount), 0)                                                 as amount
from {MART}
where pipeline_category = 'active'
  and not is_test_record
  and not is_eligible_active
"""


def money(value: float | None) -> str:
    if value is None:
        return "n/a"
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:,.2f}M"
    if abs(value) >= 1_000:
        return f"${value / 1_000:,.0f}K"
    return f"${value:,.0f}"


def rows(con: duckdb.DuckDBPyConnection, sql: str) -> list[dict]:
    rel = con.sql(sql)
    cols = rel.columns
    return [dict(zip(cols, r)) for r in rel.fetchall()]


def kpi_card(label: str, value: str, sub: str, accent: str) -> str:
    return f"""
    <div class="kpi" style="border-top-color:{accent}">
      <div class="kpi-label">{html.escape(label)}</div>
      <div class="kpi-value">{html.escape(value)}</div>
      <div class="kpi-sub">{html.escape(sub)}</div>
    </div>"""


def build_team_lead_figure(team_rows: list[dict]) -> go.Figure:
    leads = [r["team_lead"] for r in team_rows]
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(name="Eligible active pipeline", x=leads, y=[r["eligible_amount"] for r in team_rows],
                marker_color="#c7d2fe")
    fig.add_bar(name="Stale pipeline", x=leads, y=[r["stale_amount"] for r in team_rows],
                marker_color="#ef4444")
    fig.add_bar(name="Requiring follow-up", x=leads, y=[r["follow_up_amount"] for r in team_rows],
                marker_color="#f59e0b")
    fig.add_scatter(name="Stale pipeline rate", x=leads, y=[r["stale_rate"] for r in team_rows],
                    mode="lines+markers+text", text=[f"{r['stale_rate']:.0%}" for r in team_rows],
                    textposition="top center", marker=dict(size=10, color="#111827"),
                    line=dict(color="#111827", dash="dot"), secondary_y=True)
    fig.update_layout(barmode="group", title="Team-lead comparison",
                      legend=dict(orientation="h", y=-0.2), margin=dict(t=60, b=40, l=60, r=60),
                      height=420, plot_bgcolor="white")
    fig.update_yaxes(title_text="Amount", tickprefix="$", tickformat="~s", gridcolor="#eef2f7",
                     secondary_y=False)
    fig.update_yaxes(title_text="Stale rate", tickformat=".0%", range=[0, 1.1], showgrid=False,
                     tickvals=[0, 0.25, 0.5, 0.75, 1.0], secondary_y=True)
    return fig


def build_stage_figure(stage_rows: list[dict]) -> go.Figure:
    by_stage = {r["latest_stage"]: r for r in stage_rows}
    stages = [s for s in STAGE_ORDER if s in by_stage]
    data = [by_stage[s] for s in stages]
    labels = [f"<b>{s}</b> ({r['opportunity_count']} opps)" for s, r in zip(stages, data)]
    time_labels = [f"avg {r['avg_days_in_stage']:.0f}d / max {r['max_days_in_stage']}d in stage" for r in data]
    fig = go.Figure()
    fig.add_bar(name="Not stale (<= 14 days in stage)", y=labels, x=[r["fresh_amount"] for r in data],
                orientation="h", marker_color="#10b981")
    fig.add_bar(name="Stale (> 14 days in stage)", y=labels, x=[r["stale_amount"] for r in data],
                orientation="h", marker_color="#ef4444")
    fig.add_scatter(name="Time in stage", y=labels, x=[r["eligible_amount"] for r in data], mode="text",
                    text=time_labels, textposition="middle right", textfont=dict(size=12, color="#374151"),
                    showlegend=False, hoverinfo="skip")
    max_amount = max(r["eligible_amount"] for r in data)
    fig.update_layout(barmode="stack", title="Pipeline bottleneck by current stage",
                      legend=dict(orientation="h", y=-0.2), margin=dict(t=60, b=40, l=140, r=30),
                      height=420, plot_bgcolor="white")
    fig.update_xaxes(title_text="Eligible active pipeline amount", tickprefix="$", tickformat="~s",
                     gridcolor="#eef2f7", range=[0, max_amount * 1.6])
    fig.update_yaxes(autorange="reversed")
    return fig


def queue_table(queue_rows: list[dict]) -> str:
    header = ["Opportunity", "Owner", "Team lead", "Stage", "Amount", "Days in stage",
              "Open tasks", "Overdue tasks", "Days since task activity", "Why follow-up is required"]
    body = []
    for r in queue_rows:
        overdue_cls = ' class="bad"' if r["overdue_task_count"] else ""
        stage_cls = ' class="bad"' if r["days_in_current_stage"] > 14 else ""
        body.append(
            "<tr>"
            f"<td><b>{html.escape(r['opportunity_id'])}</b><br><span class='muted'>{html.escape(r['opportunity_name'])}</span></td>"
            f"<td>{html.escape(r['owner_name'] or 'Unknown')}</td>"
            f"<td>{html.escape(r['team_lead'] or 'Unknown')}</td>"
            f"<td>{html.escape(r['latest_stage'] or 'n/a')}</td>"
            f"<td class='num'>{money(float(r['amount'])) if r['amount'] is not None else '<span class=muted>missing</span>'}</td>"
            f"<td class='num'><span{stage_cls}>{r['days_in_current_stage']}</span></td>"
            f"<td class='num'>{r['open_task_count']}</td>"
            f"<td class='num'><span{overdue_cls}>{r['overdue_task_count']}</span></td>"
            f"<td class='num'>{'' if r['days_since_last_task_activity'] is None else r['days_since_last_task_activity']}</td>"
            f"<td>{html.escape(r['follow_up_reason'])}</td>"
            "</tr>"
        )
    head = "".join(f"<th>{h}</th>" for h in header)
    return f"<table class='queue'><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def main() -> None:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    kpi = rows(con, KPI_SQL)[0]
    team_rows = rows(con, TEAM_LEAD_SQL)
    stage_rows = rows(con, STAGE_SQL)
    queue_rows = rows(con, QUEUE_SQL)
    excluded = rows(con, EXCLUDED_ACTIVE_SQL)[0]
    con.close()

    for r in team_rows + stage_rows:
        for k, v in r.items():
            if hasattr(v, "is_finite"):
                r[k] = float(v)
    for k, v in kpi.items():
        if hasattr(v, "is_finite"):
            kpi[k] = float(v)

    cards = "".join([
        kpi_card("Eligible active pipeline amount", money(kpi["eligible_active_pipeline_amount"]),
                 f"{kpi['eligible_active_opportunity_count']} eligible opportunities", "#6366f1"),
        kpi_card("Stale pipeline amount", money(kpi["stale_pipeline_amount"]),
                 "Eligible, > 14 days in current stage", "#ef4444"),
        kpi_card("Stale pipeline rate", f"{kpi['stale_pipeline_rate']:.1%}",
                 "Stale amount / eligible amount", "#ef4444"),
        kpi_card("Stale opportunity count", f"{kpi['stale_opportunity_count']}",
                 f"of {kpi['eligible_active_opportunity_count']} eligible opportunities", "#ef4444"),
        kpi_card("Pipeline requiring follow-up", money(kpi["pipeline_requiring_follow_up_amount"]),
                 f"{kpi['follow_up_opportunity_count']} opportunities: stale, overdue task or no recent follow-up",
                 "#f59e0b"),
    ])

    stage_by_name = {r["latest_stage"]: r for r in stage_rows}
    proposal = stage_by_name.get("Proposal")
    top_two = queue_rows[:2]
    top_two_amount = sum(float(r["amount"] or 0) for r in top_two)
    worst_lead = max(team_rows, key=lambda r: r["stale_rate"])

    observation_1 = (
        f"<b>Risk: the late-stage pipeline is stalling.</b> {kpi['stale_pipeline_rate']:.0%} of the eligible pipeline "
        f"({money(kpi['stale_pipeline_amount'])} of {money(kpi['eligible_active_pipeline_amount'])}) has not moved stage in over 14 days. "
        + (f"Proposal is the main bottleneck: {money(proposal['stale_amount'])} of its {money(proposal['eligible_amount'])} is stale "
           f"(avg {proposal['avg_days_in_stage']:.0f} days in stage). " if proposal else "")
        + f"The two largest items in the queue ({', '.join(html.escape(r['opportunity_name']) for r in top_two)}) "
        f"account for {money(top_two_amount)} and both have overdue or missing follow-up. "
        f"{html.escape(worst_lead['team_lead'])}'s team has the highest stale rate ({worst_lead['stale_rate']:.0%})."
    )
    observation_2 = (
        f"<b>Recommended action:</b> run a weekly follow-up review using this queue, starting with the stale Proposal "
        f"and Negotiation deals that also carry overdue tasks, and require a dated next step on every eligible deal. "
        f"In parallel, Sales Ops should reassign the {excluded['n']} active-stage opportunities "
        f"({money(float(excluded['amount']))}) that are excluded from the governed pipeline because their owner is inactive, "
        f"missing from the directory (E404) or not in a quota-carrying role, and fix the unmapped 'Discovery' stage."
    )

    team_fig = build_team_lead_figure(team_rows).to_html(full_html=False, include_plotlyjs="inline")
    stage_fig = build_stage_figure(stage_rows).to_html(full_html=False, include_plotlyjs=False)

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Sales Pipeline Follow-up Dashboard</title>
<style>
  body {{ font-family: -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif; margin: 0; background: #f3f4f6; color: #111827; }}
  .wrap {{ max-width: 1400px; margin: 0 auto; padding: 24px; }}
  header {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 16px; }}
  h1 {{ font-size: 24px; margin: 0; }}
  .meta {{ color: #6b7280; font-size: 13px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin-bottom: 16px; }}
  .kpi {{ background: white; border-radius: 8px; padding: 14px 16px; border-top: 4px solid; box-shadow: 0 1px 2px rgba(0,0,0,.06); }}
  .kpi-label {{ font-size: 12px; text-transform: uppercase; letter-spacing: .04em; color: #6b7280; }}
  .kpi-value {{ font-size: 28px; font-weight: 700; margin: 6px 0 4px; }}
  .kpi-sub {{ font-size: 12px; color: #6b7280; }}
  .grid2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 16px; }}
  .panel {{ background: white; border-radius: 8px; padding: 12px 16px; box-shadow: 0 1px 2px rgba(0,0,0,.06); margin-bottom: 16px; }}
  .panel h2 {{ font-size: 16px; margin: 4px 0 10px; }}
  table.queue {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  table.queue th {{ text-align: left; background: #f9fafb; color: #374151; font-weight: 600; padding: 8px; border-bottom: 1px solid #e5e7eb; }}
  table.queue td {{ padding: 8px; border-bottom: 1px solid #f1f5f9; vertical-align: top; }}
  td.num {{ text-align: right; }}
  .muted {{ color: #6b7280; font-size: 12px; }}
  .bad {{ color: #b91c1c; font-weight: 700; }}
  .obs {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
  .obs div {{ background: #fffbeb; border-left: 4px solid #f59e0b; padding: 12px 14px; border-radius: 6px; font-size: 14px; line-height: 1.5; }}
  .obs div.action {{ background: #eef2ff; border-left-color: #6366f1; }}
  footer {{ color: #6b7280; font-size: 12px; margin-top: 8px; }}
  @media screen and (max-width: 1200px) {{
    .grid2, .obs {{ grid-template-columns: 1fr; }}
    .kpis {{ grid-template-columns: repeat(3, 1fr); }}
    header {{ flex-direction: column; gap: 6px; }}
  }}
  @page {{ size: 15in 15.6in; margin: 0; }}
  @media print {{ body {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }} }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>Sales Pipeline Follow-up Dashboard</h1>
    <div class="meta">Reporting date: <b>{kpi['reporting_date']}</b> &nbsp;|&nbsp; Source: dbt mart <code>fct_sales_pipeline_health</code></div>
  </header>

  <div class="kpis">{cards}</div>

  <div class="grid2">
    <div class="panel">{team_fig}</div>
    <div class="panel">{stage_fig}</div>
  </div>

  <div class="panel">
    <h2>Follow-up queue ({len(queue_rows)} opportunities, sorted by amount)</h2>
    {queue_table(queue_rows)}
  </div>

  <div class="panel">
    <h2>Observations</h2>
    <div class="obs">
      <div>{observation_1}</div>
      <div class="action">{observation_2}</div>
    </div>
  </div>

  <footer>
    Definitions match the dbt semantic-layer metrics: eligible = not a test record, active owner with role Sales Representative
    or Sales Manager, pipeline category active. Stale = eligible and latest stage change more than 14 days before the reporting date.
    Requires follow-up = eligible and (stale, or at least one overdue task, or no completed task in the last 14 days; when nothing was
    ever completed, the latest task creation date is used). Null amounts count as 0 in amount metrics (OPP-010).
  </footer>
</div>
</body>
</html>
"""
    OUTPUT_PATH.write_text(page, encoding="utf-8")
    print(f"Dashboard written to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
