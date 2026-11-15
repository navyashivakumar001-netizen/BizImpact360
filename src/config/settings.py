"""Application configuration for BizImpact 360.

- OFFLINE mode is the default; the app works entirely with a local SQLite
  database and does not require any network access.
- Settings can be overridden through environment variables, which makes it
  easy for the later online phases to switch modes without code changes.
"""

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Core mode flag – can be "offline" or "online" (future phases will honour it)
# ---------------------------------------------------------------------------
APP_MODE: str = os.getenv("APP_MODE", "offline").lower()

# ---------------------------------------------------------------------------
# Database locations
# ---------------------------------------------------------------------------
# Default SQLite file (used by the current offline implementation).
# Can be overridden with APP_DB_PATH for testing or custom deployments.
DEFAULT_SQLITE_PATH = Path(__file__).resolve().parents[2] / "data" / "bizimpact.db"
SQLITE_PATH: Path = Path(os.getenv("APP_DB_PATH", DEFAULT_SQLITE_PATH))

# ---------------------------------------------------------------------------
# Helper to expose the active mode (useful for UI indicators)
# ---------------------------------------------------------------------------
def is_offline() -> bool:
    """Return ``True`` when the application is running in offline mode.
    Future phases may set ``APP_MODE=online`` and provide additional settings.
    """
    return APP_MODE == "offline"

# Expose a convenient alias for other modules
DB_PATH = SQLITE_PATH
