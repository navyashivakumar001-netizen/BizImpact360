"""Unified automated analysis pipeline for BizImpact 360.

Connects data ingestion, data quality, KPI computation, insights, automated
risk detection, chronological backtest forecasting, what-if scenarios,
decision intelligence, and optional local Ollama AI / rule-based explanations.
"""

import importlib.util
import json
import urllib.error
import urllib.request

import numpy as np
import pandas as pd

from src.services.decision_service import DEFAULT_WEIGHTS, compare_alternatives
from src.services.prediction_service import (
    REQUIRED_COLUMNS,
    forecast_series,
    generate_business_forecast,
    save_historical_data,
)
from src.services.risk_service import calculate_risk_score
from src.services.simulation_service import (
    calculate_scenario_financials,
    compare_against_baseline,
)

COLUMN_ALIASES = {
    "date": ("date", "record_date", "order_date", "period", "month"),
    "revenue": ("revenue", "total_revenue", "sales_revenue", "turnover"),
    "sales": ("sales", "units_sold", "volume", "sales_volume", "quantity"),
    "cost": ("cost", "total_cost", "expenses", "operational_cost"),
    "profit": ("profit", "net_profit", "gross_profit", "earnings"),
}


def _auto_map_columns(raw_columns):
    """Map raw column names to canonical required columns using aliases."""
    lower_map = {str(c).strip().lower(): str(c) for c in raw_columns}
    mapping = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in lower_map:
                mapping[canonical] = lower_map[alias]
                break
    return mapping


def ingest_business_dataset(source, filename="uploaded.csv", column_mapping=None):
    """Load CSV/Excel, map columns, clean data, and produce a data-quality report."""
    lower_name = str(filename).lower()
    if lower_name.endswith((".xlsx", ".xls")):
        if importlib.util.find_spec("openpyxl") is None:
            raise ValueError("Excel (.xlsx/.xls) support requires 'openpyxl' to be installed.")
        raw_df = pd.read_excel(source)
    else:
        raw_df = pd.read_csv(source)

    raw_rows = len(raw_df)
    detected_mapping = _auto_map_columns(raw_df.columns)
    if column_mapping:
        detected_mapping.update({k: v for k, v in column_mapping.items() if v})

    missing_cols = [c for c in REQUIRED_COLUMNS if c not in detected_mapping]
    if missing_cols:
        raise ValueError(
            f"Could not map required columns: {', '.join(missing_cols)}. "
            f"Available columns: {', '.join(map(str, raw_df.columns))}"
        )

    renamed = pd.DataFrame(
        {canon: raw_df[detected_mapping[canon]] for canon in REQUIRED_COLUMNS}
    )

    # Track quality issues before cleaning
    duplicate_rows = int(renamed.duplicated().sum())
    renamed["date"] = pd.to_datetime(renamed["date"], errors="coerce")
    for col in ("revenue", "sales", "cost", "profit"):
        renamed[col] = pd.to_numeric(renamed[col], errors="coerce")

    missing_values = int(renamed.isna().sum().sum())
    cleaned = renamed.dropna(subset=list(REQUIRED_COLUMNS)).drop_duplicates()
    if cleaned.empty:
        raise ValueError("No valid rows remain after cleaning missing/invalid values.")

    # Detect statistical outliers (|z| > 2.5) on numeric columns
    outlier_count = 0
    for col in ("revenue", "sales", "cost", "profit"):
        std = cleaned[col].std(ddof=0)
        if std and std > 0:
            z_scores = np.abs((cleaned[col] - cleaned[col].mean()) / std)
            outlier_count += int((z_scores > 2.5).sum())

    cleaned = cleaned.sort_values("date").reset_index(drop=True)
    cleaned["date"] = cleaned["date"].dt.strftime("%Y-%m-%d")

    quality_report = {
        "source_name": filename,
        "raw_rows": raw_rows,
        "valid_rows": len(cleaned),
        "missing_values_count": missing_values,
        "duplicate_rows_count": duplicate_rows,
        "outlier_count": outlier_count,
        "column_mapping": detected_mapping,
    }
    return cleaned, quality_report


def compute_business_kpis(df):
    """Compute aggregate financial, growth, and periodic performance KPIs."""
    work = df.copy()
    work["date_dt"] = pd.to_datetime(work["date"])
    work = work.sort_values("date_dt")

    total_revenue = round(float(work["revenue"].sum()), 2)
    total_cost = round(float(work["cost"].sum()), 2)
    net_profit = round(float(work["profit"].sum()), 2)
    profit_margin_pct = (
        0.0 if total_revenue == 0 else round((net_profit / total_revenue) * 100.0, 2)
    )

    if len(work) >= 2:
        first_rev = float(work["revenue"].iloc[0])
        last_rev = float(work["revenue"].iloc[-1])
        revenue_growth_pct = (
            0.0 if first_rev == 0 else round(((last_rev - first_rev) / abs(first_rev)) * 100.0, 2)
        )
        first_cost = float(work["cost"].iloc[0])
        last_cost = float(work["cost"].iloc[-1])
        cost_growth_pct = (
            0.0 if first_cost == 0 else round(((last_cost - first_cost) / abs(first_cost)) * 100.0, 2)
        )
        sales_delta = float(work["sales"].iloc[-1]) - float(work["sales"].iloc[0])
        sales_trend = "Increasing" if sales_delta > 0 else ("Decreasing" if sales_delta < 0 else "Stable")
    else:
        revenue_growth_pct = 0.0
        cost_growth_pct = 0.0
        sales_trend = "Insufficient Data"

    monthly = (
        work.assign(period=work["date_dt"].dt.to_period("M").astype(str))
        .groupby("period", as_index=False)[["revenue", "cost", "profit", "sales"]]
        .sum()
    )
    quarterly = (
        work.assign(period=work["date_dt"].dt.to_period("Q").astype(str))
        .groupby("period", as_index=False)[["revenue", "cost", "profit", "sales"]]
        .sum()
    )

    return {
        "total_revenue": total_revenue,
        "total_cost": total_cost,
        "net_profit": net_profit,
        "profit_margin_pct": profit_margin_pct,
        "revenue_growth_pct": revenue_growth_pct,
        "cost_growth_pct": cost_growth_pct,
        "sales_trend": sales_trend,
        "avg_revenue": round(float(work["revenue"].mean()), 2),
        "avg_cost": round(float(work["cost"].mean()), 2),
        "avg_sales": round(float(work["sales"].mean()), 2),
        "monthly": monthly,
        "quarterly": quarterly,
    }


def generate_automated_insights(kpis, quality_report):
    """Generate explainable, evidence-backed business insights."""
    insights = []

    if kpis["revenue_growth_pct"] > 5:
        insights.append(
            {
                "category": "Growth",
                "title": f"Revenue grew by {kpis['revenue_growth_pct']}%",
                "explanation": "Top-line revenue increased from the first to the latest period.",
                "evidence": f"Total Revenue: ${kpis['total_revenue']:,.2f}; Growth: {kpis['revenue_growth_pct']}%",
            }
        )
    elif kpis["revenue_growth_pct"] < -5:
        insights.append(
            {
                "category": "Warning",
                "title": f"Revenue declined by {abs(kpis['revenue_growth_pct'])}%",
                "explanation": "Top-line revenue contracted between the earliest and latest periods.",
                "evidence": f"Total Revenue: ${kpis['total_revenue']:,.2f}; Growth: {kpis['revenue_growth_pct']}%",
            }
        )

    if kpis["cost_growth_pct"] > 5:
        insights.append(
            {
                "category": "Cost",
                "title": f"Operational costs rose by {kpis['cost_growth_pct']}%",
                "explanation": "Cost growth may compress net profit margins if revenue does not keep pace.",
                "evidence": f"Total Cost: ${kpis['total_cost']:,.2f}; Cost Growth: {kpis['cost_growth_pct']}%",
            }
        )

    if kpis["profit_margin_pct"] < 15:
        insights.append(
            {
                "category": "Margin",
                "title": f"Low net profit margin ({kpis['profit_margin_pct']}%)",
                "explanation": "Net profit margin is below 15%, indicating cost-optimization opportunities.",
                "evidence": f"Net Profit ${kpis['net_profit']:,.2f} / Revenue ${kpis['total_revenue']:,.2f}",
            }
        )
    else:
        insights.append(
            {
                "category": "Opportunity",
                "title": f"Healthy net profit margin ({kpis['profit_margin_pct']}%)",
                "explanation": "Strong margin provides buffer for strategic reinvestment.",
                "evidence": f"Net Profit ${kpis['net_profit']:,.2f} / Revenue ${kpis['total_revenue']:,.2f}",
            }
        )

    if quality_report["outlier_count"] > 0:
        insights.append(
            {
                "category": "Anomaly",
                "title": f"Detected {quality_report['outlier_count']} statistical outlier(s)",
                "explanation": "Values exceeded 2.5 standard deviations from the column mean.",
                "evidence": f"Outliers: {quality_report['outlier_count']} across {quality_report['valid_rows']} valid rows",
            }
        )

    return insights


def detect_potential_risks(kpis, quality_report):
    """Detect automated risk indicators (distinct from confirmed risks)."""
    indicators = []

    if kpis["revenue_growth_pct"] < 0:
        calc = calculate_risk_score(4, 4)
        indicators.append(
            {
                "risk_title": "Revenue Decline Indicator",
                "risk_category": "Financial",
                "probability": 4,
                "severity": 4,
                "risk_score": calc["risk_score"],
                "risk_level": calc["risk_level"],
                "evidence": f"Revenue growth is {kpis['revenue_growth_pct']}%.",
                "mitigation_strategy": "Review pricing, customer retention, and demand drivers.",
            }
        )

    if kpis["cost_growth_pct"] > 5:
        calc = calculate_risk_score(4, 3)
        indicators.append(
            {
                "risk_title": "Cost Escalation Indicator",
                "risk_category": "Operational",
                "probability": 4,
                "severity": 3,
                "risk_score": calc["risk_score"],
                "risk_level": calc["risk_level"],
                "evidence": f"Operational costs grew by {kpis['cost_growth_pct']}%.",
                "mitigation_strategy": "Audit vendor contracts and automate high-cost workflows.",
            }
        )

    if kpis["profit_margin_pct"] < 15:
        calc = calculate_risk_score(3, 4)
        indicators.append(
            {
                "risk_title": "Profit Margin Deterioration",
                "risk_category": "Financial",
                "probability": 3,
                "severity": 4,
                "risk_score": calc["risk_score"],
                "risk_level": calc["risk_level"],
                "evidence": f"Net profit margin is {kpis['profit_margin_pct']}%.",
                "mitigation_strategy": "Target 10% operational cost reduction or margin-accretive mix.",
            }
        )

    if kpis["sales_trend"] == "Decreasing":
        calc = calculate_risk_score(3, 3)
        indicators.append(
            {
                "risk_title": "Sales Volume Reduction",
                "risk_category": "Strategic",
                "probability": 3,
                "severity": 3,
                "risk_score": calc["risk_score"],
                "risk_level": calc["risk_level"],
                "evidence": "Sales volume declined from first to latest period.",
                "mitigation_strategy": "Launch targeted retention and promotional campaigns.",
            }
        )

    if quality_report["outlier_count"] > 0:
        calc = calculate_risk_score(2, 3)
        indicators.append(
            {
                "risk_title": "Unusual Business Pattern / Outliers",
                "risk_category": "Operational",
                "probability": 2,
                "severity": 3,
                "risk_score": calc["risk_score"],
                "risk_level": calc["risk_level"],
                "evidence": f"{quality_report['outlier_count']} outlier(s) detected in dataset.",
                "mitigation_strategy": "Investigate anomalous periods for data errors or one-off shocks.",
            }
        )

    return indicators


def run_forecast_with_backtest(company_id, periods=3):
    """Run linear regression forecast and chronological holdout backtesting."""
    forecast_bundle = generate_business_forecast(company_id, periods=periods)
    hist = forecast_bundle["historical"]
    backtest = {}

    if len(hist) >= 4:
        for col in ("revenue", "cost", "profit"):
            values = [float(r[col]) for r in hist]
            train, actual_last = values[:-1], values[-1]
            pred_last = forecast_series(train, periods=1)["forecast"][0]
            err = abs(actual_last - pred_last)
            backtest[col] = {
                "holdout_mae": round(err, 2),
                "holdout_rmse": round(err, 2),
            }

    forecast_bundle["backtest"] = backtest
    return forecast_bundle


def generate_automated_scenarios(kpis):
    """Generate baseline and alternative what-if scenarios from historical averages."""
    avg_rev = max(0.0, kpis["avg_revenue"])
    avg_sales = max(1.0, kpis["avg_sales"])
    avg_cost = max(0.0, kpis["avg_cost"])

    unit_price = avg_rev / avg_sales
    unit_cost = avg_cost / avg_sales

    base = calculate_scenario_financials(unit_price, avg_sales, unit_cost, 0.0)
    cost_opt = calculate_scenario_financials(unit_price, avg_sales, unit_cost * 0.90, 0.0)
    growth = calculate_scenario_financials(unit_price, avg_sales * 1.15, unit_cost * 1.05, 0.0)

    scenarios = [
        {"name": "Baseline (Historical Avg)", "is_baseline": True, **base},
        {"name": "Cost Optimization (-10% Unit Cost)", "is_baseline": False, **cost_opt},
        {"name": "Growth Expansion (+15% Volume, +5% Cost)", "is_baseline": False, **growth},
    ]
    for s in scenarios:
        comp = compare_against_baseline(s["profit"], base["profit"])
        s.update(comp)
    return scenarios


def generate_ai_or_rule_explanation(summary_payload, model="llama3.2"):
    """Use local Ollama LLM if running; otherwise return rule-based explanation."""
    try:
        req = urllib.request.Request("http://localhost:11434/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            tags_data = json.loads(resp.read().decode("utf-8"))
        models = [m.get("name", "") for m in tags_data.get("models", [])]
        if models:
            chosen_model = model if any(model in m for m in models) else models[0]
            prompt = (
                "Summarize these business analytics results concisely in 4 bullet points "
                "without inventing numbers:\n"
                f"{json.dumps(summary_payload, default=str)}"
            )
            payload = json.dumps(
                {"model": chosen_model, "prompt": prompt, "stream": False}
            ).encode("utf-8")
            gen_req = urllib.request.Request(
                "http://localhost:11434/api/generate",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(gen_req, timeout=8.0) as gen_resp:
                gen_data = json.loads(gen_resp.read().decode("utf-8"))
                text = gen_data.get("response", "").strip()
                if text:
                    return {"source": f"Local AI (Ollama: {chosen_model})", "text": text}
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        pass

    kpis = summary_payload["kpis"]
    risks = summary_payload["risks"]
    rec = summary_payload["recommendation"]
    text = (
        f"- **Money Earned & Spent:** Your business earned `${kpis['total_revenue']:,.2f}` "
        f"and spent `${kpis['total_cost']:,.2f}`, leaving `${kpis['net_profit']:,.2f}` in profit "
        f"({kpis['profit_margin_pct']}% profit percentage).\n"
        f"- **Direction:** Money earned changed by `{kpis['revenue_growth_pct']}%` and money spent "
        f"changed by `{kpis['cost_growth_pct']}%`.\n"
        f"- **What Could Go Wrong:** {len(risks)} potential issue(s) were spotted for your review.\n"
        f"- **Suggested Next Step:** {rec} *(Note: these numbers are based on your uploaded data and are not guarantees.)*"
    )
    return {"source": "Rule-Based Business Assistant (Offline)", "text": text}


def run_full_automated_analysis(company_id, source, filename="uploaded.csv", periods=3, column_mapping=None):
    """Execute the complete 9-phase automated analysis pipeline for a company."""
    cleaned_df, quality_report = ingest_business_dataset(
        source, filename=filename, column_mapping=column_mapping
    )
    save_historical_data(company_id, cleaned_df)
    kpis = compute_business_kpis(cleaned_df)
    insights = generate_automated_insights(kpis, quality_report)
    risk_indicators = detect_potential_risks(kpis, quality_report)
    forecast_bundle = run_forecast_with_backtest(company_id, periods=periods)
    scenarios = generate_automated_scenarios(kpis)

    # Build MCDA alternatives from automated scenarios
    alternatives = [
        {
            "name": s["name"],
            "scores": {
                "financial": min(100.0, max(0.0, 50.0 + s["profit_change_pct"])),
                "efficiency": 75.0 if "Optimization" in s["name"] else 60.0,
                "risk": min(100.0, max(20.0, len(risk_indicators) * 20.0)),
                "stakeholder": 30.0 if s["is_baseline"] else 45.0,
                "forecast": 70.0 if kpis["revenue_growth_pct"] >= 0 else 45.0,
            },
        }
        for s in scenarios
    ]
    decision = compare_alternatives(
        company_id, "Automated Strategic Assessment", alternatives, DEFAULT_WEIGHTS
    )

    explanation = generate_ai_or_rule_explanation(
        {
            "kpis": {k: v for k, v in kpis.items() if k not in ("monthly", "quarterly")},
            "risks": [r["risk_title"] for r in risk_indicators],
            "recommendation": decision["recommendation_summary"],
        }
    )

    return {
        "cleaned_df": cleaned_df,
        "quality_report": quality_report,
        "kpis": kpis,
        "insights": insights,
        "risk_indicators": risk_indicators,
        "forecast": forecast_bundle,
        "scenarios": scenarios,
        "decision": decision,
        "explanation": explanation,
    }


def build_automated_executive_report(company_name, bundle):
    """Compile all automated analysis outputs into a Markdown executive report."""
    q = bundle["quality_report"]
    k = bundle["kpis"]
    lines = [
        f"# BizImpact 360 Automated Executive Report — {company_name}",
        "",
        "## 1. Dataset & Data Quality Summary",
        f"- **Source:** {q['source_name']}",
        f"- **Valid / Raw Rows:** {q['valid_rows']} / {q['raw_rows']}",
        f"- **Missing Values Removed:** {q['missing_values_count']} | **Duplicates:** {q['duplicate_rows_count']} | **Outliers:** {q['outlier_count']}",
        "",
        "## 2. Business Performance KPIs",
        f"- **Total Revenue:** ${k['total_revenue']:,.2f} ({k['revenue_growth_pct']}% growth)",
        f"- **Total Cost:** ${k['total_cost']:,.2f} ({k['cost_growth_pct']}% growth)",
        f"- **Net Profit:** ${k['net_profit']:,.2f} ({k['profit_margin_pct']}% margin)",
        "",
        "## 3. Key Insights",
    ]
    for ins in bundle["insights"]:
        lines.append(f"- **{ins['title']}**: {ins['explanation']} ({ins['evidence']})")

    lines.append("")
    lines.append("## 4. Detected Risk Indicators")
    if bundle["risk_indicators"]:
        for rk in bundle["risk_indicators"]:
            lines.append(f"- **{rk['risk_title']}** ({rk['risk_level']}, Score {rk['risk_score']}/25): {rk['evidence']}")
    else:
        lines.append("- No automated risk indicators triggered.")

    lines.extend([
        "",
        "## 5. Decision Recommendation",
        f"- {bundle['decision']['recommendation_summary']}",
        "",
        f"## 6. Explanation ({bundle['explanation']['source']})",
        bundle["explanation"]["text"],
    ])
    return "\n".join(lines)
