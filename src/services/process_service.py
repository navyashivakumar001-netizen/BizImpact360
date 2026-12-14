"""Service layer for Process Analysis calculations and SQLite persistence."""

from src.db.database import get_connection


def _normalize_departments(departments):
    if departments is None:
        return []
    if isinstance(departments, str):
        return [d.strip() for d in departments.split(",") if d.strip()]
    return [str(d).strip() for d in departments if str(d).strip()]


def calculate_process_metrics(
    current_time,
    proposed_time,
    current_cost,
    proposed_cost,
):
    """Compute time saved, cost saved, and efficiency improvement (%).

    Handles ``current_time == 0`` safely by returning ``0.0%`` efficiency improvement.
    """
    curr_t = float(current_time)
    prop_t = float(proposed_time)
    curr_c = float(current_cost)
    prop_c = float(proposed_cost)

    if curr_t < 0 or prop_t < 0 or curr_c < 0 or prop_c < 0:
        raise ValueError("Processing times and operational costs must be non-negative.")

    time_saved = round(curr_t - prop_t, 2)
    cost_saved = round(curr_c - prop_c, 2)
    efficiency_pct = 0.0 if curr_t == 0 else round((time_saved / curr_t) * 100.0, 2)

    return {
        "time_saved": time_saved,
        "cost_saved": cost_saved,
        "efficiency_improvement_pct": efficiency_pct,
    }


def add_process_analysis(
    company_id,
    requirement_id,
    process_name,
    existing_process="",
    proposed_process="",
    process_steps="",
    affected_departments=None,
    current_time=0.0,
    proposed_time=0.0,
    current_cost=0.0,
    proposed_cost=0.0,
):
    """Validate inputs, compute process metrics, and save to SQLite."""
    if not process_name or not str(process_name).strip():
        raise ValueError("Process name cannot be empty.")

    metrics = calculate_process_metrics(
        current_time=current_time,
        proposed_time=proposed_time,
        current_cost=current_cost,
        proposed_cost=proposed_cost,
    )
    depts = _normalize_departments(affected_departments)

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
            INSERT INTO process_analyses (
                company_id,
                requirement_id,
                process_name,
                existing_process,
                proposed_process,
                process_steps,
                affected_departments,
                current_time,
                proposed_time,
                current_cost,
                proposed_cost,
                time_saved,
                cost_saved,
                efficiency_improvement_pct
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                company_id,
                requirement_id,
                str(process_name).strip(),
                "" if existing_process is None else str(existing_process).strip(),
                "" if proposed_process is None else str(proposed_process).strip(),
                "" if process_steps is None else str(process_steps).strip(),
                ", ".join(depts),
                float(current_time),
                float(proposed_time),
                float(current_cost),
                float(proposed_cost),
                metrics["time_saved"],
                metrics["cost_saved"],
                metrics["efficiency_improvement_pct"],
            ),
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        if connection is not None:
            connection.close()


def get_process_analyses(company_id=None, requirement_id=None):
    """Retrieve saved process analyses with optional company and requirement filters."""
    query = """
        SELECT
            pa.id,
            pa.company_id,
            c.company_name,
            pa.requirement_id,
            r.requirement_name,
            pa.process_name,
            pa.existing_process,
            pa.proposed_process,
            pa.process_steps,
            pa.affected_departments,
            pa.current_time,
            pa.proposed_time,
            pa.current_cost,
            pa.proposed_cost,
            pa.time_saved,
            pa.cost_saved,
            pa.efficiency_improvement_pct,
            pa.created_at
        FROM process_analyses pa
        LEFT JOIN companies c ON pa.company_id = c.id
        LEFT JOIN requirements r ON pa.requirement_id = r.id
    """
    conditions = []
    params = []

    if company_id is not None:
        conditions.append("pa.company_id = ?")
        params.append(company_id)
    if requirement_id is not None:
        conditions.append("pa.requirement_id = ?")
        params.append(requirement_id)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY pa.id DESC"

    connection = None
    try:
        connection = get_connection()
        return connection.execute(query, tuple(params)).fetchall()
    finally:
        if connection is not None:
            connection.close()


def delete_process_analysis(analysis_id):
    """Delete a process analysis record by ID."""
    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute(
            "DELETE FROM process_analyses WHERE id = ?",
            (analysis_id,),
        )
        if cursor.rowcount == 0:
            raise ValueError(f"Process analysis with id {analysis_id} does not exist.")
        connection.commit()
        return True
    finally:
        if connection is not None:
            connection.close()
