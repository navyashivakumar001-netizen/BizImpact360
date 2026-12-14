"""Automated end-to-end tests for the Automated Analysis pipeline."""

import importlib
import io
import os

import pytest


def _reload_modules():
    from src import config as cfg
    from src.db import database as db_mod
    from src.db import init_db
    from src.services import (
        auto_analysis_service,
        company_service,
        decision_service,
        prediction_service,
        risk_service,
        simulation_service,
    )

    for mod in (
        cfg.settings,
        db_mod,
        init_db,
        company_service,
        prediction_service,
        risk_service,
        simulation_service,
        decision_service,
        auto_analysis_service,
    ):
        importlib.reload(mod)
    return init_db, company_service, auto_analysis_service


@pytest.fixture()
def auto_env(tmp_path):
    """Provide an isolated temporary SQLite database per test."""
    previous_db_path = os.environ.get("APP_DB_PATH")
    test_db_path = tmp_path / "test_auto.db"
    os.environ["APP_DB_PATH"] = str(test_db_path)

    init_db, company_service, auto_analysis_service = _reload_modules()
    init_db.create_tables()

    try:
        yield company_service, auto_analysis_service
    finally:
        if previous_db_path is None:
            os.environ.pop("APP_DB_PATH", None)
        else:
            os.environ["APP_DB_PATH"] = previous_db_path
        _reload_modules()


def test_full_synthetic_retail_workflow(auto_env):
    company_service, auto_analysis_service = auto_env
    company_service.add_company("RetailMart", "Retail", "Medium")
    company_id = company_service.get_companies()[0]["id"]

    # Synthetic retail dataset with declining margin & rising cost + 1 duplicate
    retail_csv = io.StringIO(
        "order_date,total_revenue,units_sold,expenses,net_profit\n"
        "2026-01-01,50000,500,35000,15000\n"
        "2026-02-01,48000,480,38000,10000\n"
        "2026-03-01,45000,450,40000,5000\n"
        "2026-04-01,42000,410,41000,1000\n"
        "2026-04-01,42000,410,41000,1000\n"
    )

    bundle = auto_analysis_service.run_full_automated_analysis(
        company_id=company_id,
        source=retail_csv,
        filename="retail_synthetic.csv",
        periods=2,
    )

    assert bundle["quality_report"]["raw_rows"] == 5
    assert bundle["quality_report"]["valid_rows"] == 4
    assert bundle["quality_report"]["duplicate_rows_count"] == 1
    assert bundle["kpis"]["revenue_growth_pct"] < 0
    assert bundle["kpis"]["cost_growth_pct"] > 0
    assert len(bundle["risk_indicators"]) >= 2
    assert len(bundle["forecast"]["forecast"]) == 2
    assert "revenue" in bundle["forecast"]["backtest"]
    assert len(bundle["scenarios"]) == 3
    assert "does not guarantee business success" in bundle["decision"]["recommendation_summary"]
    assert bundle["explanation"]["text"]

    report_md = auto_analysis_service.build_automated_executive_report("RetailMart", bundle)
    assert "BizImpact 360 Automated Executive Report" in report_md
