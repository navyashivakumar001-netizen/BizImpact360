"""Unified Automated Analysis UI page for BizImpact 360."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.services.auto_analysis_service import (
    build_automated_executive_report,
    run_full_automated_analysis,
)
from src.services.company_service import get_companies
from src.services.decision_service import save_decision_evaluation
from src.services.risk_service import add_risk
from src.ui.theme import render_page_header, render_page_purpose, render_simple_finding


def render_auto_analysis_page():
    """Render the end-to-end Automated Business Analysis workflow."""
    render_page_header(
        "Automatic Business Check",
        "Upload your business spreadsheet once to get plain-English insights, risks, forecasts, and next steps.",
        badge_text="Automated Assistant",
        badge_type="active",
    )

    render_page_purpose(
        what_it_does="Reads your business spreadsheet, checks data quality, finds problems, and suggests next steps.",
        why_needed="Saves hours of manual spreadsheet work and explains what the numbers mean in plain English.",
        what_required="A CSV or Excel file with date, money earned, sales, money spent, and profit.",
        what_result="A complete business health check, risk alerts, future estimates, and a downloadable report.",
    )

    companies = get_companies()
    if not companies:
        st.info("Please register at least one company in Company Management first.")
        return

    company_labels = {
        c["id"]: f"{c['company_name']} (ID: {c['id']})" for c in companies
    }
    selected_company_id = st.selectbox(
        "Select Registered Company",
        options=list(company_labels.keys()),
        format_func=lambda cid: company_labels[cid],
        key="auto_company_select",
    )

    col_up, col_per = st.columns([3, 1])
    uploaded = col_up.file_uploader(
        "Upload Business Dataset (CSV or Excel)",
        type=["csv", "xlsx", "xls"],
        key="auto_file_uploader",
    )
    periods = col_per.slider("Forecast Periods (Months)", 1, 12, 3, key="auto_periods")

    if uploaded is None:
        st.info("Upload a CSV/Excel file with `date`, `revenue`, `sales`, `cost`, and `profit` columns.")
        return

    if st.button("Run Complete Automated Analysis", type="primary", key="auto_run_btn"):
        with st.spinner("Running automated ingestion, analysis, forecasting, and decision intelligence..."):
            try:
                bundle = run_full_automated_analysis(
                    company_id=selected_company_id,
                    source=uploaded,
                    filename=uploaded.name,
                    periods=periods,
                )
                st.session_state["auto_bundle"] = bundle
                st.session_state["auto_company_id"] = selected_company_id
            except Exception as exc:
                st.error(f"Automated analysis failed: {exc}")
                return

    bundle = st.session_state.get("auto_bundle")
    if not bundle or st.session_state.get("auto_company_id") != selected_company_id:
        return

    q = bundle["quality_report"]
    k = bundle["kpis"]

    # 1. Data Quality
    st.subheader("1. How Good Is Your Data?")
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Usable / Total Rows", f"{q['valid_rows']} / {q['raw_rows']}")
    q2.metric("Missing Values Fixed", q["missing_values_count"])
    q3.metric("Duplicate Rows Removed", q["duplicate_rows_count"])
    q4.metric("Unusual Numbers", q["outlier_count"])

    # 2. Business Performance KPIs
    st.subheader("2. Your Business Numbers")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Money Earned", f"${k['total_revenue']:,.2f}", f"{k['revenue_growth_pct']}%")
    k2.metric("Total Money Spent", f"${k['total_cost']:,.2f}", f"{k['cost_growth_pct']}%")
    k3.metric("Net Profit", f"${k['net_profit']:,.2f}")
    k4.metric("Profit Percentage", f"{k['profit_margin_pct']}%")

    # 3. Explanation Engine (Ollama / Rule-Based)
    st.subheader(f"3. Plain-English Summary ({bundle['explanation']['source']})")
    st.info(bundle["explanation"]["text"])

    # 4. Insights & Detected Risk Indicators
    c_ins, c_rsk = st.columns(2)
    with c_ins:
        st.subheader("4. Key Findings")
        for ins in bundle["insights"]:
            render_simple_finding(
                what_we_found=ins["title"],
                why_it_matters=ins["explanation"],
                what_you_can_do="Review this trend when planning your next budget or target.",
                evidence=ins["evidence"],
                kind="warning" if ins["category"] in ("Warning", "Cost", "Margin") else "opportunity",
            )

    with c_rsk:
        st.subheader("5. Detected Risk Indicators (Review & Approve)")
        if not bundle["risk_indicators"]:
            st.success("No automated risk indicators triggered.")
        for idx, rk in enumerate(bundle["risk_indicators"]):
            st.warning(f"**{rk['risk_title']}** ({rk['risk_level']}, Score {rk['risk_score']}/25) — {rk['evidence']}")
            if st.button(f"Approve & Save Risk #{idx + 1}", key=f"approve_risk_{idx}"):
                add_risk(
                    company_id=selected_company_id,
                    risk_title=rk["risk_title"],
                    description=rk["evidence"],
                    risk_category=rk["risk_category"],
                    probability=rk["probability"],
                    severity=rk["severity"],
                    mitigation_strategy=rk["mitigation_strategy"],
                    status="Open",
                )
                st.success(f"Saved '{rk['risk_title']}' to Risk Register.")

    # 5. Forecast & Scenarios
    st.subheader("6. Forecast & Scenario Comparison")
    fc_df = pd.DataFrame(bundle["forecast"]["forecast"])
    st.dataframe(fc_df, use_container_width=True, hide_index=True)

    scen_df = pd.DataFrame(bundle["scenarios"])
    fig_scen = px.bar(
        scen_df,
        x="name",
        y="profit",
        color="name",
        title="Automated What-if Scenarios (Estimated Profit)",
        text="profit",
    )
    fig_scen.update_layout(showlegend=False, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig_scen, use_container_width=True)

    # 6. Decision Recommendation & Report Export
    st.subheader("7. Decision Recommendation & Executive Report")
    st.success(bundle["decision"]["recommendation_summary"])
    if st.button("Approve & Save Recommendation", key="approve_decision_btn"):
        save_decision_evaluation(
            selected_company_id,
            "Automated Strategic Assessment",
            bundle["decision"]["recommended"],
            bundle["decision"]["recommendation_summary"],
        )
        st.success("Decision recommendation saved to SQLite.")

    report_md = build_automated_executive_report(company_labels[selected_company_id], bundle)
    st.download_button(
        "Download Complete Executive Report (Markdown)",
        data=report_md,
        file_name=f"automated_report_company_{selected_company_id}.md",
        mime="text/markdown",
    )
