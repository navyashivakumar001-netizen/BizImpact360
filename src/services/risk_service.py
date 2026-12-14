"""Service layer for Risk Analysis calculations and SQLite persistence."""

from src.db.database import get_connection

RISK_CATEGORIES = (
    "Financial",
    "Operational",
    "Technical",
    "Strategic",
    "Compliance",
    "Reputational",
)

RISK_STATUSES = ("Open", "Mitigating", "Resolved")


def calculate_risk_score(probability, severity):
    """Calculate Risk Score = Probability x Severity and categorize risk level.

    Categorization:
    - 1-4: Low
    - 5-9: Moderate
    - 10-16: High
    - 17-25: Critical
    """
    try:
        prob = int(probability)
        sev = int(severity)
    except (TypeError, ValueError) as exc:
        raise ValueError("Probability and severity must be integers.") from exc

    if not (1 <= prob <= 5):
        raise ValueError("Probability must be between 1 and 5.")
    if not (1 <= sev <= 5):
        raise ValueError("Severity must be between 1 and 5.")

    score = prob * sev
    if score <= 4:
        level = "Low"
    elif score <= 9:
        level = "Moderate"
    elif score <= 16:
        level = "High"
    else:
        level = "Critical"

    return {"risk_score": score, "risk_level": level}


def add_risk(
    company_id,
    risk_title,
    description="",
    risk_category="Operational",
    probability=3,
    severity=3,
    mitigation_strategy="",
    status="Open",
    requirement_id=None,
    impact_analysis_id=None,
):
    """Validate inputs, compute risk score/level, and save risk to SQLite."""
    if not risk_title or not str(risk_title).strip():
        raise ValueError("Risk title cannot be empty.")
    if risk_category not in RISK_CATEGORIES:
        raise ValueError(f"Risk category must be one of {RISK_CATEGORIES}.")
    if status not in RISK_STATUSES:
        raise ValueError(f"Risk status must be one of {RISK_STATUSES}.")

    calc = calculate_risk_score(probability, severity)

    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()

        company_row = cursor.execute(
            "SELECT id FROM companies WHERE id = ?",
            (company_id,),
        ).fetchone()
        if company_row is None:
            raise ValueError(f"Company with id {company_id} does not exist.")

        if requirement_id is not None:
            req_row = cursor.execute(
                "SELECT id, company_id FROM requirements WHERE id = ?",
                (requirement_id,),
            ).fetchone()
            if req_row is None:
                raise ValueError(f"Requirement with id {requirement_id} does not exist.")
            if req_row["company_id"] != company_id:
                raise ValueError(
                    f"Requirement {requirement_id} does not belong to company {company_id}."
                )

        if impact_analysis_id is not None:
            ia_row = cursor.execute(
                "SELECT id, company_id FROM impact_analyses WHERE id = ?",
                (impact_analysis_id,),
            ).fetchone()
            if ia_row is None:
                raise ValueError(
                    f"Impact analysis with id {impact_analysis_id} does not exist."
                )
            if ia_row["company_id"] != company_id:
                raise ValueError(
                    f"Impact analysis {impact_analysis_id} does not belong to company {company_id}."
                )

        cursor.execute(
            """
            INSERT INTO risks (
                company_id,
                requirement_id,
                impact_analysis_id,
                risk_title,
                description,
                risk_category,
                probability,
                severity,
                risk_score,
                risk_level,
                mitigation_strategy,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                company_id,
                requirement_id,
                impact_analysis_id,
                str(risk_title).strip(),
                "" if description is None else str(description).strip(),
                risk_category,
                int(probability),
                int(severity),
                calc["risk_score"],
                calc["risk_level"],
                "" if mitigation_strategy is None else str(mitigation_strategy).strip(),
                status,
            ),
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        if connection is not None:
            connection.close()


def get_risks(company_id=None, risk_category=None, status=None, risk_level=None):
    """Retrieve risks with optional company, category, status, and level filters."""
    query = """
        SELECT
            rk.id,
            rk.company_id,
            c.company_name,
            rk.requirement_id,
            req.requirement_name,
            rk.impact_analysis_id,
            rk.risk_title,
            rk.description,
            rk.risk_category,
            rk.probability,
            rk.severity,
            rk.risk_score,
            rk.risk_level,
            rk.mitigation_strategy,
            rk.status,
            rk.created_at
        FROM risks rk
        LEFT JOIN companies c ON rk.company_id = c.id
        LEFT JOIN requirements req ON rk.requirement_id = req.id
    """
    conditions = []
    params = []

    if company_id is not None:
        conditions.append("rk.company_id = ?")
        params.append(company_id)
    if risk_category is not None:
        conditions.append("rk.risk_category = ?")
        params.append(risk_category)
    if status is not None:
        conditions.append("rk.status = ?")
        params.append(status)
    if risk_level is not None:
        conditions.append("rk.risk_level = ?")
        params.append(risk_level)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY rk.risk_score DESC, rk.id DESC"

    connection = None
    try:
        connection = get_connection()
        return connection.execute(query, tuple(params)).fetchall()
    finally:
        if connection is not None:
            connection.close()


def update_risk_status(risk_id, status, mitigation_strategy=None):
    """Update risk status and optionally its mitigation strategy."""
    if status not in RISK_STATUSES:
        raise ValueError(f"Risk status must be one of {RISK_STATUSES}.")

    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        existing = cursor.execute(
            "SELECT id, mitigation_strategy FROM risks WHERE id = ?",
            (risk_id,),
        ).fetchone()
        if existing is None:
            raise ValueError(f"Risk with id {risk_id} does not exist.")

        new_mitigation = (
            existing["mitigation_strategy"]
            if mitigation_strategy is None
            else str(mitigation_strategy).strip()
        )
        cursor.execute(
            "UPDATE risks SET status = ?, mitigation_strategy = ? WHERE id = ?",
            (status, new_mitigation, risk_id),
        )
        connection.commit()
        return True
    finally:
        if connection is not None:
            connection.close()


def delete_risk(risk_id):
    """Delete a risk record by ID."""
    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute("DELETE FROM risks WHERE id = ?", (risk_id,))
        if cursor.rowcount == 0:
            raise ValueError(f"Risk with id {risk_id} does not exist.")
        connection.commit()
        return True
    finally:
        if connection is not None:
            connection.close()
