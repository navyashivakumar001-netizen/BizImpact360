"""Automated tests for the Decision Intelligence module."""

import importlib
import os

import pytest


def _reload_modules():
    from src import config as cfg
    from src.db import database as db_mod
    from src.db import init_db
    from src.services import company_service, decision_service

    importlib.reload(cfg.settings)
    importlib.reload(db_mod)
    importlib.reload(init_db)
    importlib.reload(company_service)
    importlib.reload(decision_service)
    return init_db, company_service, decision_service


@pytest.fixture()
def decision_env(tmp_path):
    """Provide an isolated temporary SQLite database per test."""
    previous_db_path = os.environ.get("APP_DB_PATH")
    test_db_path = tmp_path / "test_decision.db"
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


def test_weight_validation(decision_env):
    _, decision_service = decision_env
    valid = decision_service.validate_weights(decision_service.DEFAULT_WEIGHTS)
    assert sum(valid.values()) == 100.0

    with pytest.raises(ValueError, match="total 100%"):
        decision_service.validate_weights(
            {"financial": 50, "efficiency": 20, "risk": 10, "stakeholder": 10, "forecast": 5}
        )


def test_normalization_and_missing_data_handling(decision_env):
    company_service, decision_service = decision_env
    company_service.add_company("DecideCo", "IT", "Medium")
    company_id = company_service.get_companies()[0]["id"]

    alternatives = [
        {
            "name": "Safe Option",
            "scores": {"financial": 70, "efficiency": 80, "risk": 20, "stakeholder": 20, "forecast": 70},
        },
        {
            "name": "Risky Option",
            "scores": {"financial": 80, "efficiency": 70, "risk": 90, "stakeholder": 80, "forecast": 70},
        },
    ]

    result = decision_service.compare_alternatives(
        company_id, "Platform Migration", alternatives, decision_service.DEFAULT_WEIGHTS
    )
    assert len(result["evidence"]["missing_modules"]) == 5
    assert result["recommended"]["alternative_name"] == "Safe Option"
    assert result["recommended"]["normalized"]["risk"] == 80.0
    assert "does not guarantee business success" in result["recommendation_summary"]

    saved_id = decision_service.save_decision_evaluation(
        company_id, "Platform Migration", result["recommended"], result["recommendation_summary"]
    )
    assert saved_id > 0
    assert len(decision_service.get_saved_decisions(company_id)) == 1
