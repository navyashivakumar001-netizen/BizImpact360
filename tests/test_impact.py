"""Automated tests for the Impact Analysis module."""

import importlib
import os

import pytest


def _reload_modules():
    from src import config as cfg
    from src.db import database as db_mod
    from src.db import init_db
    from src.services import company_service, impact_service, requirements_service

    importlib.reload(cfg.settings)
    importlib.reload(db_mod)
    importlib.reload(init_db)
    importlib.reload(company_service)
    importlib.reload(requirements_service)
    importlib.reload(impact_service)
    return init_db, company_service, requirements_service, impact_service


@pytest.fixture()
def impact_env(tmp_path):
    """Provide an isolated temporary SQLite database per test."""
    previous_db_path = os.environ.get("APP_DB_PATH")
    test_db_path = tmp_path / "test_impact.db"
    os.environ["APP_DB_PATH"] = str(test_db_path)

    init_db, company_service, requirements_service, impact_service = _reload_modules()
    init_db.create_tables()

    try:
        yield company_service, requirements_service, impact_service
    finally:
        if previous_db_path is None:
            os.environ.pop("APP_DB_PATH", None)
        else:
            os.environ["APP_DB_PATH"] = previous_db_path
        _reload_modules()


def test_calculate_impact_scores_formula(impact_env):
    _, _, impact_service = impact_env
    result = impact_service.calculate_impact_scores(
        affected_departments=["Finance", "IT"],
        affected_stakeholders=["Executive Leadership", "Customers"],
        financial_impact_amount=50000.0,
        operational_impact_level="High",
    )
    # 0.35*50 + 0.30*75 + 0.20*30 + 0.15*36 = 17.5 + 22.5 + 6.0 + 5.4 = 51.4
    assert result["financial_impact_score"] == 50.0
    assert result["operational_impact_score"] == 75.0
    assert result["department_score"] == 30.0
    assert result["stakeholder_score"] == 36.0
    assert result["overall_impact_score"] == 51.4
    assert result["impact_category"] == "High"


def test_add_and_get_impact_analysis(impact_env):
    company_service, requirements_service, impact_service = impact_env
    company_service.add_company("Apex Logistics", "Manufacturing", "Large")
    company_id = company_service.get_companies()[0]["id"]

    req_id = requirements_service.add_requirement(
        company_id=company_id,
        requirement_name="Automate Warehouse Routing",
        description="Deploy offline barcode routing",
        priority="High",
        status="Pending",
    )

    analysis_id = impact_service.add_impact_analysis(
        company_id=company_id,
        requirement_id=req_id,
        affected_departments=["Operations", "IT", "Supply Chain"],
        affected_stakeholders=["Department Heads", "End Users / Employees"],
        financial_impact_amount=100000.0,
        operational_impact_level="Critical",
        notes="High strategic priority",
    )
    assert isinstance(analysis_id, int) and analysis_id > 0

    rows = impact_service.get_impact_analyses(company_id=company_id)
    assert len(rows) == 1
    row = rows[0]
    assert row["id"] == analysis_id
    assert row["company_name"] == "Apex Logistics"
    assert row["requirement_name"] == "Automate Warehouse Routing"
    assert row["overall_impact_score"] == 79.4
    assert row["impact_category"] == "Critical"


def test_impact_validation_and_delete(impact_env):
    company_service, requirements_service, impact_service = impact_env
    company_service.add_company("Nova Health", "Healthcare", "Medium")
    c1 = company_service.get_companies()[0]["id"]
    company_service.add_company("Other Corp", "IT", "Small")
    c2 = company_service.get_companies()[0]["id"]

    req_id = requirements_service.add_requirement(
        company_id=c1,
        requirement_name="Patient Intake Portal",
        priority="Medium",
        status="Pending",
    )

    with pytest.raises(ValueError, match="does not exist"):
        impact_service.add_impact_analysis(c1, 99999, ["IT"], ["Customers"], 1000, "Low")

    with pytest.raises(ValueError, match="does not belong"):
        impact_service.add_impact_analysis(c2, req_id, ["IT"], ["Customers"], 1000, "Low")

    with pytest.raises(ValueError, match="non-negative"):
        impact_service.add_impact_analysis(c1, req_id, ["IT"], ["Customers"], -50, "Low")

    aid = impact_service.add_impact_analysis(c1, req_id, ["IT"], ["Customers"], 10000, "Low")
    assert impact_service.delete_impact_analysis(aid) is True
    assert impact_service.get_impact_analyses(company_id=c1) == []
