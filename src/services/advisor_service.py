"""Business Advisor, Smart Alerts, Goal Tracker, and Safe Demo Mode service."""

import io

from src.services.auto_analysis_service import (
    compute_business_kpis,
    generate_ai_or_rule_explanation,
    run_full_automated_analysis,
)
from src.services.company_service import add_company, get_companies
from src.services.prediction_service import get_historical_data
from src.services.risk_service import get_risks


def load_synthetic_demo_data():
    """Create a synthetic SmartRetail (Demo) company and populate sample data."""
    demo_name = "SmartRetail (Demo)"
    existing = [c for c in get_companies() if c["company_name"] == demo_name]
    if existing:
        company_id = existing[0]["id"]
    else:
        add_company(demo_name, "Retail", "Medium")
        company_id = [c for c in get_companies() if c["company_name"] == demo_name][0]["id"]

    if not get_historical_data(company_id):
        demo_csv = io.StringIO(
            "date,revenue,sales,cost,profit\n"
            "2026-01-01,60000,600,40000,20000\n"
            "2026-02-01,58000,580,42000,16000\n"
            "2026-03-01,55000,540,44000,11000\n"
            "2026-04-01,52000,510,45000,7000\n"
        )
        run_full_automated_analysis(
            company_id=company_id,
            source=demo_csv,
            filename="smartretail_demo.csv",
            periods=3,
        )
    return company_id


def get_smart_business_alerts(company_id):
    """Detect unusual revenue declines, cost increases, and profitability changes."""
    rows = get_historical_data(company_id)
    if len(rows) < 2:
        return []

    alerts = []
    prev = rows[-2]
    curr = rows[-1]

    if prev["revenue"] > 0:
        rev_chg = ((curr["revenue"] - prev["revenue"]) / prev["revenue"]) * 100.0
        if rev_chg <= -5.0:
            alerts.append(
                {
                    "severity": "warning",
                    "title": f"Recent Revenue Drop ({rev_chg:.1f}%)",
                    "detail": f"Money earned fell from ${prev['revenue']:,.2f} to ${curr['revenue']:,.2f}.",
                }
            )

    if prev["cost"] > 0:
        cost_chg = ((curr["cost"] - prev["cost"]) / prev["cost"]) * 100.0
        if cost_chg >= 5.0:
            alerts.append(
                {
                    "severity": "warning",
                    "title": f"Rising Costs ({cost_chg:.1f}%)",
                    "detail": f"Money spent rose from ${prev['cost']:,.2f} to ${curr['cost']:,.2f}.",
                }
            )

    if curr["profit"] < prev["profit"]:
        alerts.append(
            {
                "severity": "danger",
                "title": "Profitability Decline",
                "detail": f"Profit dropped from ${prev['profit']:,.2f} to ${curr['profit']:,.2f}.",
            }
        )

    return alerts


def evaluate_business_goals(company_id, target_revenue, target_profit):
    """Compare latest monthly actuals against user-defined business targets."""
    rows = get_historical_data(company_id)
    if not rows:
        return None

    latest = rows[-1]
    rev_gap = round(float(latest["revenue"]) - float(target_revenue), 2)
    prof_gap = round(float(latest["profit"]) - float(target_profit), 2)
    return {
        "latest_date": latest["record_date"],
        "actual_revenue": float(latest["revenue"]),
        "target_revenue": float(target_revenue),
        "revenue_gap": rev_gap,
        "actual_profit": float(latest["profit"]),
        "target_profit": float(target_profit),
        "profit_gap": prof_gap,
    }


def answer_business_question(company_id, question):
    """Answer a user's business question using actual SQLite records."""
    if not question or not str(question).strip():
        raise ValueError("Please enter a business question.")

    rows = get_historical_data(company_id)
    risks = get_risks(company_id=company_id)
    if not rows:
        return {
            "source": "Rule-Based Business Assistant (Offline)",
            "answer": "No historical business data is uploaded for this company yet. Upload a CSV first so I can answer using your real numbers.",
        }

    import pandas as pd

    df = pd.DataFrame([dict(r) for r in rows]).rename(columns={"record_date": "date"})
    kpis = compute_business_kpis(df)
    explanation = generate_ai_or_rule_explanation(
        {
            "question": question.strip(),
            "kpis": {k: v for k, v in kpis.items() if k not in ("monthly", "quarterly")},
            "risks": [r["risk_title"] for r in risks],
            "recommendation": "Focus on improving profit margin and controlling cost growth.",
        }
    )
    return {"source": explanation["source"], "answer": explanation["text"]}
