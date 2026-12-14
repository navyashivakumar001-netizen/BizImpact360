"""Service layer for Decision Intelligence (MCDA) and SQLite persistence."""

from src.db.database import get_connection
from src.services.impact_service import get_impact_analyses
from src.services.prediction_service import generate_business_forecast
from src.services.process_service import get_process_analyses
from src.services.risk_service import get_risks
from src.services.simulation_service import get_scenarios

DEFAULT_WEIGHTS = {
    "financial": 25.0,
    "efficiency": 25.0,
    "risk": 20.0,
    "stakeholder": 15.0,
    "forecast": 15.0,
}


def validate_weights(weights):
    """Validate that all 5 criteria weights are non-negative and total 100%."""
    required = ("financial", "efficiency", "risk", "stakeholder", "forecast")
    for key in required:
        if key not in weights:
            raise ValueError(f"Missing weight for criterion '{key}'.")
        if float(weights[key]) < 0:
            raise ValueError(f"Weight for '{key}' cannot be negative.")

    total = sum(float(weights[k]) for k in required)
    if abs(total - 100.0) > 0.01:
        raise ValueError(f"Criteria weights must total 100% (currently {total:.2f}%).")
    return {k: float(weights[k]) for k in required}


def _clamp_0_100(val):
    return round(max(0.0, min(100.0, float(val))), 2)


def collect_company_evidence(company_id):
    """Retrieve available evidence across all analytical modules for a company."""
    impacts = get_impact_analyses(company_id=company_id)
    risks = get_risks(company_id=company_id)
    processes = get_process_analyses(company_id=company_id)
    simulations = get_scenarios(company_id=company_id)

    try:
        forecast = generate_business_forecast(company_id=company_id, periods=1)
    except ValueError:
        forecast = None

    missing_modules = []
    if not impacts:
        missing_modules.append("Impact Analysis")
    if not risks:
        missing_modules.append("Risk Analysis")
    if not processes:
        missing_modules.append("Process Analysis")
    if not simulations:
        missing_modules.append("What-if Simulation")
    if forecast is None:
        missing_modules.append("Future Prediction")

    return {
        "impacts": impacts,
        "risks": risks,
        "processes": processes,
        "simulations": simulations,
        "forecast": forecast,
        "missing_modules": missing_modules,
    }


def evaluate_alternative(alternative_name, raw_scores, weights, missing_modules=None):
    """Normalize positive/negative criteria (0-100) and compute weighted score.

    Positive criteria (higher = better): financial, efficiency, forecast.
    Negative criteria (higher raw = worse, inverted via 100 - raw): risk, stakeholder.
    Missing risk data is never treated as zero risk.
    """
    if not alternative_name or not str(alternative_name).strip():
        raise ValueError("Alternative name cannot be empty.")

    valid_weights = validate_weights(weights)
    missing = list(missing_modules or [])

    fin_norm = _clamp_0_100(raw_scores.get("financial", 50.0))
    eff_norm = _clamp_0_100(raw_scores.get("efficiency", 50.0))
    fc_norm = _clamp_0_100(raw_scores.get("forecast", 50.0))

    # Negative criteria: invert so higher normalized score = lower risk/disruption
    raw_risk = _clamp_0_100(raw_scores.get("risk", 50.0))
    raw_stake = _clamp_0_100(raw_scores.get("stakeholder", 50.0))
    risk_norm = round(100.0 - raw_risk, 2)
    stake_norm = round(100.0 - raw_stake, 2)

    normalized = {
        "financial": fin_norm,
        "efficiency": eff_norm,
        "risk": risk_norm,
        "stakeholder": stake_norm,
        "forecast": fc_norm,
    }

    weighted_score = round(
        sum((valid_weights[k] / 100.0) * normalized[k] for k in valid_weights),
        2,
    )

    advantages = []
    disadvantages = []
    if fin_norm >= 65:
        advantages.append(f"Strong financial score ({fin_norm}/100)")
    elif fin_norm < 40:
        disadvantages.append(f"Weak financial score ({fin_norm}/100)")

    if eff_norm >= 65:
        advantages.append(f"High operational efficiency ({eff_norm}/100)")
    elif eff_norm < 40:
        disadvantages.append(f"Low operational efficiency ({eff_norm}/100)")

    if risk_norm >= 65:
        advantages.append(f"Favorable risk profile ({risk_norm}/100)")
    elif risk_norm < 45:
        disadvantages.append(f"Elevated risk exposure (raw risk {raw_risk}/100)")

    if fc_norm >= 65:
        advantages.append(f"Positive forecast outlook ({fc_norm}/100)")

    if missing:
        disadvantages.append(
            f"Incomplete evidence: missing {', '.join(missing)} data (conservative defaults used)"
        )

    return {
        "alternative_name": str(alternative_name).strip(),
        "normalized": normalized,
        "weighted_score": weighted_score,
        "advantages": advantages or ["Balanced performance across criteria"],
        "disadvantages": disadvantages or ["No major weaknesses identified"],
    }


def compare_alternatives(company_id, decision_title, alternatives, weights):
    """Evaluate and rank decision alternatives using company evidence."""
    if not decision_title or not str(decision_title).strip():
        raise ValueError("Decision title cannot be empty.")
    if not alternatives:
        raise ValueError("At least one decision alternative is required.")

    evidence = collect_company_evidence(company_id)
    evaluated = [
        evaluate_alternative(
            alt["name"],
            alt["scores"],
            weights,
            missing_modules=evidence["missing_modules"],
        )
        for alt in alternatives
    ]
    ranked = sorted(evaluated, key=lambda x: x["weighted_score"], reverse=True)
    best = ranked[0]

    summary = (
        f"Recommended Alternative: '{best['alternative_name']}' "
        f"(Weighted Score: {best['weighted_score']}/100). "
        "This recommendation is an evidence-based decision aid and does not guarantee business success."
    )

    return {
        "decision_title": str(decision_title).strip(),
        "evidence": evidence,
        "ranked_alternatives": ranked,
        "recommended": best,
        "recommendation_summary": summary,
    }


def save_decision_evaluation(company_id, decision_title, evaluated_alt, notes=""):
    """Persist an evaluated decision alternative to SQLite."""
    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        norm = evaluated_alt["normalized"]
        cursor.execute(
            """
            INSERT INTO decisions (
                company_id,
                decision_title,
                alternative_name,
                financial_score,
                efficiency_score,
                risk_score,
                stakeholder_score,
                forecast_score,
                weighted_score,
                recommendation_notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                company_id,
                str(decision_title).strip(),
                evaluated_alt["alternative_name"],
                norm["financial"],
                norm["efficiency"],
                norm["risk"],
                norm["stakeholder"],
                norm["forecast"],
                evaluated_alt["weighted_score"],
                notes,
            ),
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        if connection is not None:
            connection.close()


def get_saved_decisions(company_id=None):
    """Retrieve saved decision evaluations from SQLite."""
    query = """
        SELECT d.*, c.company_name
        FROM decisions d
        LEFT JOIN companies c ON d.company_id = c.id
    """
    params = []
    if company_id is not None:
        query += " WHERE d.company_id = ?"
        params.append(company_id)
    query += " ORDER BY d.id DESC"

    connection = None
    try:
        connection = get_connection()
        return connection.execute(query, tuple(params)).fetchall()
    finally:
        if connection is not None:
            connection.close()
