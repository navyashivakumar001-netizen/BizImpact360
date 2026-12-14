import streamlit as st

from src.config import settings
from src.db.init_db import create_tables
from src.ui.advisor_page import render_advisor_page
from src.ui.auto_analysis_page import render_auto_analysis_page
from src.ui.company_page import render_company_page
from src.ui.dashboard_page import render_dashboard_page
from src.ui.decision_page import render_decision_page
from src.ui.impact_page import render_impact_page
from src.ui.prediction_page import render_prediction_page
from src.ui.process_page import render_process_page
from src.ui.reports_page import render_reports_page
from src.ui.requirements_page import render_requirements_page
from src.ui.risk_page import render_risk_page
from src.ui.simulation_page import render_simulation_page
from src.ui.theme import apply_enterprise_theme, render_module_placeholder

# -------------------------------------------------
# PAGE CONFIGURATION
# -------------------------------------------------

st.set_page_config(
    page_title="BizImpact 360",
    page_icon="📊",
    layout="wide",
)

# Ensure the SQLite schema exists (idempotent)
create_tables()

# Apply enterprise theme
apply_enterprise_theme()

# -------------------------------------------------
# SIDEBAR NAVIGATION
# -------------------------------------------------

st.sidebar.title("📊 BizImpact 360")
st.sidebar.caption("Business Impact & Decision Intelligence")

mode_label = "OFFLINE MODE • SQLite" if settings.is_offline() else "HYBRID MODE"
st.sidebar.caption(f"Status: {mode_label}")
st.sidebar.divider()

NAV_ITEMS = {
    "📈 Business Overview": "Dashboard",
    "🤖 Automatic Business Check": "Automated Analysis",
    "💡 Business Advisor": "Business Advisor",
    "🏢 Your Company": "Company Management",
    "📋 Business Needs": "Requirements",
    "🎯 Decision Impact": "Impact Analysis",
    "⚙️ Process Improvement": "Process Analysis",
    "🔮 Try Different Options": "What-if Simulation",
    "⚠️ What Could Go Wrong?": "Risk Analysis",
    "📉 What May Happen Next": "Future Prediction",
    "🧠 Choose the Best Option": "Decision Intelligence",
    "📄 Business Reports": "Reports",
}

selected_label = st.sidebar.radio(
    "Navigation",
    list(NAV_ITEMS.keys()),
)
menu = NAV_ITEMS[selected_label]

# -------------------------------------------------
# PAGE ROUTING (ALL 10 NAVIGATION OPTIONS)
# -------------------------------------------------

PLACEHOLDER_SPECS = {
    "Impact Analysis": {
        "subtitle": "Evaluate how proposed business changes affect departments, stakeholders, and operations.",
        "purpose": "Quantify cross-functional dependencies and operational impact before implementing requirements.",
        "analyses": [
            "Departmental and stakeholder impact mapping",
            "Requirement-to-capability dependency scoring",
            "Operational disruption severity assessment",
        ],
        "expected_inputs": [
            "Registered company profiles",
            "Saved business requirements and priorities",
            "Department and stakeholder mappings",
        ],
        "expected_outputs": [
            "Impact severity matrix",
            "Affected stakeholder summary",
            "Readiness and change-effort indicators",
        ],
    },
    "Process Analysis": {
        "subtitle": "Analyze business workflows, bottlenecks, and handoff dependencies.",
        "purpose": "Identify inefficiencies, cycle-time delays, and process gaps across business operations.",
        "analyses": [
            "Workflow step and bottleneck detection",
            "Process cycle-time and handoff evaluation",
            "Automation opportunity identification",
        ],
        "expected_inputs": [
            "Company operational context",
            "Process steps and requirement links",
            "Estimated effort or duration parameters",
        ],
        "expected_outputs": [
            "Bottleneck diagnostic summary",
            "Process efficiency breakdown",
            "Prioritized improvement candidates",
        ],
    },
    "What-if Simulation": {
        "subtitle": "Model alternative scenarios and compare outcomes before committing resources.",
        "purpose": "Allow decision-makers to test parameter changes offline and observe projected trade-offs.",
        "analyses": [
            "Cost, timeline, and resource sensitivity modeling",
            "Side-by-side scenario comparison",
            "Constraint and capacity stress testing",
        ],
        "expected_inputs": [
            "Baseline company and requirement data",
            "Scenario variables (budget, timeline, scope)",
            "Assumption ranges",
        ],
        "expected_outputs": [
            "Scenario comparison table",
            "Projected cost vs. benefit trade-offs",
            "Recommended scenario parameters",
        ],
    },
    "Risk Analysis": {
        "subtitle": "Identify, score, and track operational, financial, and delivery risks.",
        "purpose": "Provide structured offline risk assessment linked to business requirements.",
        "analyses": [
            "Likelihood x Impact risk scoring",
            "High-priority requirement risk exposure",
            "Mitigation coverage tracking",
        ],
        "expected_inputs": [
            "Requirements and priority levels",
            "Risk categories, likelihood, and severity ratings",
            "Mitigation action plans",
        ],
        "expected_outputs": [
            "Risk register and heat map",
            "Top critical risks summary",
            "Mitigation status tracking",
        ],
    },
    "Future Prediction": {
        "subtitle": "Forecast business trends and projected outcomes from historical data.",
        "purpose": "Estimate future workload, requirement completion trends, and business trajectory.",
        "analyses": [
            "Requirement backlog and completion trend forecasting",
            "Projected capacity demand",
            "Directional performance outlook",
        ],
        "expected_inputs": [
            "Historical company and requirement records",
            "Time-horizon selection",
            "Trend assumptions",
        ],
        "expected_outputs": [
            "Forecast charts with confidence bounds",
            "Projected milestone outlook",
            "Early-warning indicators",
        ],
    },
    "Decision Intelligence": {
        "subtitle": "Compare strategic alternatives using structured multi-criteria scoring.",
        "purpose": "Support transparent, repeatable executive decisions backed by local data.",
        "analyses": [
            "Weighted multi-criteria decision analysis (MCDA)",
            "Trade-off ranking across cost, risk, and impact",
            "Decision rationale documentation",
        ],
        "expected_inputs": [
            "Candidate decision options",
            "Evaluation criteria and weights",
            "Linked impact and risk scores",
        ],
        "expected_outputs": [
            "Ranked decision matrix",
            "Criteria contribution breakdown",
            "Audit-ready decision summary",
        ],
    },
    "Reports": {
        "subtitle": "Generate offline executive summaries and structured exports.",
        "purpose": "Produce shareable local reports from SQLite data without requiring internet access.",
        "analyses": [
            "Company and requirement portfolio summaries",
            "Status and priority breakdown exports",
            "Executive briefing compilation",
        ],
        "expected_inputs": [
            "Selected company or portfolio scope",
            "Report template and sections",
            "Filter criteria",
        ],
        "expected_outputs": [
            "Downloadable CSV / Markdown / HTML summaries",
            "Executive KPI snapshot",
            "Filtered requirement registers",
        ],
    },
}

if menu == "Dashboard":
    render_dashboard_page()
elif menu == "Automated Analysis":
    render_auto_analysis_page()
elif menu == "Business Advisor":
    render_advisor_page()
elif menu == "Company Management":
    render_company_page()
elif menu == "Requirements":
    render_requirements_page()
elif menu == "Impact Analysis":
    render_impact_page()
elif menu == "Process Analysis":
    render_process_page()
elif menu == "What-if Simulation":
    render_simulation_page()
elif menu == "Risk Analysis":
    render_risk_page()
elif menu == "Future Prediction":
    render_prediction_page()
elif menu == "Decision Intelligence":
    render_decision_page()
elif menu == "Reports":
    render_reports_page()
elif menu in PLACEHOLDER_SPECS:
    spec = PLACEHOLDER_SPECS[menu]
    render_module_placeholder(
        title=menu,
        subtitle=spec["subtitle"],
        purpose=spec["purpose"],
        analyses=spec["analyses"],
        expected_inputs=spec["expected_inputs"],
        expected_outputs=spec["expected_outputs"],
    )
