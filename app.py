import streamlit as st
import pandas as pd
import plotly.express as px

# Local imports
from src.ui.company_page import render_company_page
from src.db.init_db import create_tables

# -------------------------------------------------
# PAGE CONFIGURATION
# -------------------------------------------------

st.set_page_config(
    page_title="BizImpact 360",
    page_icon="📊",
    layout="wide"
)

# Ensure the SQLite schema exists (idempotent)
create_tables()

# -------------------------------------------------
# CUSTOM CSS
# -------------------------------------------------

st.markdown("""
<style>

.main {
    background-color: #f8fafc;
}

div[data-testid=\"stMetric\"] {
    background-color: white;
    padding: 20px;
    border-radius: 10px;
    border: 1px solid #e2e8f0;
}

</style>
""", unsafe_allow_html=True)

# -------------------------------------------------
# SIDEBAR NAVIGATION
# -------------------------------------------------

st.sidebar.title("📊 BizImpact 360")

st.sidebar.caption(
    "Business Impact & Decision Intelligence"
)

st.sidebar.divider()

menu = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Company Management",
        "Requirements",
        "Impact Analysis",
        "Process Analysis",
        "What-if Simulation",
        "Risk Analysis",
        "Future Prediction",
        "Decision Intelligence",
        "Reports"
    ]
)

# -------------------------------------------------
# DASHBOARD AND PAGE ROUTING
# -------------------------------------------------

if menu == "Dashboard":
    st.title("Business Overview")
    st.caption(
        "Understand business changes before implementation."
    )
    st.divider()

    # KPI CARDS
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Projects", "0")
    col2.metric("Requirements", "0")
    col3.metric("Active Risks", "0")
    col4.metric("Scenarios", "0")

    st.divider()

    # BUSINESS INTELLIGENCE
    st.subheader("Business Intelligence Overview")
    col1, col2 = st.columns(2)
    with col1:
        st.info("Business Impact Analysis")
        st.write(
            "Identify affected departments, stakeholders "
            "and business processes."
        )
    with col2:
        st.info("Decision Intelligence")
        st.write(
            "Evaluate business decisions and identify "
            "better alternatives."
        )
    st.divider()

    # BUSINESS PERFORMANCE
    st.subheader("Business Performance")
    performance_data = pd.DataFrame({
        "Category": [
            "Cost",
            "Revenue",
            "Risk",
            "Efficiency"
        ],
        "Score": [
            65,
            80,
            45,
            75
        ]
    })
    fig = px.bar(
        performance_data,
        x="Category",
        y="Score",
        title="Sample Business Performance",
        text="Score"
    )
    fig.update_layout(
        yaxis_title="Illustrative Score",
        xaxis_title="Business Category",
        showlegend=False
    )
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Illustrative demo data – not actual business metrics.")
    st.divider()

    # RECENT ACTIVITIES
    st.subheader("Recent Business Activities")
    activity_data = pd.DataFrame({
        "Activity": [
            "Project environment created",
            "Dashboard initialized",
            "Business analysis module planned"
        ],
        "Status": [
            "Completed",
            "Completed",
            "Pending"
        ]
    })
    st.table(activity_data)

elif menu == "Company Management":
    # Render the Company Management page (registration + list)
    render_company_page()

# End of file