"""Streamlit UI page for Decision Intelligence (MCDA)."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.services.company_service import get_companies
from src.services.decision_service import (
    DEFAULT_WEIGHTS,
    collect_company_evidence,
    compare_alternatives,
    get_saved_decisions,
    save_decision_evaluation,
    validate_weights,
)
from src.ui.theme import render_page_header, render_page_purpose


def render_decision_page():
    """Render the Decision Intelligence page."""
    render_page_header(
        "Helping You Choose the Best Option",
        "Compare your business options fairly using your own priorities and saved data.",
        badge_text="Active Module",
        badge_type="active",
    )
    render_page_purpose(
        what_it_does="Scores and compares two or more business options side by side.",
        why_needed="Makes tough business choices clear, fair, and backed by your own data.",
        what_required="A decision name, your priorities (totaling 100%), and scores for each option.",
        what_result="A ranked recommendation with pros, cons, and supporting reasons.",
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
        key="dec_company_select",
    )

    # -------------------------------------------------
    # 1. EVIDENCE SUMMARY ACROSS MODULES
    # -------------------------------------------------
    evidence = collect_company_evidence(selected_company_id)
    st.subheader("1. Available Company Evidence")
    e1, e2, e3, e4, e5 = st.columns(5)
    e1.metric("Impact Analyses", len(evidence["impacts"]))
    e2.metric("Risk Records", len(evidence["risks"]))
    e3.metric("Process Analyses", len(evidence["processes"]))
    e4.metric("Simulations", len(evidence["simulations"]))
    e5.metric("Forecast Available", "Yes" if evidence["forecast"] else "No")

    if evidence["missing_modules"]:
        st.warning(
            f"**Incomplete Evidence:** Missing data from {', '.join(evidence['missing_modules'])}. "
            "Missing risk/stakeholder data is never treated as zero risk."
        )

    with st.expander("Scoring Methodology (Positive & Negative Criteria)", expanded=False):
        st.markdown(
            """
            - **Positive Criteria** (higher = better): Financial Performance, Operational Efficiency, Forecasted Performance.
            - **Negative Criteria** (higher raw = worse, inverted via `100 - raw`): Risk Exposure, Stakeholder Impact.
            - **Weights:** Must total **100%**.
            - **Disclaimer:** This weighted score is an evidence-based decision aid and **does not guarantee business success**.
            """
        )

    st.divider()

    # -------------------------------------------------
    # 2. CONFIGURE CRITERIA WEIGHTS
    # -------------------------------------------------
    st.subheader("2. Configure Decision Criteria Weights (Must Total 100%)")
    w_cols = st.columns(5)
    w_fin = w_cols[0].number_input("Financial (%)", 0.0, 100.0, DEFAULT_WEIGHTS["financial"], 5.0)
    w_eff = w_cols[1].number_input("Efficiency (%)", 0.0, 100.0, DEFAULT_WEIGHTS["efficiency"], 5.0)
    w_risk = w_cols[2].number_input("Risk (%)", 0.0, 100.0, DEFAULT_WEIGHTS["risk"], 5.0)
    w_stake = w_cols[3].number_input("Stakeholder (%)", 0.0, 100.0, DEFAULT_WEIGHTS["stakeholder"], 5.0)
    w_fc = w_cols[4].number_input("Forecast (%)", 0.0, 100.0, DEFAULT_WEIGHTS["forecast"], 5.0)

    weights = {
        "financial": w_fin,
        "efficiency": w_eff,
        "risk": w_risk,
        "stakeholder": w_stake,
        "forecast": w_fc,
    }
    try:
        validate_weights(weights)
    except ValueError as exc:
        st.error(str(exc))
        return

    # -------------------------------------------------
    # 3. DECISION & ALTERNATIVES INPUT FORM
    # -------------------------------------------------
    st.subheader("3. Compare Decision Alternatives")
    with st.form(key="decision_eval_form"):
        decision_title = st.text_input(
            "Business Decision to Evaluate",
            placeholder="e.g., Expand Offline Automation Platform",
        )

        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("**Alternative A**")
            alt_a_name = st.text_input("Name (A)", value="Option A: Phased Rollout")
            alt_a_fin = st.slider("Financial Performance (A)", 0, 100, 75)
            alt_a_eff = st.slider("Operational Efficiency (A)", 0, 100, 80)
            alt_a_risk = st.slider("Raw Risk Exposure (A, higher = riskier)", 0, 100, 30)
            alt_a_stake = st.slider("Raw Stakeholder Disruption (A)", 0, 100, 25)
            alt_a_fc = st.slider("Forecasted Performance (A)", 0, 100, 70)

        with col_b:
            st.markdown("**Alternative B**")
            alt_b_name = st.text_input("Name (B)", value="Option B: Full Immediate Launch")
            alt_b_fin = st.slider("Financial Performance (B)", 0, 100, 85)
            alt_b_eff = st.slider("Operational Efficiency (B)", 0, 100, 65)
            alt_b_risk = st.slider("Raw Risk Exposure (B, higher = riskier)", 0, 100, 65)
            alt_b_stake = st.slider("Raw Stakeholder Disruption (B)", 0, 100, 55)
            alt_b_fc = st.slider("Forecasted Performance (B)", 0, 100, 75)

        submitted = st.form_submit_button("Evaluate & Save Decision")

    if submitted:
        if not decision_title.strip():
            st.error("Please enter a Business Decision title.")
        else:
            alternatives = [
                {
                    "name": alt_a_name,
                    "scores": {
                        "financial": alt_a_fin,
                        "efficiency": alt_a_eff,
                        "risk": alt_a_risk,
                        "stakeholder": alt_a_stake,
                        "forecast": alt_a_fc,
                    },
                },
                {
                    "name": alt_b_name,
                    "scores": {
                        "financial": alt_b_fin,
                        "efficiency": alt_b_eff,
                        "risk": alt_b_risk,
                        "stakeholder": alt_b_stake,
                        "forecast": alt_b_fc,
                    },
                },
            ]
            try:
                result = compare_alternatives(
                    selected_company_id, decision_title, alternatives, weights
                )
                for alt in result["ranked_alternatives"]:
                    save_decision_evaluation(
                        selected_company_id,
                        decision_title,
                        alt,
                        notes=result["recommendation_summary"],
                    )

                st.success(result["recommendation_summary"])

                comp_df = pd.DataFrame(
                    [
                        {
                            "Alternative": a["alternative_name"],
                            "Weighted Score": a["weighted_score"],
                            "Financial": a["normalized"]["financial"],
                            "Efficiency": a["normalized"]["efficiency"],
                            "Risk (Inverted)": a["normalized"]["risk"],
                            "Stakeholder (Inverted)": a["normalized"]["stakeholder"],
                            "Forecast": a["normalized"]["forecast"],
                        }
                        for a in result["ranked_alternatives"]
                    ]
                )
                st.dataframe(comp_df, use_container_width=True, hide_index=True)

                fig = px.bar(
                    comp_df,
                    x="Alternative",
                    y="Weighted Score",
                    color="Alternative",
                    title="Weighted Decision Score Comparison",
                    text="Weighted Score",
                )
                fig.update_layout(
                    yaxis_range=[0, 105],
                    showlegend=False,
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                )
                st.plotly_chart(fig, use_container_width=True)

                for alt in result["ranked_alternatives"]:
                    with st.expander(f"Details: {alt['alternative_name']} ({alt['weighted_score']}/100)"):
                        st.markdown("**Advantages:**")
                        for adv in alt["advantages"]:
                            st.markdown(f"- {adv}")
                        st.markdown("**Disadvantages & Risks:**")
                        for dis in alt["disadvantages"]:
                            st.markdown(f"- {dis}")
            except Exception as exc:
                st.error(str(exc))

    saved = get_saved_decisions(company_id=selected_company_id)
    if saved:
        st.divider()
        st.subheader("Saved Decision Evaluations")
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "ID": d["id"],
                        "Decision": d["decision_title"],
                        "Alternative": d["alternative_name"],
                        "Weighted Score": d["weighted_score"],
                    }
                    for d in saved
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )
