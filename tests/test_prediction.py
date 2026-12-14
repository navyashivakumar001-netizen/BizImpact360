"""Automated tests for the Future Prediction module."""

import importlib
import io
import os

import pytest


def _reload_modules():
    from src import config as cfg
    from src.db import database as db_mod
    from src.db import init_db
    from src.services import company_service, prediction_service

    importlib.reload(cfg.settings)
    importlib.reload(db_mod)
    importlib.reload(init_db)
    importlib.reload(company_service)
    importlib.reload(prediction_service)
    return init_db, company_service, prediction_service


@pytest.fixture()
def prediction_env(tmp_path):
    """Provide an isolated temporary SQLite database per test."""
    previous_db_path = os.environ.get("APP_DB_PATH")
    test_db_path = tmp_path / "test_prediction.db"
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


def test_csv_validation_and_cleaning(prediction_env):
    _, prediction_service = prediction_env

    csv_data = io.StringIO(
        "date,revenue,sales,cost,profit\n"
        "2026-01-01,10000,100,6000,4000\n"
        "2026-02-01,12000,120,7000,5000\n"
        "bad-date,13000,130,7500,5500\n"
    )
    cleaned = prediction_service.validate_and_parse_csv(csv_data)
    assert len(cleaned) == 2

    bad_csv = io.StringIO("date,revenue\n2026-01-01,10000\n")
    with pytest.raises(ValueError, match="Missing required CSV columns"):
        prediction_service.validate_and_parse_csv(bad_csv)


def test_forecast_and_metrics(prediction_env):
    company_service, prediction_service = prediction_env
    company_service.add_company("ForecastCo", "Retail", "Medium")
    company_id = company_service.get_companies()[0]["id"]

    csv_data = io.StringIO(
        "date,revenue,sales,cost,profit\n"
        "2026-01-01,10000,100,6000,4000\n"
        "2026-02-01,12000,120,7000,5000\n"
        "2026-03-01,14000,140,8000,6000\n"
    )
    df = prediction_service.validate_and_parse_csv(csv_data)
    inserted = prediction_service.save_historical_data(company_id, df)
    assert inserted == 3

    result = prediction_service.generate_business_forecast(company_id, periods=2)
    assert len(result["historical"]) == 3
    assert len(result["forecast"]) == 2
    assert result["forecast"][0]["revenue"] == pytest.approx(16000.0, abs=0.1)
    assert result["forecast"][1]["revenue"] == pytest.approx(18000.0, abs=0.1)
    assert result["metrics"]["revenue"]["mae"] == pytest.approx(0.0, abs=0.01)
    assert result["metrics"]["revenue"]["rmse"] == pytest.approx(0.0, abs=0.01)


def test_insufficient_data_rejected(prediction_env):
    company_service, prediction_service = prediction_env
    company_service.add_company("SmallDataCo", "IT", "Small")
    company_id = company_service.get_companies()[0]["id"]

    csv_data = io.StringIO(
        "date,revenue,sales,cost,profit\n"
        "2026-01-01,10000,100,6000,4000\n"
    )
    df = prediction_service.validate_and_parse_csv(csv_data)
    prediction_service.save_historical_data(company_id, df)

    with pytest.raises(ValueError, match="At least 2 historical observations"):
        prediction_service.generate_business_forecast(company_id, periods=2)
