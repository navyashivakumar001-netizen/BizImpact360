"""Deployment smoke tests for BizImpact 360."""

import importlib
import os

import pytest


def _reload_advisor():
    from src import config as cfg
    from src.db import database as db_mod
    from src.db import init_db
    from src.services import (
        advisor_service,
        auto_analysis_service,
        company_service,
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
        auto_analysis_service,
        advisor_service,
    ):
        importlib.reload(mod)
    return init_db, advisor_service


@pytest.fixture()
def smoke_env(tmp_path):
    previous_db_path = os.environ.get("APP_DB_PATH")
    os.environ["APP_DB_PATH"] = str(tmp_path / "test_smoke.db")
    init_db, advisor_service = _reload_advisor()
    init_db.create_tables()
    try:
        yield advisor_service
    finally:
        if previous_db_path is None:
            os.environ.pop("APP_DB_PATH", None)
        else:
            os.environ["APP_DB_PATH"] = previous_db_path
        _reload_advisor()


def test_demo_mode_alerts_goals_and_advisor(smoke_env):
    advisor_service = smoke_env
    company_id = advisor_service.load_synthetic_demo_data()
    assert company_id > 0

    alerts = advisor_service.get_smart_business_alerts(company_id)
    assert len(alerts) >= 1

    goals = advisor_service.evaluate_business_goals(company_id, 60000.0, 15000.0)
    assert goals["revenue_gap"] < 0
    assert goals["profit_gap"] < 0

    ans = advisor_service.answer_business_question(company_id, "How is our profit?")
    assert ans["source"]
    assert ans["answer"]
