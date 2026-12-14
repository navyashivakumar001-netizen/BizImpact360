"""Streamlit UI page for Business Advisor, Smart Alerts, Goal Tracker & Demo Mode."""

import streamlit as st

from src.services.advisor_service import (
    answer_business_question,
    evaluate_business_goals,
    get_smart_business_alerts,
    load_synthetic_demo_data,
)
from src.services.company_service import get_companies
from src.ui.theme import render_page_header, render_page_purpose


def render_advisor_page():
    """Render the Business Advisor & Goal Tracker page."""
    render_page_header(
        "Business Advisor & Alerts",
        "Ask plain-English questions, watch smart alerts, track monthly goals, or try Demo Mode.",
        badge_text="Active Assistant",
        badge_type="active",
    )
    render_page_purpose(
        what_it_does="Answers your business questions, flags unusual money trends, and tracks monthly goals.",
        why_needed="Gives you quick, plain-English guidance without reading complex charts.",
        what_required="Select a company with uploaded data (or click Load Demo Data).",
        what_result="Direct answers, smart alerts, and goal progress.",
    )

    if st.button("Load Synthetic Demo Data (SmartRetail)", key="load_demo_btn"):
        demo_id = load_synthetic_demo_data()
        st.success(f"Loaded synthetic demo company 'SmartRetail (Demo)' (ID: {demo_id}).")
        st.rerun()

    companies = get_companies()
    if not companies:
        st.info("No companies registered yet. Click 'Load Synthetic Demo Data' above or add a company.")
        return

    company_labels = {
        c["id"]: f"{c['company_name']} (ID: {c['id']})" for c in companies
    }
    selected_company_id = st.selectbox(
        "Select Company",
        options=list(company_labels.keys()),
        format_func=lambda cid: company_labels[cid],
        key="adv_company_select",
    )

    # 1. Smart Business Alerts
    st.subheader("1. Smart Business Alerts")
    alerts = get_smart_business_alerts(selected_company_id)
    if not alerts:
        st.success("No unusual drops in revenue or spikes in cost detected.")
    else:
        for al in alerts:
            if al["severity"] == "danger":
                st.error(f"**{al['title']}** — {al['detail']}")
            else:
                st.warning(f"**{al['title']}** — {al['detail']}")

    st.divider()

    # 2. Business Goal Tracker
    st.subheader("2. Monthly Business Goal Tracker")
    g1, g2 = st.columns(2)
    target_rev = g1.number_input("Monthly Money Earned Target ($)", min_value=0.0, value=60000.0, step=1000.0)
    target_prof = g2.number_input("Monthly Profit Target ($)", min_value=0.0, value=15000.0, step=500.0)

    goal_res = evaluate_business_goals(selected_company_id, target_rev, target_prof)
    if goal_res is None:
        st.info("Upload historical data for this company to compare against your monthly goals.")
    else:
        m1, m2 = st.columns(2)
        m1.metric(
            f"Actual Money Earned ({goal_res['latest_date']})",
            f"${goal_res['actual_revenue']:,.2f}",
            delta=f"${goal_res['revenue_gap']:,.2f} vs target",
        )
        m2.metric(
            f"Actual Profit ({goal_res['latest_date']})",
            f"${goal_res['actual_profit']:,.2f}",
            delta=f"${goal_res['profit_gap']:,.2f} vs target",
        )

    st.divider()

    # 3. AI Business Advisor
    st.subheader("3. Ask the Business Advisor")
    question = st.text_input(
        "Ask a question about your business",
        placeholder="e.g., Why is our profit dropping and what should we do?",
        key="adv_question_input",
    )
    if st.button("Get Answer", type="primary", key="adv_ask_btn"):
        try:
            res = answer_business_question(selected_company_id, question)
            st.info(f"**Source: {res['source']}**\n\n{res['answer']}")
        except Exception as exc:
            st.error(str(exc))
