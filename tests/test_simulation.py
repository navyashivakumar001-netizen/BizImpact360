"""Automated tests for the What-if Simulation module."""

import importlib
import os

import pytest


def _reload_modules():
    from src import config as cfg
    from src.db import database as db_mod
    from src.db import init_db
    from src.services import company_service, simulation_service

    importlib.reload(cfg.settings)
    importlib.reload(db_mod)
    importlib.reload(init_db)
    importlib.reload(company_service)
    importlib.reload(simulation_service)
    return init_db, company_service, simulation_service


@pytest.fixture()
def simulation_env(tmp_path):
    """Provide an isolated temporary SQLite database per test."""
    previous_db_path = os.environ.get("APP_DB_PATH")
    test_db_path = tmp_path / "test_simulation.db"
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


def test_financial_calculations_and_zero_baseline(simulation_env):
    _, simulation_service = simulation_env

    fin = simulation_service.calculate_scenario_financials(
        selling_price=50.0,
        sales_volume=1000.0,
        unit_cost=25.0,
        additional_expenses=5000.0,
    )
    assert fin["revenue"] == 50000.0
    assert fin["total_cost"] == 30000.0
    assert fin["profit"] == 20000.0

    comp = simulation_service.compare_against_baseline(25000.0, 20000.0)
    assert comp["profit_change"] == 5000.0
    assert comp["profit_change_pct"] == 25.0

    # Zero baseline profit must not raise ZeroDivisionError
    zero_comp = simulation_service.compare_against_baseline(5000.0, 0.0)
    assert zero_comp["profit_change"] == 5000.0
    assert zero_comp["profit_change_pct"] == 0.0


def test_scenario_crud_and_comparison(simulation_env):
    company_service, simulation_service = simulation_env
    company_service.add_company("SimCorp", "Retail", "Medium")
    company_id = company_service.get_companies()[0]["id"]

    b_id = simulation_service.add_scenario(
        company_id=company_id,
        decision_title="Pricing Strategy",
        scenario_name="Baseline",
        selling_price=50.0,
        sales_volume=1000.0,
        unit_cost=25.0,
        additional_expenses=5000.0,
        is_baseline=True,
    )
    a_id = simulation_service.add_scenario(
        company_id=company_id,
        decision_title="Pricing Strategy",
        scenario_name="Price +10%",
        selling_price=55.0,
        sales_volume=950.0,
        unit_cost=25.0,
        additional_expenses=5000.0,
        is_baseline=False,
    )
    assert b_id > 0 and a_id > 0

    comparison = simulation_service.get_scenario_comparison(company_id, "Pricing Strategy")
    assert comparison["baseline"]["scenario_name"] == "Baseline"
    assert comparison["best_scenario"]["scenario_name"] == "Price +10%"
    assert comparison["best_scenario"]["profit"] == 23500.0
    assert comparison["best_scenario"]["profit_change"] == 3500.0
    assert comparison["best_scenario"]["profit_change_pct"] == 17.5

    assert simulation_service.delete_scenario(a_id) is True
    assert len(simulation_service.get_scenarios(company_id=company_id)) == 1


def test_simulation_validation_errors(simulation_env):
    company_service, simulation_service = simulation_env
    company_service.add_company("Valid Co", "IT", "Small")
    company_id = company_service.get_companies()[0]["id"]

    with pytest.raises(ValueError, match="cannot be empty"):
        simulation_service.add_scenario(company_id, "", "Base", 10, 10, 5)

    with pytest.raises(ValueError, match="non-negative"):
        simulation_service.add_scenario(company_id, "Dec", "Base", -10, 10, 5)

    with pytest.raises(ValueError, match="does not exist"):
        simulation_service.add_scenario(99999, "Dec", "Base", 10, 10, 5)
