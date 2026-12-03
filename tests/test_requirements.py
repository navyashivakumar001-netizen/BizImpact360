"""Automated tests for the Requirements Management service layer."""

import importlib
import os

import pytest


def _reload_app_modules():
    """Reload config, database, init_db, and service modules after DB path changes."""
    from src import config as cfg
    from src.db import database as db_mod
    from src.db import init_db
    from src.services import company_service, requirements_service

    importlib.reload(cfg.settings)
    importlib.reload(db_mod)
    importlib.reload(init_db)
    importlib.reload(company_service)
    importlib.reload(requirements_service)
    return init_db, company_service, requirements_service


@pytest.fixture()
def requirements_env(tmp_path):
    """Provide an isolated temporary SQLite database per test."""
    previous_db_path = os.environ.get("APP_DB_PATH")
    test_db_path = tmp_path / "test_requirements.db"
    os.environ["APP_DB_PATH"] = str(test_db_path)

    init_db, company_service, requirements_service = _reload_app_modules()
    init_db.create_tables()

    try:
        yield test_db_path, company_service, requirements_service
    finally:
        if previous_db_path is None:
            os.environ.pop("APP_DB_PATH", None)
        else:
            os.environ["APP_DB_PATH"] = previous_db_path
        _reload_app_modules()


def _create_sample_company(company_service, name="Test Corp"):
    company_service.add_company(name, "IT", "Medium")
    companies = company_service.get_companies()
    assert companies, "Sample company should be created"
    return companies[0]["id"]


def test_add_and_retrieve_requirement(requirements_env):
    _, company_service, requirements_service = requirements_env
    company_id = _create_sample_company(company_service, "Alpha Tech")

    req_id = requirements_service.add_requirement(
        company_id=company_id,
        requirement_name="Automate Reporting",
        description="Generate monthly PDF summaries offline.",
        priority="High",
        status="Pending",
    )
    assert isinstance(req_id, int) and req_id > 0

    results = requirements_service.get_requirements()
    assert len(results) == 1
    row = results[0]
    assert row["id"] == req_id
    assert row["company_id"] == company_id
    assert row["company_name"] == "Alpha Tech"
    assert row["requirement_name"] == "Automate Reporting"
    assert row["description"] == "Generate monthly PDF summaries offline."
    assert row["priority"] == "High"
    assert row["status"] == "Pending"

    # Verify filter queries
    assert len(requirements_service.get_requirements(company_id=company_id)) == 1
    assert len(requirements_service.get_requirements(priority="High")) == 1
    assert len(requirements_service.get_requirements(status="Pending")) == 1
    assert len(requirements_service.get_requirements(priority="Low")) == 0


def test_update_requirement(requirements_env):
    _, company_service, requirements_service = requirements_env
    company_id = _create_sample_company(company_service, "Beta Retail")

    req_id = requirements_service.add_requirement(
        company_id=company_id,
        requirement_name="Inventory Sync",
        description="Initial description",
        priority="Medium",
        status="Pending",
    )

    updated = requirements_service.update_requirement(
        requirement_id=req_id,
        requirement_name="Real-time Inventory Sync",
        description="Updated offline-first inventory queue",
        priority="High",
        status="In Progress",
    )
    assert updated is True

    results = requirements_service.get_requirements(company_id=company_id)
    assert len(results) == 1
    row = results[0]
    assert row["requirement_name"] == "Real-time Inventory Sync"
    assert row["description"] == "Updated offline-first inventory queue"
    assert row["priority"] == "High"
    assert row["status"] == "In Progress"


def test_delete_requirement(requirements_env):
    _, company_service, requirements_service = requirements_env
    company_id = _create_sample_company(company_service, "Gamma Health")

    req_id = requirements_service.add_requirement(
        company_id=company_id,
        requirement_name="Audit Logging",
        description="Track changes locally",
        priority="Low",
        status="Completed",
    )
    assert len(requirements_service.get_requirements()) == 1

    deleted = requirements_service.delete_requirement(req_id)
    assert deleted is True
    assert requirements_service.get_requirements() == []

    with pytest.raises(ValueError):
        requirements_service.delete_requirement(req_id)


def test_invalid_company_id_rejected(requirements_env):
    _, _, requirements_service = requirements_env

    with pytest.raises(ValueError, match="does not exist"):
        requirements_service.add_requirement(
            company_id=99999,
            requirement_name="Orphan Requirement",
            description="Should fail validation",
            priority="High",
            status="Pending",
        )

    assert requirements_service.get_requirements() == []
