"""Automated tests for the Risk Analysis module."""

import importlib
import os

import pytest


def _reload_modules():
    from src import config as cfg
    from src.db import database as db_mod
    from src.db import init_db
    from src.services import (
        company_service,
        impact_service,
        requirements_service,
        risk_service,
    )

    importlib.reload(cfg.settings)
    importlib.reload(db_mod)
    importlib.reload(init_db)
    importlib.reload(company_service)
    importlib.reload(requirements_service)
    importlib.reload(impact_service)
    importlib.reload(risk_service)
    return init_db, company_service, requirements_service, impact_service, risk_service


@pytest.fixture()
def risk_env(tmp_path):
    """Provide an isolated temporary SQLite database per test."""
    previous_db_path = os.environ.get("APP_DB_PATH")
    test_db_path = tmp_path / "test_risk.db"
    os.environ["APP_DB_PATH"] = str(test_db_path)

    modules = _reload_modules()
    modules[0].create_tables()

    try:
        yield modules[1:]
    finally:
        if previous_db_path is None:
            os.environ.pop("APP_DB_PATH", None)
        else:
            os.environ["APP_DB_PATH"] = previous_db_path
        _reload_modules()


def test_calculate_risk_score_boundaries(risk_env):
    _, _, _, risk_service = risk_env
    assert risk_service.calculate_risk_score(1, 4) == {"risk_score": 4, "risk_level": "Low"}
    assert risk_service.calculate_risk_score(2, 3) == {"risk_score": 6, "risk_level": "Moderate"}
    assert risk_service.calculate_risk_score(4, 4) == {"risk_score": 16, "risk_level": "High"}
    assert risk_service.calculate_risk_score(5, 5) == {"risk_score": 25, "risk_level": "Critical"}

    with pytest.raises(ValueError):
        risk_service.calculate_risk_score(0, 3)
    with pytest.raises(ValueError):
        risk_service.calculate_risk_score(3, 6)


def test_add_get_update_delete_risk(risk_env):
    company_service, requirements_service, impact_service, risk_service = risk_env
    company_service.add_company("Shield FinTech", "Finance", "Medium")
    company_id = company_service.get_companies()[0]["id"]

    req_id = requirements_service.add_requirement(
        company_id=company_id,
        requirement_name="Offline Ledger Backup",
        priority="High",
        status="Pending",
    )
    ia_id = impact_service.add_impact_analysis(
        company_id=company_id,
        requirement_id=req_id,
        affected_departments=["Finance", "IT"],
        affected_stakeholders=["Customers"],
        financial_impact_amount=40000.0,
        operational_impact_level="High",
    )

    risk_id = risk_service.add_risk(
        company_id=company_id,
        risk_title="Local Disk Corruption",
        description="Unencrypted or corrupted local backup file",
        risk_category="Technical",
        probability=4,
        severity=5,
        mitigation_strategy="Add checksum verification",
        status="Open",
        requirement_id=req_id,
        impact_analysis_id=ia_id,
    )
    assert isinstance(risk_id, int) and risk_id > 0

    rows = risk_service.get_risks(company_id=company_id)
    assert len(rows) == 1
    assert rows[0]["risk_score"] == 20
    assert rows[0]["risk_level"] == "Critical"
    assert rows[0]["requirement_id"] == req_id
    assert rows[0]["impact_analysis_id"] == ia_id

    assert risk_service.update_risk_status(risk_id, "Mitigating", "Automated daily checksums") is True
    updated = risk_service.get_risks(company_id=company_id)[0]
    assert updated["status"] == "Mitigating"
    assert updated["mitigation_strategy"] == "Automated daily checksums"

    assert risk_service.delete_risk(risk_id) is True
    assert risk_service.get_risks(company_id=company_id) == []


def test_risk_invalid_foreign_keys(risk_env):
    company_service, _, _, risk_service = risk_env
    company_service.add_company("Core Ops", "IT", "Small")
    company_id = company_service.get_companies()[0]["id"]

    with pytest.raises(ValueError, match="does not exist"):
        risk_service.add_risk(99999, "Bad Company", risk_category="Operational", probability=2, severity=2)

    with pytest.raises(ValueError, match="does not exist"):
        risk_service.add_risk(company_id, "Bad Req", risk_category="Operational", probability=2, severity=2, requirement_id=99999)
