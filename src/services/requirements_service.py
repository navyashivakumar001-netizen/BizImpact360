"""Service layer for managing business requirements in SQLite."""

from src.db.database import get_connection

VALID_PRIORITIES = ("High", "Medium", "Low")
VALID_STATUSES = ("Pending", "In Progress", "Completed")


def _validate_requirement_fields(requirement_name, priority, status):
    """Validate required fields and allowed option values."""
    if not requirement_name or not str(requirement_name).strip():
        raise ValueError("Requirement name cannot be empty.")
    if priority not in VALID_PRIORITIES:
        raise ValueError(f"Priority must be one of {VALID_PRIORITIES}.")
    if status not in VALID_STATUSES:
        raise ValueError(f"Status must be one of {VALID_STATUSES}.")


def _ensure_company_exists(cursor, company_id):
    """Raise ValueError if ``company_id`` does not exist in ``companies``."""
    if company_id is None:
        raise ValueError("A valid company_id is required.")
    row = cursor.execute(
        "SELECT id FROM companies WHERE id = ?",
        (company_id,),
    ).fetchone()
    if row is None:
        raise ValueError(f"Company with id {company_id} does not exist.")


def add_requirement(
    company_id,
    requirement_name,
    description="",
    priority="Medium",
    status="Pending",
):
    """Insert a new requirement linked to an existing company and return its ID."""
    _validate_requirement_fields(requirement_name, priority, status)
    clean_name = str(requirement_name).strip()
    clean_description = "" if description is None else str(description).strip()

    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        _ensure_company_exists(cursor, company_id)

        cursor.execute(
            """
            INSERT INTO requirements (
                company_id,
                requirement_name,
                description,
                priority,
                status
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (company_id, clean_name, clean_description, priority, status),
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        if connection is not None:
            connection.close()


def get_requirements(company_id=None, priority=None, status=None):
    """Retrieve saved requirements with optional company, priority, and status filters."""
    query = """
        SELECT
            r.id,
            r.company_id,
            c.company_name,
            r.requirement_name,
            r.description,
            r.priority,
            r.status
        FROM requirements r
        LEFT JOIN companies c ON r.company_id = c.id
    """
    conditions = []
    params = []

    if company_id is not None:
        conditions.append("r.company_id = ?")
        params.append(company_id)
    if priority is not None:
        conditions.append("r.priority = ?")
        params.append(priority)
    if status is not None:
        conditions.append("r.status = ?")
        params.append(status)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY r.id DESC"

    connection = None
    try:
        connection = get_connection()
        return connection.execute(query, tuple(params)).fetchall()
    finally:
        if connection is not None:
            connection.close()


def update_requirement(
    requirement_id,
    requirement_name,
    description="",
    priority="Medium",
    status="Pending",
    company_id=None,
):
    """Update an existing requirement record by ID."""
    _validate_requirement_fields(requirement_name, priority, status)
    clean_name = str(requirement_name).strip()
    clean_description = "" if description is None else str(description).strip()

    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()

        existing = cursor.execute(
            "SELECT id, company_id FROM requirements WHERE id = ?",
            (requirement_id,),
        ).fetchone()
        if existing is None:
            raise ValueError(f"Requirement with id {requirement_id} does not exist.")

        target_company_id = (
            existing["company_id"] if company_id is None else company_id
        )
        _ensure_company_exists(cursor, target_company_id)

        cursor.execute(
            """
            UPDATE requirements
            SET
                company_id = ?,
                requirement_name = ?,
                description = ?,
                priority = ?,
                status = ?
            WHERE id = ?
            """,
            (
                target_company_id,
                clean_name,
                clean_description,
                priority,
                status,
                requirement_id,
            ),
        )
        connection.commit()
        return True
    finally:
        if connection is not None:
            connection.close()


def delete_requirement(requirement_id):
    """Delete a requirement record by ID."""
    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute(
            "DELETE FROM requirements WHERE id = ?",
            (requirement_id,),
        )
        if cursor.rowcount == 0:
            raise ValueError(f"Requirement with id {requirement_id} does not exist.")
        connection.commit()
        return True
    finally:
        if connection is not None:
            connection.close()
