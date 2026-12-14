"""Streamlit UI page for Risk Analysis and Risk Register."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.services.company_service import get_companies
from src.services.impact_service import get_impact_analyses
from src.services.requirements_service import get_requirements
from src.services.risk_service import (
    RISK_CATEGORIES,
    RISK_STATUSES,
    add_risk,
    calculate_risk_score,
    delete_risk,
    get_risks,
    update_risk_status,
)
from src.ui.theme import render_page_header, render_page_purpose


def _build_5x5_matrix(risks):
    """Build a 5x5 Plotly heatmap of Probability (y) vs Severity (x) with risk counts."""
    counts = [[0 for _ in range(5)] for _ in range(5)]
    for rk in risks:
        p = int(rk["probability"]) - 1
        s = int(rk["severity"]) - 1
        if 0 <= p < 5 and 0 <= s < 5:
            counts[p][s] += 1

    text_grid = [
        [f"{counts[p][s]} risk(s)<br>(Score {(p + 1) * (s + 1)})" for s in range(5)]
        for p in range(5)
    ]

    fig = go.Figure(
        data=go.Heatmap(
            z=counts,
            x=["1 (Minor)", "2 (Low)", "3 (Moderate)", "4 (Major)", "5 (Severe)"],
            y=["1 (Rare)", "2 (Unlikely)", "3 (Possible)", "4 (Likely)", "5 (Almost Certain)"],
            text=text_grid,
            texttemplate="%{text}",
            colorscale=[
                [0.0, "#f1f5f9"],
                [0.25, "#fef3c7"],
                [0.6, "#fdba74"],
                [1.0, "#dc2626"],
            ],
            showscale=True,
        )
    )
    fig.update_layout(
        title="5×5 Risk Matrix (Probability vs. Severity)",
        xaxis_title="Severity",
        yaxis_title="Probability",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def render_risk_page():
    """Render the Risk Analysis page."""
    render_page_header(
        "What Could Go Wrong?",
        "Spot potential business problems early, see how serious they are, and plan how to reduce them.",
        badge_text="Active Module",
        badge_type="active",
    )
    render_page_purpose(
        what_it_does="Tracks business risks, how likely they are, and how to reduce them.",
        why_needed="Helps you protect your business from costly surprises.",
        what_required="A short risk title, how likely it is (1–5), how serious it is (1–5), and a plan.",
        what_result="A color-coded risk chart and an organized list of risks to watch.",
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
        "Select Company",
        options=list(company_labels.keys()),
        format_func=lambda cid: company_labels[cid],
        key="risk_company_select",
    )

    requirements = get_requirements(company_id=selected_company_id)
    impact_analyses = get_impact_analyses(company_id=selected_company_id)

    req_options = [None] + [r["id"] for r in requirements]
    req_labels = {r["id"]: f"#{r['id']} - {r['requirement_name']}" for r in requirements}

    ia_options = [None] + [a["id"] for a in impact_analyses]
    ia_labels = {
        a["id"]: f"#{a['id']} - {a['requirement_name']} (Score: {a['overall_impact_score']})"
        for a in impact_analyses
    }

    # -------------------------------------------------
    # 1. REGISTER NEW RISK
    # -------------------------------------------------
    st.subheader("1. Register New Risk")
    with st.form(key="add_risk_form", clear_on_submit=True):
        risk_title = st.text_input("Risk Title")
        description = st.text_area("Risk Description")

        c1, c2 = st.columns(2)
        with c1:
            risk_category = st.selectbox("Risk Category", list(RISK_CATEGORIES))
            probability = st.slider("Probability (1–5)", min_value=1, max_value=5, value=3)
            linked_req_id = st.selectbox(
                "Linked Requirement (Optional)",
                options=req_options,
                format_func=lambda rid: "None" if rid is None else req_labels[rid],
            )
        with c2:
            status = st.selectbox("Status", list(RISK_STATUSES), index=0)
            severity = st.slider("Severity (1–5)", min_value=1, max_value=5, value=3)
            linked_ia_id = st.selectbox(
                "Linked Impact Analysis (Optional)",
                options=ia_options,
                format_func=lambda aid: "None" if aid is None else ia_labels[aid],
            )

        mitigation_strategy = st.text_area("Mitigation Strategy")
        submitted = st.form_submit_button("Save Risk")

        if submitted:
            if not risk_title.strip():
                st.error("Please enter a risk title.")
            else:
                try:
                    new_id = add_risk(
                        company_id=selected_company_id,
                        risk_title=risk_title,
                        description=description,
                        risk_category=risk_category,
                        probability=probability,
                        severity=severity,
                        mitigation_strategy=mitigation_strategy,
                        status=status,
                        requirement_id=linked_req_id,
                        impact_analysis_id=linked_ia_id,
                    )
                    calc = calculate_risk_score(probability, severity)
                    st.success(
                        f"Risk #{new_id} saved! Score: {calc['risk_score']}/25 ({calc['risk_level']})."
                    )
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

    st.divider()

    # -------------------------------------------------
    # 2. RISK OVERVIEW, MATRIX & DISTRIBUTION CHARTS
    # -------------------------------------------------
    try:
        risks = get_risks(company_id=selected_company_id)
    except Exception as exc:
        st.error(f"Failed to load risks: {exc}")
        return

    if not risks:
        st.info("No risks registered for this company yet.")
        return

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Risks", len(risks))
    k2.metric(
        "Critical / High",
        sum(1 for r in risks if r["risk_level"] in ("Critical", "High")),
    )
    k3.metric("Open Risks", sum(1 for r in risks if r["status"] == "Open"))
    k4.metric("Resolved Risks", sum(1 for r in risks if r["status"] == "Resolved"))

    st.plotly_chart(_build_5x5_matrix(risks), use_container_width=True)

    ch1, ch2 = st.columns(2)
    with ch1:
        cat_df = (
            pd.DataFrame([{"Category": r["risk_category"]} for r in risks])
            .value_counts()
            .reset_index(name="Count")
        )
        fig_cat = px.bar(
            cat_df,
            x="Category",
            y="Count",
            color="Category",
            title="Risks by Category",
            text="Count",
        )
        fig_cat.update_layout(
            showlegend=False,
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_cat, use_container_width=True)

    with ch2:
        lvl_df = (
            pd.DataFrame([{"Risk Level": r["risk_level"]} for r in risks])
            .value_counts()
            .reset_index(name="Count")
        )
        fig_lvl = px.pie(
            lvl_df,
            names="Risk Level",
            values="Count",
            title="Risk Level Distribution",
            hole=0.45,
            color="Risk Level",
            color_discrete_map={
                "Low": "#16a34a",
                "Moderate": "#0d9488",
                "High": "#d97706",
                "Critical": "#dc2626",
            },
        )
        fig_lvl.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_lvl, use_container_width=True)

    st.divider()

    # -------------------------------------------------
    # 3. RISK REGISTER & STATUS MANAGEMENT
    # -------------------------------------------------
    st.subheader("Risk Register")
    register_df = pd.DataFrame(
        [
            {
                "ID": r["id"],
                "Title": r["risk_title"],
                "Category": r["risk_category"],
                "Prob": r["probability"],
                "Sev": r["severity"],
                "Score": r["risk_score"],
                "Level": r["risk_level"],
                "Status": r["status"],
                "Requirement": r["requirement_name"] or "-",
                "Mitigation": r["mitigation_strategy"] or "-",
            }
            for r in risks
        ]
    )
    st.dataframe(register_df, use_container_width=True, hide_index=True)

    st.subheader("Update or Delete Risk")
    risk_by_id = {r["id"]: r for r in risks}
    selected_risk_id = st.selectbox(
        "Select Risk",
        options=list(risk_by_id.keys()),
        format_func=lambda rid: f"#{rid} - {risk_by_id[rid]['risk_title']} ({risk_by_id[rid]['risk_level']})",
        key="risk_manage_select",
    )
    selected_risk = risk_by_id[selected_risk_id]

    with st.form(key=f"update_risk_form_{selected_risk_id}"):
        new_status = st.selectbox(
            "Status",
            options=list(RISK_STATUSES),
            index=list(RISK_STATUSES).index(selected_risk["status"]),
        )
        new_mitigation = st.text_area(
            "Mitigation Strategy",
            value=selected_risk["mitigation_strategy"] or "",
        )
        if st.form_submit_button("Update Risk"):
            try:
                update_risk_status(selected_risk_id, new_status, new_mitigation)
                st.success(f"Risk #{selected_risk_id} updated.")
                st.rerun()
            except Exception as exc:
                st.error(str(exc))

    if st.button("Delete Selected Risk", key=f"delete_risk_btn_{selected_risk_id}"):
        try:
            delete_risk(selected_risk_id)
            st.success(f"Risk #{selected_risk_id} deleted.")
            st.rerun()
        except Exception as exc:
            st.error(str(exc))
