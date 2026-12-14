"""Service layer for What-if Simulation calculations and SQLite persistence."""

from src.db.database import get_connection


def calculate_scenario_financials(
    selling_price,
    sales_volume,
    unit_cost,
    additional_expenses=0.0,
):
    """Calculate Revenue, Total Cost, and Profit from user-supplied assumptions."""
    sp = float(selling_price)
    sv = float(sales_volume)
    uc = float(unit_cost)
    ae = float(additional_expenses)

    if sp < 0 or sv < 0 or uc < 0 or ae < 0:
        raise ValueError(
            "Selling price, sales volume, unit cost, and additional expenses must be non-negative."
        )

    revenue = round(sp * sv, 2)
    total_cost = round((uc * sv) + ae, 2)
    profit = round(revenue - total_cost, 2)

    return {
        "revenue": revenue,
        "total_cost": total_cost,
        "profit": profit,
    }


def compare_against_baseline(scenario_profit, baseline_profit):
    """Compute Profit Change and Profit Change (%) safely handling zero baseline."""
    scen_p = float(scenario_profit)
    base_p = float(baseline_profit)
    profit_change = round(scen_p - base_p, 2)
    profit_change_pct = (
        0.0 if base_p == 0 else round((profit_change / abs(base_p)) * 100.0, 2)
    )
    return {
        "profit_change": profit_change,
        "profit_change_pct": profit_change_pct,
    }


def add_scenario(
    company_id,
    decision_title,
    scenario_name,
    selling_price,
    sales_volume,
    unit_cost,
    additional_expenses=0.0,
    is_baseline=False,
):
    """Validate inputs, compute scenario financials, and save to SQLite."""
    if not decision_title or not str(decision_title).strip():
        raise ValueError("Business decision title cannot be empty.")
    if not scenario_name or not str(scenario_name).strip():
        raise ValueError("Scenario name cannot be empty.")

    financials = calculate_scenario_financials(
        selling_price=selling_price,
        sales_volume=sales_volume,
        unit_cost=unit_cost,
        additional_expenses=additional_expenses,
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

        cursor.execute(
            """
            INSERT INTO simulations (
                company_id,
                decision_title,
                scenario_name,
                is_baseline,
                selling_price,
                sales_volume,
                unit_cost,
                additional_expenses,
                revenue,
                total_cost,
                profit
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                company_id,
                str(decision_title).strip(),
                str(scenario_name).strip(),
                1 if is_baseline else 0,
                float(selling_price),
                float(sales_volume),
                float(unit_cost),
                float(additional_expenses),
                financials["revenue"],
                financials["total_cost"],
                financials["profit"],
            ),
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        if connection is not None:
            connection.close()


def get_scenarios(company_id=None, decision_title=None):
    """Retrieve saved simulation scenarios with optional filters."""
    query = """
        SELECT
            s.id,
            s.company_id,
            c.company_name,
            s.decision_title,
            s.scenario_name,
            s.is_baseline,
            s.selling_price,
            s.sales_volume,
            s.unit_cost,
            s.additional_expenses,
            s.revenue,
            s.total_cost,
            s.profit,
            s.created_at
        FROM simulations s
        LEFT JOIN companies c ON s.company_id = c.id
    """
    conditions = []
    params = []

    if company_id is not None:
        conditions.append("s.company_id = ?")
        params.append(company_id)
    if decision_title is not None:
        conditions.append("s.decision_title = ?")
        params.append(decision_title)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY s.is_baseline DESC, s.id ASC"

    connection = None
    try:
        connection = get_connection()
        return connection.execute(query, tuple(params)).fetchall()
    finally:
        if connection is not None:
            connection.close()


def get_scenario_comparison(company_id, decision_title):
    """Compare all scenarios for a decision against its baseline."""
    rows = get_scenarios(company_id=company_id, decision_title=decision_title)
    if not rows:
        return {"baseline": None, "scenarios": [], "best_scenario": None}

    baseline = next((dict(r) for r in rows if r["is_baseline"] == 1), None)
    base_profit = baseline["profit"] if baseline is not None else 0.0

    enriched = []
    for r in rows:
        item = dict(r)
        if baseline is not None:
            comp = compare_against_baseline(item["profit"], base_profit)
            item["profit_change"] = comp["profit_change"]
            item["profit_change_pct"] = comp["profit_change_pct"]
        else:
            item["profit_change"] = 0.0
            item["profit_change_pct"] = 0.0
        enriched.append(item)

    best_scenario = max(enriched, key=lambda s: s["profit"])
    return {
        "baseline": baseline,
        "scenarios": enriched,
        "best_scenario": best_scenario,
    }


def delete_scenario(scenario_id):
    """Delete a simulation scenario by ID."""
    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute("DELETE FROM simulations WHERE id = ?", (scenario_id,))
        if cursor.rowcount == 0:
            raise ValueError(f"Scenario with id {scenario_id} does not exist.")
        connection.commit()
        return True
    finally:
        if connection is not None:
            connection.close()
