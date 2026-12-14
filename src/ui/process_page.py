"""Streamlit UI page for Process Analysis."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.services.company_service import get_companies
from src.services.process_service import (
    add_process_analysis,
    calculate_process_metrics,
    delete_process_analysis,
    get_process_analyses,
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


def render_process_page():
    """Render the Process Analysis page."""
    render_page_header(
        "Process Improvement",
        "Compare your current way of working with a better, faster, or lower-cost process.",
        badge_text="Active Module",
        badge_type="active",
    )
    render_page_purpose(
        what_it_does="Compares your current process against a proposed improvement.",
        why_needed="Shows how much time and money you can save before making changes.",
        what_required="Current and proposed time (hours) and cost ($).",
        what_result="Time saved, money saved, and efficiency improvement percentage.",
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
        key="process_company_select",
    )

    try:
        company_requirements = get_requirements(company_id=selected_company_id)
    except Exception as exc:
        st.error(f"Failed to load requirements: {exc}")
        return

    if not company_requirements:
        st.info(
            "No requirements found for this company. Add a requirement in "
            "Requirements Management before analyzing a process."
        )
        return

    req_labels = {
        r["id"]: f"#{r['id']} - {r['requirement_name']}" for r in company_requirements
    }

    # -------------------------------------------------
    # 1. PROCESS ANALYSIS INPUT FORM
    # -------------------------------------------------
    st.subheader("1. Define Process & Metrics")
    with st.form(key="process_analysis_form", clear_on_submit=True):
        selected_req_id = st.selectbox(
            "Linked Business Requirement",
            options=list(req_labels.keys()),
            format_func=lambda rid: req_labels[rid],
        )
        process_name = st.text_input("Process Name")

        d_col1, d_col2 = st.columns(2)
        with d_col1:
            existing_process = st.text_area("Existing Process Description")
        with d_col2:
            proposed_process = st.text_area("Proposed Process Description")

        process_steps = st.text_area(
            "Process Steps",
            placeholder="1. Step one...\n2. Step two...",
        )
        affected_departments = st.multiselect(
            "Affected Departments",
            options=DEFAULT_DEPARTMENTS,
            default=["Operations"],
        )

        m_col1, m_col2 = st.columns(2)
        with m_col1:
            current_time = st.number_input(
                "Current Processing Time (hours)",
                min_value=0.0,
                value=10.0,
                step=0.5,
            )
            current_cost = st.number_input(
                "Current Operational Cost ($)",
                min_value=0.0,
                value=2000.0,
                step=100.0,
            )
        with m_col2:
            proposed_time = st.number_input(
                "Proposed Processing Time (hours)",
                min_value=0.0,
                value=4.0,
                step=0.5,
            )
            proposed_cost = st.number_input(
                "Proposed Operational Cost ($)",
                min_value=0.0,
                value=800.0,
                step=100.0,
            )

        submitted = st.form_submit_button("Calculate & Save Process Analysis")
        if submitted:
            if not process_name.strip():
                st.error("Please enter a process name.")
            else:
                try:
                    new_id = add_process_analysis(
                        company_id=selected_company_id,
                        requirement_id=selected_req_id,
                        process_name=process_name,
                        existing_process=existing_process,
                        proposed_process=proposed_process,
                        process_steps=process_steps,
                        affected_departments=affected_departments,
                        current_time=current_time,
                        proposed_time=proposed_time,
                        current_cost=current_cost,
                        proposed_cost=proposed_cost,
                    )
                    metrics = calculate_process_metrics(
                        current_time, proposed_time, current_cost, proposed_cost
                    )
                    st.success(
                        f"Process analysis #{new_id} saved! Time Saved: {metrics['time_saved']} hrs, "
                        f"Cost Saved: ${metrics['cost_saved']:,.2f}, "
                        f"Efficiency Improvement: {metrics['efficiency_improvement_pct']}%."
                    )
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

    st.divider()

    # -------------------------------------------------
    # 2. PROCESS IMPROVEMENT KPIs & VISUALIZATIONS
    # -------------------------------------------------
    try:
        analyses = get_process_analyses(company_id=selected_company_id)
    except Exception as exc:
        st.error(f"Failed to load process analyses: {exc}")
        return

    if not analyses:
        st.info("No process analyses recorded for this company yet.")
        return

    latest = analyses[0]
    st.subheader("2. Process Improvement KPIs (Latest Analysis)")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Time Saved", f"{latest['time_saved']} hrs")
    k2.metric("Cost Saved", f"${latest['cost_saved']:,.2f}")
    k3.metric("Efficiency Improvement", f"{latest['efficiency_improvement_pct']}%")
    k4.metric("Total Processes Analyzed", len(analyses))

    # Existing vs Proposed Process comparison
    st.subheader(f"Existing vs. Proposed Process: {latest['process_name']}")
    comp1, comp2 = st.columns(2)
    with comp1:
        st.info("**Existing Process**")
        st.write(latest["existing_process"] or "No description provided.")
    with comp2:
        st.success("**Proposed Process**")
        st.write(latest["proposed_process"] or "No description provided.")

    if latest["process_steps"]:
        with st.expander("Process Steps", expanded=False):
            st.write(latest["process_steps"])

    # Charts
    c_left, c_right = st.columns(2)
    with c_left:
        time_rows = []
        for a in analyses:
            time_rows.append({"Process": a["process_name"], "Stage": "Current", "Hours": a["current_time"]})
            time_rows.append({"Process": a["process_name"], "Stage": "Proposed", "Hours": a["proposed_time"]})
        fig_time = px.bar(
            pd.DataFrame(time_rows),
            x="Process",
            y="Hours",
            color="Stage",
            barmode="group",
            title="Processing Time Comparison (Hours)",
            color_discrete_map={"Current": "#64748b", "Proposed": "#0d9488"},
        )
        fig_time.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_time, use_container_width=True)

    with c_right:
        cost_rows = []
        for a in analyses:
            cost_rows.append({"Process": a["process_name"], "Stage": "Current", "Cost ($)": a["current_cost"]})
            cost_rows.append({"Process": a["process_name"], "Stage": "Proposed", "Cost ($)": a["proposed_cost"]})
        fig_cost = px.bar(
            pd.DataFrame(cost_rows),
            x="Process",
            y="Cost ($)",
            color="Stage",
            barmode="group",
            title="Operational Cost Comparison ($)",
            color_discrete_map={"Current": "#d97706", "Proposed": "#2563eb"},
        )
        fig_cost.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_cost, use_container_width=True)

    # Department Impact Summary
    dept_counts = {}
    for a in analyses:
        if a["affected_departments"]:
            for dept in [d.strip() for d in a["affected_departments"].split(",") if d.strip()]:
                dept_counts[dept] = dept_counts.get(dept, 0) + 1

    if dept_counts:
        st.subheader("Department Impact Summary")
        dept_df = pd.DataFrame(
            [{"Department": k, "Processes Affected": v} for k, v in dept_counts.items()]
        )
        st.dataframe(dept_df, use_container_width=True, hide_index=True)

    # Saved Process Analyses Table
    st.subheader("Saved Process Analyses")
    table_df = pd.DataFrame(
        [
            {
                "ID": a["id"],
                "Process": a["process_name"],
                "Requirement": a["requirement_name"],
                "Time Saved (hrs)": a["time_saved"],
                "Cost Saved ($)": f"${a['cost_saved']:,.2f}",
                "Efficiency (%)": f"{a['efficiency_improvement_pct']}%",
                "Departments": a["affected_departments"] or "-",
            }
            for a in analyses
        ]
    )
    st.dataframe(table_df, use_container_width=True, hide_index=True)

    delete_id = st.selectbox(
        "Select Process Analysis to Delete",
        options=[a["id"] for a in analyses],
        format_func=lambda aid: f"Process Analysis #{aid}",
        key="process_delete_select",
    )
    if st.button("Delete Selected Process Analysis", key="process_delete_btn"):
        try:
            delete_process_analysis(delete_id)
            st.success(f"Process analysis #{delete_id} deleted.")
            st.rerun()
        except Exception as exc:
            st.error(str(exc))
