"""End-to-end integration and restart-persistence test using SmartRetail data."""

import importlib
import io
import os

import pytest


def _reload_all():
    from src import config as cfg
    from src.db import database as db_mod
    from src.db import init_db
    from src.services import (
        auto_analysis_service,
        company_service,
        decision_service,
        insights_service,
        prediction_service,
        risk_service,
    )

    for mod in (
        cfg.settings,
        db_mod,
        init_db,
        company_service,
        prediction_service,
        risk_service,
        decision_service,
        insights_service,
        auto_analysis_service,
    ):
        importlib.reload(mod)
    return (
        init_db,
        company_service,
        prediction_service,
        risk_service,
        decision_service,
        insights_service,
        auto_analysis_service,
    )


@pytest.fixture()
def e2e_env(tmp_path):
    """Isolated temporary SQLite database for end-to-end testing."""
    previous_db_path = os.environ.get("APP_DB_PATH")
    test_db_path = tmp_path / "test_smartretail_e2e.db"
    os.environ["APP_DB_PATH"] = str(test_db_path)

    mods = _reload_all()
    mods[0].create_tables()

    try:
        yield mods[1:]
    finally:
        if previous_db_path is None:
            os.environ.pop("APP_DB_PATH", None)
        else:
            os.environ["APP_DB_PATH"] = previous_db_path
        _reload_all()


def test_smartretail_e2e_and_restart_persistence(e2e_env):
    (
        company_service,
        prediction_service,
        risk_service,
        decision_service,
        insights_service,
        auto_analysis_service,
    ) = e2e_env

    # 1. Register SmartRetail
    company_service.add_company("SmartRetail", "Retail", "Medium")
    company_id = company_service.get_companies()[0]["id"]

    # 2. Upload dataset once and run full automated analysis
    smartretail_csv = io.StringIO(
        "date,revenue,sales,cost,profit\n"
        "2026-01-01,60000,600,40000,20000\n"
        "2026-02-01,58000,580,42000,16000\n"
        "2026-03-01,55000,540,44000,11000\n"
        "2026-04-01,52000,510,45000,7000\n"
    )
    bundle = auto_analysis_service.run_full_automated_analysis(
        company_id=company_id,
        source=smartretail_csv,
        filename="smartretail.csv",
        periods=3,
    )

    assert bundle["quality_report"]["valid_rows"] == 4
    assert bundle["kpis"]["total_revenue"] == 225000.0
    assert len(bundle["risk_indicators"]) >= 1
    assert len(bundle["forecast"]["forecast"]) == 3
    assert len(bundle["scenarios"]) == 3
    assert bundle["explanation"]["source"]
    assert bundle["explanation"]["text"]

    # 3. Approve a detected risk and save decision recommendation
    top_risk = bundle["risk_indicators"][0]
    risk_service.add_risk(
        company_id=company_id,
        risk_title=top_risk["risk_title"],
        description=top_risk["evidence"],
        risk_category=top_risk["risk_category"],
        probability=top_risk["probability"],
        severity=top_risk["severity"],
        mitigation_strategy=top_risk["mitigation_strategy"],
        status="Open",
    )
    decision_service.save_decision_evaluation(
        company_id,
        "SmartRetail Strategy",
        bundle["decision"]["recommended"],
        bundle["decision"]["recommendation_summary"],
    )

    # 4. Simulate application restart by reloading all modules
    (
        _,
        reloaded_company,
        reloaded_pred,
        reloaded_risk,
        reloaded_decision,
        reloaded_insights,
        _,
    ) = _reload_all()

    assert len(reloaded_company.get_companies()) == 1
    assert len(reloaded_pred.get_historical_data(company_id)) == 4
    assert len(reloaded_risk.get_risks(company_id=company_id)) == 1
    assert len(reloaded_decision.get_saved_decisions(company_id=company_id)) == 1
    health = reloaded_insights.calculate_business_health(company_id=company_id)
    assert health["health_score"] is not None
