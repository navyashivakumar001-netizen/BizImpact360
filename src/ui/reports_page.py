"""Streamlit UI page for offline Reports preview and export."""

import pandas as pd
import streamlit as st

from src.services.company_service import get_companies
from src.services.decision_service import get_saved_decisions
from src.services.impact_service import get_impact_analyses
from src.services.insights_service import calculate_business_health
from src.services.process_service import get_process_analyses
from src.services.requirements_service import get_requirements
from src.services.risk_service import get_risks
from src.services.simulation_service import get_scenarios
from src.ui.theme import render_page_header, render_page_purpose


def render_reports_page():
    """Render the Reports preview and export page."""
    render_page_header(
        "Business Reports",
        "Preview and download plain-English summaries of your business performance and decisions.",
        badge_text="Step 8",
        badge_type="active",
    )
    render_page_purpose(
        what_it_does="Combines your company's numbers, risks, and decisions into a clean report.",
        why_needed="Lets you share or save a clear summary without needing technical tools.",
        what_required="Select a registered company.",
        what_result="A downloadable summary report and spreadsheet export.",
    )

    try:
        companies = get_companies()
    except Exception as exc:
        st.error(f"Failed to load companies: {exc}")
        return

    if not companies:
        st.info("No companies registered yet. Add a company first to generate reports.")
        return

    company_labels = {
        c["id"]: f"{c['company_name']} ({c['industry'] or 'N/A'})" for c in companies
    }
    selected_company_id = st.selectbox(
        "Select Company for Report",
        options=list(company_labels.keys()),
        format_func=lambda cid: company_labels[cid],
        key="rep_company_select",
    )
    company_name = company_labels[selected_company_id]

    reqs = get_requirements(company_id=selected_company_id)
    impacts = get_impact_analyses(company_id=selected_company_id)
    risks = get_risks(company_id=selected_company_id)
    processes = get_process_analyses(company_id=selected_company_id)
    sims = get_scenarios(company_id=selected_company_id)
    decisions = get_saved_decisions(company_id=selected_company_id)
    health = calculate_business_health(company_id=selected_company_id)

    st.subheader(f"Report Preview: {company_name}")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Business Health", f"{health['health_score']}/100" if health["health_score"] is not None else "N/A")
    k2.metric("Requirements", len(reqs))
    k3.metric("Risks", len(risks))
    k4.metric("Simulations", len(sims))

    md_lines = [
        f"# BizImpact 360 Executive Report — {company_name}",
        "",
        f"- **Business Health Score:** {health['health_score'] if health['health_score'] is not None else 'N/A'} ({health['grade']})",
        f"- **Requirements:** {len(reqs)}",
        f"- **Impact Analyses:** {len(impacts)}",
        f"- **Risks:** {len(risks)}",
        f"- **Process Analyses:** {len(processes)}",
        f"- **What-if Scenarios:** {len(sims)}",
        f"- **Saved Decisions:** {len(decisions)}",
        "",
        "## Insights",
    ]
    for ins in health["insights"]:
        md_lines.append(f"- **[{ins['basis']}] {ins['title']}**: {ins['detail']}")

    report_md = "\n".join(md_lines)
    with st.expander("Preview Markdown Executive Summary", expanded=True):
        st.markdown(report_md)

    c1, c2 = st.columns(2)
    c1.download_button(
        label="Download Executive Summary (Markdown)",
        data=report_md,
        file_name=f"bizimpact_report_company_{selected_company_id}.md",
        mime="text/markdown",
    )

    if reqs:
        req_csv = pd.DataFrame([dict(r) for r in reqs]).to_csv(index=False)
        c2.download_button(
            label="Export Requirements Register (CSV)",
            data=req_csv,
            file_name=f"requirements_company_{selected_company_id}.csv",
            mime="text/csv",
        )
