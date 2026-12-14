"""Service layer for Impact Analysis calculations and SQLite persistence."""

from src.db.database import get_connection

OPERATIONAL_LEVEL_SCORES = {
    "Low": 25.0,
    "Medium": 50.0,
    "High": 75.0,
    "Critical": 100.0,
}

WEIGHTS = {
    "financial": 0.35,
    "operational": 0.30,
    "departments": 0.20,
    "stakeholders": 0.15,
}


def _normalize_items(items):
    """Normalize a list or comma-separated string into a clean list of strings."""
    if items is None:
        return []
    if isinstance(items, str):
        return [part.strip() for part in items.split(",") if part.strip()]
    return [str(part).strip() for part in items if str(part).strip()]


def calculate_impact_scores(
    affected_departments,
    affected_stakeholders,
    financial_impact_amount,
    operational_impact_level,
):
    """Calculate transparent, deterministic impact scores on a 0-100 scale.

    Scoring formula:
    - Financial Score (35%): min((financial_impact_amount / 100000) * 100, 100)
    - Operational Score (30%): Low=25, Medium=50, High=75, Critical=100
    - Department Breadth Score (20%): min(count(departments) * 15, 100)
    - Stakeholder Breadth Score (15%): min(count(stakeholders) * 18, 100)
    """
    if financial_impact_amount is None or float(financial_impact_amount) < 0:
        raise ValueError("Financial impact amount must be non-negative.")
    if operational_impact_level not in OPERATIONAL_LEVEL_SCORES:
        raise ValueError(
            f"Operational impact level must be one of {tuple(OPERATIONAL_LEVEL_SCORES.keys())}."
        )

    depts = _normalize_items(affected_departments)
    stakeholders = _normalize_items(affected_stakeholders)
    fin_amount = float(financial_impact_amount)

    financial_score = round(min((fin_amount / 100000.0) * 100.0, 100.0), 2)
    operational_score = OPERATIONAL_LEVEL_SCORES[operational_impact_level]
    department_score = round(min(len(depts) * 15.0, 100.0), 2)
    stakeholder_score = round(min(len(stakeholders) * 18.0, 100.0), 2)

    overall_score = round(
        WEIGHTS["financial"] * financial_score
        + WEIGHTS["operational"] * operational_score
        + WEIGHTS["departments"] * department_score
        + WEIGHTS["stakeholders"] * stakeholder_score,
        2,
    )

    if overall_score >= 75:
        category = "Critical"
    elif overall_score >= 50:
        category = "High"
    elif overall_score >= 25:
        category = "Moderate"
    else:
        category = "Low"

    return {
        "departments": depts,
        "stakeholders": stakeholders,
        "financial_impact_score": financial_score,
        "operational_impact_score": operational_score,
        "department_score": department_score,
        "stakeholder_score": stakeholder_score,
        "overall_impact_score": overall_score,
        "impact_category": category,
    }


def add_impact_analysis(
    company_id,
    requirement_id,
    affected_departments,
    affected_stakeholders,
    financial_impact_amount,
    operational_impact_level,
    notes="",
):
    """Validate inputs, compute impact scores, and save to SQLite."""
    scores = calculate_impact_scores(
        affected_departments=affected_departments,
        affected_stakeholders=affected_stakeholders,
        financial_impact_amount=financial_impact_amount,
        operational_impact_level=operational_impact_level,
    )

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

        cursor.execute(
            """
            INSERT INTO impact_analyses (
                company_id,
                requirement_id,
                affected_departments,
                affected_stakeholders,
                financial_impact_amount,
                financial_impact_score,
                operational_impact_level,
                operational_impact_score,
                overall_impact_score,
                impact_category,
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                company_id,
                requirement_id,
                ", ".join(scores["departments"]),
                ", ".join(scores["stakeholders"]),
                float(financial_impact_amount),
                scores["financial_impact_score"],
                operational_impact_level,
                scores["operational_impact_score"],
                scores["overall_impact_score"],
                scores["impact_category"],
                "" if notes is None else str(notes).strip(),
            ),
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        if connection is not None:
            connection.close()


def get_impact_analyses(company_id=None, requirement_id=None):
    """Retrieve saved impact analyses with optional company and requirement filters."""
    query = """
        SELECT
            ia.id,
            ia.company_id,
            c.company_name,
            ia.requirement_id,
            r.requirement_name,
            ia.affected_departments,
            ia.affected_stakeholders,
            ia.financial_impact_amount,
            ia.financial_impact_score,
            ia.operational_impact_level,
            ia.operational_impact_score,
            ia.overall_impact_score,
            ia.impact_category,
            ia.notes,
            ia.created_at
        FROM impact_analyses ia
        LEFT JOIN companies c ON ia.company_id = c.id
        LEFT JOIN requirements r ON ia.requirement_id = r.id
    """
    conditions = []
    params = []
    if company_id is not None:
        conditions.append("ia.company_id = ?")
        params.append(company_id)
    if requirement_id is not None:
        conditions.append("ia.requirement_id = ?")
        params.append(requirement_id)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY ia.id DESC"

    connection = None
    try:
        connection = get_connection()
        return connection.execute(query, tuple(params)).fetchall()
    finally:
        if connection is not None:
            connection.close()


def delete_impact_analysis(analysis_id):
    """Delete an impact analysis record by ID."""
    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute(
            "DELETE FROM impact_analyses WHERE id = ?",
            (analysis_id,),
        )
        if cursor.rowcount == 0:
            raise ValueError(f"Impact analysis with id {analysis_id} does not exist.")
        connection.commit()
        return True
    finally:
        if connection is not None:
            connection.close()
