"""Baseline offline tests for BizImpact 360.

These tests verify that:
1️⃣ The SQLite database file is created in a temporary location.
2️⃣ The required tables (companies, requirements) exist.
3️⃣ The `add_company` service inserts a row correctly.
4️⃣ The `get_companies` service retrieves the inserted rows.

All tests run against a **temporary SQLite file** so the production
`data/bizimpact.db` is never touched.
"""

import os
import sys
import importlib
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Helper to import the project modules *after* the test environment variable
# that points to a temporary SQLite file is set.
# ---------------------------------------------------------------------------
@pytest.fixture(scope="session", autouse=True)
def configure_test_db(tmp_path_factory):
    """Redirect the application to use a temporary SQLite DB for the whole test run.

    The `src.config.settings` module reads the ``APP_DB_PATH`` environment
    variable, so we set it here before any project module that imports
    ``src.db.database`` is loaded.
    """
    # Create a temporary directory that will contain the test DB file
    temp_dir = tmp_path_factory.mktemp("bizimpact_data")
    test_db_path = temp_dir / "test_bizimpact.db"
    os.environ["APP_DB_PATH"] = str(test_db_path)

    # Ensure the config module picks up the env var
    from src import config as cfg
    importlib.reload(cfg.settings)

    # Reload the database module so it uses the new path
    from src.db import database as db_mod
    importlib.reload(db_mod)

    # Run the init script to create tables in the fresh DB
    from src.db import init_db
    importlib.reload(init_db)
    init_db.create_tables()

    yield test_db_path

    # Cleanup is automatic; the temporary directory is removed after the session.

# ---------------------------------------------------------------------------
# Test 1 – DB file creation (implicitly verified by the fixture above)
# ---------------------------------------------------------------------------
def test_db_file_exists(configure_test_db):
    assert configure_test_db.exists(), "The temporary SQLite file should exist after init_db runs"

# ---------------------------------------------------------------------------
# Test 2 – Table existence
# ---------------------------------------------------------------------------
def test_tables_exist(configure_test_db):
    import sqlite3
    conn = sqlite3.connect(str(configure_test_db))
    cur = conn.cursor()
    cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('companies','requirements')"
    )
    tables = {row[0] for row in cur.fetchall()}
    conn.close()
    assert "companies" in tables, "companies table must be present"
    assert "requirements" in tables, "requirements table must be present"

# ---------------------------------------------------------------------------
# Test 3 – add_company() inserts a row
# ---------------------------------------------------------------------------
def test_add_company_and_retrieve(configure_test_db):
    # Import services after the DB has been set up
    from src.services import company_service

    # Insert a test company
    company_service.add_company("Acme Corp", "Manufacturing", "Large")

    # Retrieve companies – should contain the one we just added
    companies = company_service.get_companies()
    assert any(
        c["company_name"] == "Acme Corp"
        and c["industry"] == "Manufacturing"
        and c["business_size"] == "Large"
        for c in companies
    ), "Inserted company should be returned by get_companies()"

    # Verify that at least one row exists
    assert len(companies) >= 1, "There should be at least one company record"

# End of file
