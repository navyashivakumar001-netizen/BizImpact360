"""Utility to obtain a SQLite connection using the configured path.

The path is taken from ``src.config.settings.DB_PATH`` which respects the
``APP_DB_PATH`` environment variable (used by the test fixture).  This file
remains for backward compatibility – existing code that calls
``get_connection()`` will now use the same temporary database as the new
provider.
"""

import sqlite3
from pathlib import Path
from src.config import settings

# The single source of truth for the database location.
DB_PATH = settings.DB_PATH


def get_connection():
    """Return a ``sqlite3.Connection`` to the configured SQLite file.

    The directory is created if it does not exist.  The connection uses a
    ``Row`` factory so column access works like a dict (as in the original
    implementation).
    """
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(DB_PATH))
    connection.row_factory = sqlite3.Row
    return connection
