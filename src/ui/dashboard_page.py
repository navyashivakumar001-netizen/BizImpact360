"""Executive Dashboard page for BizImpact 360 using live SQLite data."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.services.company_service import get_companies
from src.services.decision_service import get_saved_decisions
from src.services.insights_service import calculate_business_health
from src.services.prediction_service import get_historical_data
from src.services.process_service import get_process_analyses
from src.services.requirements_service import get_requirements
from src.services.risk_service import get_risks
from src.services.simulation_service import get_scenarios
from src.ui.theme import render_page_header, render_page_purpose


def render_dashboard_page():
    """Render the executive Dashboard using actual SQLite records."""
    render_page_header(
        "Business Overview",
        "See how your business is doing and what needs your attention today.",
        badge_text="Live Business Workspace",
        badge_type="active",
    )

    render_page_purpose(
        what_it_does="Gives you a simple snapshot of your business health, money trends, and next steps.",
        why_needed="Helps you spot problems early without digging through spreadsheets.",
        what_required="Add your company and upload your business data (or add business needs and risks).",
        what_result="Clear numbers, plain-English insights, and a step-by-step checklist.",
    )

    try:
        companies = get_companies()
        requirements = get_requirements()
        risks = get_risks()
        health = calculate_business_health()
    except Exception as exc:
        st.error(f"Failed to load dashboard data from SQLite: {exc}")
        return

    # -------------------------------------------------
    # 1. KPI CARDS & BUSINESS HEALTH SCORE
    # -------------------------------------------------
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Your Companies", len(companies))
    k2.metric("Business Needs", len(requirements))
    k3.metric("Needs Waiting", sum(1 for r in requirements if r["status"] == "Pending"))
    k4.metric("Open Issues / Risks", sum(1 for r in risks if r["status"] != "Resolved"))
    health_val = f"{health['health_score']}/100" if health["health_score"] is not None else "N/A"
    k5.metric("Business Health", health_val, delta=health["grade"])

    # -------------------------------------------------
    # GUIDED 8-STEP BUSINESS WORKFLOW
    # -------------------------------------------------
    has_companies = len(companies) > 0
    has_hist = any(len(get_historical_data(c["id"])) > 0 for c in companies)
    has_risks = len(risks) > 0
    has_proc = len(get_process_analyses()) > 0
    has_sim = len(get_scenarios()) > 0
    has_dec = len(get_saved_decisions()) > 0

    workflow_steps = [
        ("Step 1: Add your company", has_companies),
        ("Step 2: Upload your business data", has_hist),
        ("Step 3: Review your business performance", has_hist or len(requirements) > 0),
        ("Step 4: Understand important problems", has_risks),
        ("Step 5: Explore possible improvements", has_proc or len(requirements) > 0),
        ("Step 6: Compare business decisions", has_sim or has_dec),
        ("Step 7: View recommendations", has_dec),
        ("Step 8: Download your business report", has_companies),
    ]
    with st.expander("Your 8-Step Guided Business Workflow", expanded=False):
        w_cols = st.columns(2)
        for idx, (label, done) in enumerate(workflow_steps):
            icon = "✅" if done else "⏳"
            status_txt = "Completed" if done else "Pending"
            w_cols[idx % 2].markdown(f"{icon} **{label}** — *{status_txt}*")

    with st.expander("How was this calculated?", expanded=False):
        st.markdown(
            "Business Health combines your completed business needs (30%), open risk levels (30%), "
            "process savings (20%), and decision readiness (20%) using only your saved records."
        )

    st.divider()

    # -------------------------------------------------
    # 2. BUSINESS INSIGHTS PANEL
    # -------------------------------------------------
    st.subheader("Business Insights & Health Breakdown")
    b_left, b_right = st.columns([1, 2])
    with b_left:
        if health["components"]:
            comp_df = pd.DataFrame(
                [
                    {"Dimension": k.replace("_", " ").title(), "Score": v}
                    for k, v in health["components"].items()
                ]
            )
            fig_h = px.bar(
                comp_df,
                x="Dimension",
                y="Score",
                title="Health Score Components (Calculated)",
                text="Score",
                color="Dimension",
            )
            fig_h.update_layout(
                yaxis_range=[0, 105],
                showlegend=False,
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig_h, use_container_width=True)
        else:
            st.info("Add requirements, risks, or process analyses to compute Business Health.")

    with b_right:
        if health["insights"]:
            for ins in health["insights"]:
                label = f"**[{ins['basis']}] {ins['title']}** — {ins['detail']}"
                if ins["type"] == "warning":
                    st.warning(label)
                elif ins["type"] == "opportunity":
                    st.success(label)
                else:
                    st.info(label)
        else:
            st.success("**[Calculated] Healthy Baseline** — No critical bottlenecks detected.")

    st.divider()

    # -------------------------------------------------
    # 3. REQUIREMENTS STATUS & RISK DISTRIBUTION
    # -------------------------------------------------
    st.subheader("Portfolio Analytics")
    c_left, c_right = st.columns(2)

    with c_left:
        if requirements:
            status_counts = (
                pd.DataFrame([{"Status": r["status"]} for r in requirements])
                .value_counts()
                .reset_index(name="Count")
            )
            fig_status = px.bar(
                status_counts,
                x="Status",
                y="Count",
                color="Status",
                title="Requirements by Status",
                color_discrete_map={
                    "Pending": "#d97706",
                    "In Progress": "#2563eb",
                    "Completed": "#16a34a",
                },
                text="Count",
            )
            fig_status.update_layout(
                showlegend=False,
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig_status, use_container_width=True)
        else:
            st.info("No requirements recorded yet.")

    with c_right:
        if risks:
            risk_counts = (
                pd.DataFrame([{"Level": r["risk_level"]} for r in risks])
                .value_counts()
                .reset_index(name="Count")
            )
            fig_risk = px.pie(
                risk_counts,
                names="Level",
                values="Count",
                title="Risk Distribution",
                hole=0.45,
                color="Level",
                color_discrete_map={
                    "Low": "#16a34a",
                    "Moderate": "#0d9488",
                    "High": "#d97706",
                    "Critical": "#dc2626",
                },
            )
            fig_risk.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_risk, use_container_width=True)
        else:
            st.info("No risks recorded yet.")

    # -------------------------------------------------
    # 4. REVENUE & COST TRENDS (ACTUAL HISTORICAL DATA)
    # -------------------------------------------------
    st.subheader("Revenue & Cost Trends (Actual Historical Data)")
    trend_rows = []
    for comp in companies:
        for row in get_historical_data(comp["id"]):
            item = dict(row)
            item["company_name"] = comp["company_name"]
            trend_rows.append(item)

    if trend_rows:
        trend_df = pd.DataFrame(trend_rows)
        fig_trend = px.line(
            trend_df,
            x="record_date",
            y=["revenue", "cost", "profit"],
            markers=True,
            title="Historical Revenue, Cost, and Profit",
        )
        fig_trend.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_trend, use_container_width=True)
    else:
        st.info("No historical CSV data uploaded yet. Import data in Future Prediction to view trends.")

    st.divider()

    # -------------------------------------------------
    # 5. RECENT ACTIVITIES & PLATFORM MODULES
    # -------------------------------------------------
    st.subheader("Recent Activities")
    activities = [
        {
            "Type": "Company",
            "Item": c["company_name"],
            "Detail": f"{c['industry'] or 'N/A'} • {c['business_size'] or 'N/A'}",
        }
        for c in companies[:3]
    ] + [
        {
            "Type": "Requirement",
            "Item": r["requirement_name"],
            "Detail": f"{r['priority']} • {r['status']}",
        }
        for r in requirements[:5]
    ]

    if activities:
        st.dataframe(pd.DataFrame(activities), use_container_width=True, hide_index=True)
    else:
        st.info("No recent activities yet.")
