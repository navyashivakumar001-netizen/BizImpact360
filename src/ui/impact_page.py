"""Streamlit UI page for Business Impact Analysis."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.services.company_service import get_companies
from src.services.impact_service import (
    OPERATIONAL_LEVEL_SCORES,
    add_impact_analysis,
    calculate_impact_scores,
    delete_impact_analysis,
    get_impact_analyses,
)
from src.services.requirements_service import get_requirements
from src.ui.theme import render_page_header, render_page_purpose

DEFAULT_DEPARTMENTS = [
    "Finance",
    "Operations",
    "IT",
    "Sales",
    "Human Resources",
    "Supply Chain",
    "Customer Support",
    "Legal & Compliance",
]

DEFAULT_STAKEHOLDERS = [
    "Executive Leadership",
    "Department Heads",
    "End Users / Employees",
    "Customers",
    "Vendors / Partners",
    "Regulators",
]


def render_impact_page():
    """Render the Impact Analysis page."""
    render_page_header(
        "How Will This Decision Affect Your Business?",
        "Check how a change affects your money, daily operations, employees, and customers.",
        badge_text="Active Module",
        badge_type="active",
    )
    render_page_purpose(
        what_it_does="Measures how a business need or change affects your money, teams, and customers.",
        why_needed="Helps you avoid surprises before spending money or changing how your team works.",
        what_required="Select a company, a business need, affected teams, and estimated cost.",
        what_result="A simple 0–100 impact score and clear breakdown.",
    )

    try:
        companies = get_companies()
    except Exception as exc:
        st.error(f"Failed to load companies: {exc}")
        return

    if not companies:
        st.info(
            "No companies are registered yet. Please add a company in "
            "Company Management first."
        )
        return

    company_labels = {
        c["id"]: f"{c['company_name']} (ID: {c['id']})" for c in companies
    }
    selected_company_id = st.selectbox(
        "Select Registered Company",
        options=list(company_labels.keys()),
        format_func=lambda cid: company_labels[cid],
        key="impact_company_select",
    )

    try:
        company_requirements = get_requirements(company_id=selected_company_id)
    except Exception as exc:
        st.error(f"Failed to load requirements: {exc}")
        return

    if not company_requirements:
        st.info(
            "No requirements found for this company. Add a requirement in "
            "Requirements Management before running an impact analysis."
        )
        return

    req_labels = {
        r["id"]: f"#{r['id']} - {r['requirement_name']} ({r['priority']} • {r['status']})"
        for r in company_requirements
    }

    with st.expander("Scoring Methodology (Transparent Formula)", expanded=False):
        st.markdown(
            """
            **User-Provided Inputs** are combined into a **0–100 Overall Impact Score** using weighted components:
            - **Financial Impact (35%)**: Linearly scaled where `$100,000+` = `100` points.
            - **Operational Impact (30%)**: `Low = 25`, `Medium = 50`, `High = 75`, `Critical = 100`.
            - **Department Breadth (20%)**: `15` points per affected department (capped at `100`).
            - **Stakeholder Breadth (15%)**: `18` points per affected stakeholder group (capped at `100`).

            **Calculated Impact Categories**: `Low (<25)`, `Moderate (25–49.9)`, `High (50–74.9)`, `Critical (75–100)`.
            """
        )

    # -------------------------------------------------
    # 1. USER-PROVIDED INPUTS FORM
    # -------------------------------------------------
    st.subheader("1. User-Provided Impact Inputs")
    with st.form(key="impact_analysis_form"):
        selected_req_id = st.selectbox(
            "Select Business Requirement",
            options=list(req_labels.keys()),
            format_func=lambda rid: req_labels[rid],
        )

        col1, col2 = st.columns(2)
        with col1:
            affected_departments = st.multiselect(
                "Affected Departments",
                options=DEFAULT_DEPARTMENTS,
                default=["Operations", "IT"],
            )
            financial_impact_amount = st.number_input(
                "Estimated Financial Impact (USD)",
                min_value=0.0,
                value=25000.0,
                step=5000.0,
            )

        with col2:
            affected_stakeholders = st.multiselect(
                "Affected Stakeholders",
                options=DEFAULT_STAKEHOLDERS,
                default=["Department Heads", "End Users / Employees"],
            )
            operational_impact_level = st.selectbox(
                "Operational Impact Level",
                options=list(OPERATIONAL_LEVEL_SCORES.keys()),
                index=1,
            )

        notes = st.text_area("Analysis Notes (Optional)")
        submitted = st.form_submit_button("Calculate & Save Impact Analysis")

        if submitted:
            try:
                new_id = add_impact_analysis(
                    company_id=selected_company_id,
                    requirement_id=selected_req_id,
                    affected_departments=affected_departments,
                    affected_stakeholders=affected_stakeholders,
                    financial_impact_amount=financial_impact_amount,
                    operational_impact_level=operational_impact_level,
                    notes=notes,
                )
                preview = calculate_impact_scores(
                    affected_departments,
                    affected_stakeholders,
                    financial_impact_amount,
                    operational_impact_level,
                )
                st.success(
                    f"Impact analysis #{new_id} saved! Calculated Overall Score: "
                    f"{preview['overall_impact_score']}/100 ({preview['impact_category']})."
                )
                st.rerun()
            except Exception as exc:
                st.error(str(exc))

    st.divider()

    # -------------------------------------------------
    # 2. CALCULATED OUTPUTS & CHARTS (FROM SQLITE)
    # -------------------------------------------------
    st.subheader("2. Calculated Impact Results")
    try:
        analyses = get_impact_analyses(company_id=selected_company_id)
    except Exception as exc:
        st.error(f"Failed to load saved impact analyses: {exc}")
        return

    if not analyses:
        st.info("No impact analyses saved for this company yet. Submit the form above to generate one.")
        return

    latest = analyses[0]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Latest Overall Score", f"{latest['overall_impact_score']}/100")
    k2.metric("Impact Category", latest["impact_category"])
    k3.metric("Financial Score", f"{latest['financial_impact_score']}/100")
    k4.metric("Operational Score", f"{latest['operational_impact_score']}/100")

    c_left, c_right = st.columns(2)

    with c_left:
        latest_scores = calculate_impact_scores(
            latest["affected_departments"],
            latest["affected_stakeholders"],
            latest["financial_impact_amount"],
            latest["operational_impact_level"],
        )
        breakdown_df = pd.DataFrame(
            {
                "Component": [
                    "Financial (35%)",
                    "Operational (30%)",
                    "Departments (20%)",
                    "Stakeholders (15%)",
                ],
                "Score": [
                    latest_scores["financial_impact_score"],
                    latest_scores["operational_impact_score"],
                    latest_scores["department_score"],
                    latest_scores["stakeholder_score"],
                ],
            }
        )
        fig_breakdown = px.bar(
            breakdown_df,
            x="Component",
            y="Score",
            title=f"Latest Score Breakdown (#{latest['id']} - {latest['requirement_name']})",
            text="Score",
            color="Component",
            color_discrete_sequence=["#2563eb", "#0d9488", "#16a34a", "#d97706"],
        )
        fig_breakdown.update_layout(
            yaxis_range=[0, 105],
            showlegend=False,
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_breakdown, use_container_width=True)

    with c_right:
        compare_df = pd.DataFrame(
            [
                {
                    "Analysis": f"#{a['id']} {a['requirement_name']}",
                    "Overall Score": a["overall_impact_score"],
                    "Category": a["impact_category"],
                }
                for a in analyses
            ]
        )
        fig_compare = px.bar(
            compare_df,
            x="Analysis",
            y="Overall Score",
            color="Category",
            title="Overall Impact Score Comparison",
            text="Overall Score",
            color_discrete_map={
                "Low": "#64748b",
                "Moderate": "#0d9488",
                "High": "#d97706",
                "Critical": "#dc2626",
            },
        )
        fig_compare.update_layout(
            yaxis_range=[0, 105],
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_compare, use_container_width=True)

    st.subheader("Saved Impact Analyses")
    table_df = pd.DataFrame(
        [
            {
                "ID": a["id"],
                "Requirement": a["requirement_name"],
                "Departments": a["affected_departments"] or "None",
                "Stakeholders": a["affected_stakeholders"] or "None",
                "Est. Financial ($)": f"${a['financial_impact_amount']:,.2f}",
                "Operational Level": a["operational_impact_level"],
                "Overall Score": a["overall_impact_score"],
                "Category": a["impact_category"],
            }
            for a in analyses
        ]
    )
    st.dataframe(table_df, use_container_width=True, hide_index=True)

    # Delete saved analysis
    delete_id = st.selectbox(
        "Select Analysis to Delete",
        options=[a["id"] for a in analyses],
        format_func=lambda aid: f"Analysis #{aid}",
        key="impact_delete_select",
    )
    if st.button("Delete Selected Analysis", key="impact_delete_btn"):
        try:
            delete_impact_analysis(delete_id)
            st.success(f"Impact analysis #{delete_id} deleted.")
            st.rerun()
        except Exception as exc:
            st.error(str(exc))
