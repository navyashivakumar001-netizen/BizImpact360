"""Business Health Score and data-driven Business Insights service."""

from src.services.company_service import get_companies
from src.services.impact_service import get_impact_analyses
from src.services.process_service import get_process_analyses
from src.services.requirements_service import get_requirements
from src.services.risk_service import get_risks

DEFAULT_HEALTH_WEIGHTS = {
    "requirements_completion": 0.30,
    "risk_posture": 0.30,
    "process_efficiency": 0.20,
    "impact_readiness": 0.20,
}


def calculate_business_health(company_id=None, weights=None):
    """Calculate a transparent Business Health Score (0-100) from actual SQLite records.

    Returns calculated component scores, explicit missing-data flags, and
    data-backed insights. Never invents metrics for missing modules.
    """
    active_weights = dict(weights or DEFAULT_HEALTH_WEIGHTS)
    companies = get_companies()
    requirements = get_requirements(company_id=company_id)
    risks = get_risks(company_id=company_id)
    processes = get_process_analyses(company_id=company_id)
    impacts = get_impact_analyses(company_id=company_id)

    missing_data = []
    components = {}
    insights = []

    # 1. Requirements Completion
    if requirements:
        completed = sum(1 for r in requirements if r["status"] == "Completed")
        in_prog = sum(1 for r in requirements if r["status"] == "In Progress")
        req_score = round(((completed + 0.5 * in_prog) / len(requirements)) * 100.0, 2)
        components["requirements_completion"] = req_score
        pending_high = sum(
            1
            for r in requirements
            if r["status"] == "Pending" and r["priority"] == "High"
        )
        if pending_high > 0:
            insights.append(
                {
                    "type": "warning",
                    "basis": "Calculated",
                    "title": f"{pending_high} High-Priority Requirement(s) Pending",
                    "detail": "Prioritize pending high-priority requirements to improve execution velocity.",
                }
            )
    else:
        missing_data.append("Requirements")

    # 2. Risk Posture (100 - avg normalized risk_score*4)
    if risks:
        avg_risk_pct = sum((r["risk_score"] / 25.0) * 100.0 for r in risks) / len(risks)
        risk_posture = round(max(0.0, 100.0 - avg_risk_pct), 2)
        components["risk_posture"] = risk_posture
        critical_open = sum(
            1
            for r in risks
            if r["risk_level"] in ("Critical", "High") and r["status"] != "Resolved"
        )
        if critical_open > 0:
            insights.append(
                {
                    "type": "warning",
                    "basis": "Calculated",
                    "title": f"{critical_open} Unresolved High/Critical Risk(s)",
                    "detail": "Active mitigation is recommended for open high-severity risks.",
                }
            )
    else:
        missing_data.append("Risk Analysis")

    # 3. Process Efficiency
    if processes:
        avg_eff = sum(max(0.0, min(100.0, p["efficiency_improvement_pct"])) for p in processes) / len(processes)
        components["process_efficiency"] = round(avg_eff, 2)
        total_saved = round(sum(p["cost_saved"] for p in processes), 2)
        if total_saved > 0:
            insights.append(
                {
                    "type": "opportunity",
                    "basis": "Calculated",
                    "title": f"Identified ${total_saved:,.2f} in Process Cost Savings",
                    "detail": "Proposed workflow improvements show measurable operational savings.",
                }
            )
    else:
        missing_data.append("Process Analysis")

    # 4. Impact Readiness
    if impacts:
        avg_imp = sum(i["overall_impact_score"] for i in impacts) / len(impacts)
        # Moderate/controlled impact scores higher readiness than unmitigated 100
        components["impact_readiness"] = round(max(0.0, 100.0 - (avg_imp * 0.5)), 2)
    else:
        missing_data.append("Impact Analysis")

    if not companies:
        missing_data.append("Companies")

    if components:
        available_weight = sum(active_weights[k] for k in components)
        weighted_sum = sum(components[k] * active_weights[k] for k in components)
        health_score = round(weighted_sum / available_weight, 2) if available_weight > 0 else 0.0
    else:
        health_score = None

    if health_score is None:
        grade = "Insufficient Data"
    elif health_score >= 80:
        grade = "Strong"
    elif health_score >= 60:
        grade = "Moderate"
    else:
        grade = "Needs Attention"

    if missing_data:
        insights.append(
            {
                "type": "info",
                "basis": "Missing Data",
                "title": "Incomplete Portfolio Coverage",
                "detail": f"No records found yet for: {', '.join(missing_data)}.",
            }
        )

    return {
        "health_score": health_score,
        "grade": grade,
        "components": components,
        "missing_data": missing_data,
        "insights": insights,
    }
