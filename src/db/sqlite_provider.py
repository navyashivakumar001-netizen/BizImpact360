"""SQLite provider implementing the DataProvider protocol.

The existing ``src.db.database`` module is still present for backward
compatibility, but the new provider is the canonical way to talk to the
local database throughout the application.
"""

import sqlite3
from pathlib import Path
from typing import Tuple, Any

from src.config import settings
from .abstract import DataProvider

class SQLiteProvider:
    """Concrete DataProvider for a local SQLite file.

    It opens a connection to ``settings.DB_PATH`` (which defaults to the
    production ``data/bizimpact.db`` but can be overridden via the
    ``APP_DB_PATH`` environment variable – useful for tests).
    """

    def __init__(self) -> None:
        # Ensure the parent directory exists
        settings.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        self._conn: sqlite3.Connection = sqlite3.connect(str(settings.DB_PATH))
        self._conn.row_factory = sqlite3.Row
        self._cursor = None

    # ----- DataProvider protocol ------------------------------------------------
    def execute(self, sql: str, params: Tuple = ()) -> Any:
        self._cursor = self._conn.cursor()
        self._cursor.execute(sql, params)
        return self._cursor

    def fetchall(self) -> list:
        if self._cursor is None:
            raise RuntimeError("fetchall() called before execute()")
        return self._cursor.fetchall()

    def commit(self) -> None:
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

# Convenience function – other modules can import ``get_provider``
def get_provider() -> DataProvider:
    """Return a fresh SQLiteProvider instance.

    For the current offline‑only phase a new provider per request is fine –
    the underlying connection is lightweight. Later phases may cache a
    singleton if needed.
    """
    return SQLiteProvider()
