"""Abstract interface for database providers.

All future providers (SQLite, PostgreSQL, etc.) must implement this
protocol so that the rest of the code can remain database‑agnostic.
"""

from typing import Protocol, Tuple, Any

class DataProvider(Protocol):
    """Minimal DB driver contract used by the Repository layer.

    The concrete provider should expose the common cursor‑style methods
    needed by the services.
    """

    def execute(self, sql: str, params: Tuple = ()) -> Any:
        """Execute a SQL statement with optional parameters."""
        ...

    def fetchall(self) -> list:
        """Return all rows from the last ``execute`` call."""
        ...

    def commit(self) -> None:
        """Commit the current transaction."""
        ...

    def close(self) -> None:
        """Close the underlying connection/resource."""
        ...
