"""Redesigned executive Dashboard page for BizImpact 360."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.services.company_service import get_companies
from src.services.requirements_service import get_requirements
from src.ui.theme import render_page_header


def render_dashboard_page():
    """Render the executive Dashboard using live SQLite data."""
    render_page_header(
        "Executive Business Overview",
        "Monitor registered companies, requirement pipelines, and decision intelligence readiness.",
        badge_text="Live SQLite Workspace",
        badge_type="active",
    )

    try:
        companies = get_companies()
        requirements = get_requirements()
    except Exception as exc:
        st.error(f"Failed to load dashboard data from SQLite: {exc}")
        return

    total_companies = len(companies)
    total_requirements = len(requirements)
    pending_requirements = sum(
        1 for req in requirements if req["status"] == "Pending"
    )
    high_priority_requirements = sum(
        1 for req in requirements if req["priority"] == "High"
    )

    # -------------------------------------------------
    # KPI CARDS (LIVE SQLITE)
    # -------------------------------------------------
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Companies", total_companies)
    k2.metric("Total Requirements", total_requirements)
    k3.metric("Pending Requirements", pending_requirements)
    k4.metric("High Priority Requirements", high_priority_requirements)

    st.divider()

    # -------------------------------------------------
    # REQUIREMENTS ANALYTICS (LIVE SQLITE)
    # -------------------------------------------------
    st.subheader("Requirements Analytics")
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
                yaxis_title="Requirements",
                xaxis_title="",
            )
            st.plotly_chart(fig_status, use_container_width=True)
        else:
            st.info("No requirements recorded yet. Add requirements to view status distribution.")

    with c_right:
        if requirements:
            priority_counts = (
                pd.DataFrame([{"Priority": r["priority"]} for r in requirements])
                .value_counts()
                .reset_index(name="Count")
            )
            fig_priority = px.pie(
                priority_counts,
                names="Priority",
                values="Count",
                title="Priority Distribution",
                hole=0.45,
                color="Priority",
                color_discrete_map={
                    "High": "#dc2626",
                    "Medium": "#0d9488",
                    "Low": "#64748b",
                },
            )
            fig_priority.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig_priority, use_container_width=True)
        else:
            st.info("No requirements recorded yet. Add requirements to view priority distribution.")

    st.divider()

    # -------------------------------------------------
    # BUSINESS PERFORMANCE OVERVIEW (SAMPLE / DEMO DATA)
    # -------------------------------------------------
    st.subheader("Business Performance Overview (Sample / Demo Data)")
    st.caption(
        "Illustrative sample/demo data only — not live business metrics from SQLite."
    )
    demo_performance = pd.DataFrame(
        {
            "Category": ["Cost", "Revenue", "Risk", "Efficiency"],
            "Score": [65, 80, 45, 75],
        }
    )
    fig_demo = px.bar(
        demo_performance,
        x="Category",
        y="Score",
        title="Illustrative Business Performance Benchmark (Demo)",
        text="Score",
        color="Category",
        color_discrete_sequence=["#2563eb", "#0d9488", "#d97706", "#16a34a"],
    )
    fig_demo.update_layout(
        yaxis_title="Illustrative Score",
        xaxis_title="",
        showlegend=False,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig_demo, use_container_width=True)

    st.divider()

    # -------------------------------------------------
    # RECENT ACTIVITIES (LIVE SQLITE)
    # -------------------------------------------------
    st.subheader("Recent Activities")
    activities = []
    for comp in companies[:3]:
        activities.append(
            {
                "Type": "Company Registered",
                "Item": comp["company_name"],
                "Detail": f"{comp['industry'] or 'N/A'} • {comp['business_size'] or 'N/A'}",
            }
        )
    for req in requirements[:5]:
        activities.append(
            {
                "Type": "Requirement",
                "Item": req["requirement_name"],
                "Detail": f"{req['priority']} • {req['status']}",
            }
        )

    if activities:
        st.dataframe(
            pd.DataFrame(activities),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No recent activities yet. Start by registering a company in Company Management.")

    st.divider()

    # -------------------------------------------------
    # MODULE OVERVIEW CARDS
    # -------------------------------------------------
    st.subheader("Platform Modules")
    modules = [
        ("Company Management", "Register and manage business profiles in SQLite.", "Active"),
        ("Requirements", "Capture, filter, update, and track business requirements.", "Active"),
        ("Impact Analysis", "Assess departmental, stakeholder, and operational impacts.", "In Development"),
        ("Process Analysis", "Map workflows, bottlenecks, and process dependencies.", "In Development"),
        ("What-if Simulation", "Simulate scenarios before committing business changes.", "In Development"),
        ("Risk Analysis", "Identify, score, and mitigate operational risks.", "In Development"),
        ("Future Prediction", "Forecast trends and projected business outcomes.", "In Development"),
        ("Decision Intelligence", "Compare alternatives and rank strategic decisions.", "In Development"),
        ("Reports", "Generate offline executive summaries and exports.", "In Development"),
    ]

    cols = st.columns(3)
    for idx, (name, desc, status) in enumerate(modules):
        badge_cls = "biz-badge-active" if status == "Active" else "biz-badge-dev"
        with cols[idx % 3]:
            st.markdown(
                f"""
                <div class="biz-card">
                    <span class="biz-badge {badge_cls}">{status}</span>
                    <h4 style="margin-top:8px;">{name}</h4>
                    <p>{desc}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
