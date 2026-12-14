"""Streamlit UI page for What-if Simulation."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.services.company_service import get_companies
from src.services.simulation_service import (
    add_scenario,
    delete_scenario,
    get_scenario_comparison,
    get_scenarios,
)
from src.ui.theme import render_page_header, render_page_purpose


def render_simulation_page():
    """Render the What-if Simulation page."""
    render_page_header(
        "Try Different Business Options",
        "Test 'what-if' changes to price, sales, and costs before making a real decision.",
        badge_text="Active Module",
        badge_type="active",
    )
    render_page_purpose(
        what_it_does="Lets you test different pricing, sales, and cost options safely.",
        why_needed="Shows which option could earn more profit before you commit.",
        what_required="Your current (baseline) numbers and one or more alternative options.",
        what_result="Side-by-side comparison of money earned, money spent, and profit.",
    )

    st.info(
        "**Assumption-Based Estimates:** All simulation outputs are calculated directly "
        "from your entered assumptions and are **not** guaranteed financial forecasts."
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
        key="sim_company_select",
    )

    # -------------------------------------------------
    # 1. CREATE BASELINE OR ALTERNATIVE SCENARIO
    # -------------------------------------------------
    st.subheader("1. Define Decision & Scenario Assumptions")
    with st.form(key="simulation_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            decision_title = st.text_input(
                "Business Decision",
                placeholder="e.g., Product Pricing Adjustment",
            )
            scenario_name = st.text_input(
                "Scenario Name",
                placeholder="e.g., Baseline / Price Increase +10%",
            )
            is_baseline = st.checkbox("Mark as Baseline Scenario", value=False)
        with c2:
            selling_price = st.number_input(
                "Selling Price per Unit ($)",
                min_value=0.0,
                value=50.0,
                step=1.0,
            )
            sales_volume = st.number_input(
                "Expected Sales Volume (units)",
                min_value=0.0,
                value=1000.0,
                step=50.0,
            )

        c3, c4 = st.columns(2)
        with c3:
            unit_cost = st.number_input(
                "Unit Cost ($)",
                min_value=0.0,
                value=25.0,
                step=1.0,
            )
        with c4:
            additional_expenses = st.number_input(
                "Additional Operational Expenses ($)",
                min_value=0.0,
                value=5000.0,
                step=500.0,
            )

        submitted = st.form_submit_button("Run & Save Scenario")
        if submitted:
            if not decision_title.strip() or not scenario_name.strip():
                st.error("Please enter both a Business Decision and a Scenario Name.")
            else:
                try:
                    new_id = add_scenario(
                        company_id=selected_company_id,
                        decision_title=decision_title,
                        scenario_name=scenario_name,
                        selling_price=selling_price,
                        sales_volume=sales_volume,
                        unit_cost=unit_cost,
                        additional_expenses=additional_expenses,
                        is_baseline=is_baseline,
                    )
                    st.success(f"Scenario #{new_id} ('{scenario_name}') saved!")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

    st.divider()

    # -------------------------------------------------
    # 2. SCENARIO COMPARISON & CHARTS
    # -------------------------------------------------
    try:
        all_scenarios = get_scenarios(company_id=selected_company_id)
    except Exception as exc:
        st.error(f"Failed to load scenarios: {exc}")
        return

    if not all_scenarios:
        st.info("No simulation scenarios saved for this company yet.")
        return

    decisions = list(dict.fromkeys(s["decision_title"] for s in all_scenarios))
    selected_decision = st.selectbox(
        "Select Business Decision to Compare",
        options=decisions,
        key="sim_decision_select",
    )

    comparison = get_scenario_comparison(selected_company_id, selected_decision)
    scenarios = comparison["scenarios"]
    baseline = comparison["baseline"]
    best = comparison["best_scenario"]

    st.subheader(f"2. Scenario Comparison: {selected_decision}")
    k1, k2, k3 = st.columns(3)
    k1.metric(
        "Baseline Scenario",
        baseline["scenario_name"] if baseline else "Not Set",
    )
    k2.metric(
        "Best-Performing Scenario (Est. Profit)",
        best["scenario_name"] if best else "N/A",
    )
    k3.metric(
        "Best Estimated Profit",
        f"${best['profit']:,.2f}" if best else "$0.00",
    )

    if baseline is None:
        st.warning(
            "No baseline scenario is marked for this decision yet. "
            "Mark one scenario as Baseline to compute Profit Change (%)."
        )

    table_df = pd.DataFrame(
        [
            {
                "ID": s["id"],
                "Scenario": s["scenario_name"],
                "Type": "Baseline" if s["is_baseline"] == 1 else "Alternative",
                "Price ($)": f"${s['selling_price']:,.2f}",
                "Volume": s["sales_volume"],
                "Revenue ($)": f"${s['revenue']:,.2f}",
                "Total Cost ($)": f"${s['total_cost']:,.2f}",
                "Est. Profit ($)": f"${s['profit']:,.2f}",
                "Profit Change ($)": f"${s['profit_change']:,.2f}",
                "Profit Change (%)": f"{s['profit_change_pct']}%",
            }
            for s in scenarios
        ]
    )
    st.dataframe(table_df, use_container_width=True, hide_index=True)

    ch1, ch2 = st.columns(2)
    chart_df = pd.DataFrame(
        [
            {
                "Scenario": s["scenario_name"],
                "Type": "Baseline" if s["is_baseline"] == 1 else "Alternative",
                "Revenue": s["revenue"],
                "Profit": s["profit"],
            }
            for s in scenarios
        ]
    )
    with ch1:
        fig_rev = px.bar(
            chart_df,
            x="Scenario",
            y="Revenue",
            color="Type",
            title="Revenue Comparison (Assumption-Based)",
            text="Revenue",
            color_discrete_map={"Baseline": "#64748b", "Alternative": "#2563eb"},
        )
        fig_rev.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_rev, use_container_width=True)

    with ch2:
        fig_prof = px.bar(
            chart_df,
            x="Scenario",
            y="Profit",
            color="Type",
            title="Estimated Profit Comparison (Assumption-Based)",
            text="Profit",
            color_discrete_map={"Baseline": "#64748b", "Alternative": "#0d9488"},
        )
        fig_prof.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_prof, use_container_width=True)

    with st.expander("Assumptions & Limitations", expanded=False):
        st.markdown(
            """
            - **Formulas Used:**
              - `Revenue = Selling Price × Sales Volume`
              - `Total Cost = (Unit Cost × Sales Volume) + Additional Operational Expenses`
              - `Profit = Revenue - Total Cost`
              - `Profit Change (%) = (Scenario Profit - Baseline Profit) / |Baseline Profit| × 100`
            - **Limitations:** Estimates assume linear unit costs and static demand elasticity.
              They do not account for taxes, macroeconomic shifts, or competitor reactions.
            """
        )

    delete_id = st.selectbox(
        "Select Scenario to Delete",
        options=[s["id"] for s in scenarios],
        format_func=lambda sid: f"Scenario #{sid}",
        key="sim_delete_select",
    )
    if st.button("Delete Selected Scenario", key="sim_delete_btn"):
        try:
            delete_scenario(delete_id)
            st.success(f"Scenario #{delete_id} deleted.")
            st.rerun()
        except Exception as exc:
            st.error(str(exc))
