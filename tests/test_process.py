"""Automated tests for the Process Analysis module."""

import importlib
import os

import pytest


def _reload_modules():
    from src import config as cfg
    from src.db import database as db_mod
    from src.db import init_db
    from src.services import company_service, process_service, requirements_service

    importlib.reload(cfg.settings)
    importlib.reload(db_mod)
    importlib.reload(init_db)
    importlib.reload(company_service)
    importlib.reload(requirements_service)
    importlib.reload(process_service)
    return init_db, company_service, requirements_service, process_service


@pytest.fixture()
def process_env(tmp_path):
    """Provide an isolated temporary SQLite database per test."""
    previous_db_path = os.environ.get("APP_DB_PATH")
    test_db_path = tmp_path / "test_process.db"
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


def test_calculate_process_metrics_and_zero_time(process_env):
    _, _, process_service = process_env

    metrics = process_service.calculate_process_metrics(
        current_time=10.0,
        proposed_time=4.0,
        current_cost=2000.0,
        proposed_cost=1200.0,
    )
    assert metrics["time_saved"] == 6.0
    assert metrics["cost_saved"] == 800.0
    assert metrics["efficiency_improvement_pct"] == 60.0

    # Zero current_time must not raise ZeroDivisionError
    zero_metrics = process_service.calculate_process_metrics(
        current_time=0.0,
        proposed_time=0.0,
        current_cost=500.0,
        proposed_cost=300.0,
    )
    assert zero_metrics["time_saved"] == 0.0
    assert zero_metrics["cost_saved"] == 200.0
    assert zero_metrics["efficiency_improvement_pct"] == 0.0


def test_add_get_delete_process_analysis(process_env):
    company_service, requirements_service, process_service = process_env
    company_service.add_company("FlowOps Inc", "Retail", "Medium")
    company_id = company_service.get_companies()[0]["id"]

    req_id = requirements_service.add_requirement(
        company_id=company_id,
        requirement_name="Automate Invoice Approval",
        priority="High",
        status="Pending",
    )

    pa_id = process_service.add_process_analysis(
        company_id=company_id,
        requirement_id=req_id,
        process_name="Invoice Approval Workflow",
        existing_process="Manual email sign-offs",
        proposed_process="Automated rule-based approval",
        process_steps="1. Upload\n2. Validate\n3. Approve",
        affected_departments=["Finance", "Operations"],
        current_time=8.0,
        proposed_time=2.0,
        current_cost=1500.0,
        proposed_cost=500.0,
    )
    assert isinstance(pa_id, int) and pa_id > 0

    rows = process_service.get_process_analyses(company_id=company_id)
    assert len(rows) == 1
    row = rows[0]
    assert row["process_name"] == "Invoice Approval Workflow"
    assert row["time_saved"] == 6.0
    assert row["cost_saved"] == 1000.0
    assert row["efficiency_improvement_pct"] == 75.0
    assert row["affected_departments"] == "Finance, Operations"

    assert process_service.delete_process_analysis(pa_id) is True
    assert process_service.get_process_analyses(company_id=company_id) == []


def test_process_validation_errors(process_env):
    company_service, requirements_service, process_service = process_env
    company_service.add_company("Valid Co", "IT", "Small")
    c1 = company_service.get_companies()[0]["id"]
    req_id = requirements_service.add_requirement(c1, "Req 1", priority="Low", status="Pending")

    with pytest.raises(ValueError, match="cannot be empty"):
        process_service.add_process_analysis(c1, req_id, "")

    with pytest.raises(ValueError, match="non-negative"):
        process_service.add_process_analysis(c1, req_id, "Test", current_time=-1.0)

    with pytest.raises(ValueError, match="does not exist"):
        process_service.add_process_analysis(99999, req_id, "Test")
