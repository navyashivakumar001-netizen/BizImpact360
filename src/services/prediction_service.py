"""Service layer for Future Prediction using linear regression and SQLite."""

import numpy as np
import pandas as pd

from src.db.database import get_connection

REQUIRED_COLUMNS = ("date", "revenue", "sales", "cost", "profit")


def validate_and_parse_csv(source):
    """Validate required columns and clean historical business data."""
    df = source.copy() if isinstance(source, pd.DataFrame) else pd.read_csv(source)
    df.columns = [str(col).strip().lower() for col in df.columns]

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required CSV columns: {', '.join(missing)}")

    cleaned = df[list(REQUIRED_COLUMNS)].copy()
    cleaned["date"] = pd.to_datetime(cleaned["date"], errors="coerce")
    for col in ("revenue", "sales", "cost", "profit"):
        cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")

    cleaned = cleaned.dropna(subset=list(REQUIRED_COLUMNS))
    if cleaned.empty:
        raise ValueError("No valid rows remain after removing missing or invalid values.")

    cleaned = cleaned.sort_values("date").reset_index(drop=True)
    cleaned["date"] = cleaned["date"].dt.strftime("%Y-%m-%d")
    return cleaned


def save_historical_data(company_id, df):
    """Persist validated historical business data for a company in SQLite."""
    if df is None or df.empty:
        raise ValueError("Cannot save empty historical dataset.")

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

        rows = [
            (
                company_id,
                str(row["date"]),
                float(row["revenue"]),
                float(row["sales"]),
                float(row["cost"]),
                float(row["profit"]),
            )
            for _, row in df.iterrows()
        ]
        cursor.executemany(
            """
            INSERT INTO historical_business_data (
                company_id, record_date, revenue, sales, cost, profit
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        connection.commit()
        return len(rows)
    finally:
        if connection is not None:
            connection.close()


def get_historical_data(company_id):
    """Retrieve historical business data for a company ordered chronologically."""
    connection = None
    try:
        connection = get_connection()
        return connection.execute(
            """
            SELECT id, company_id, record_date, revenue, sales, cost, profit
            FROM historical_business_data
            WHERE company_id = ?
            ORDER BY record_date ASC, id ASC
            """,
            (company_id,),
        ).fetchall()
    finally:
        if connection is not None:
            connection.close()


def forecast_series(values, periods):
    """Fit ordinary least squares linear regression and forecast future periods."""
    if periods is None or int(periods) < 1:
        raise ValueError("Forecast periods must be at least 1.")

    y = np.asarray(values, dtype=float)
    if len(y) < 2:
        raise ValueError(
            "At least 2 historical observations are required for linear regression forecasting."
        )

    x = np.arange(len(y), dtype=float)
    slope, intercept = np.polyfit(x, y, 1)

    y_hat = slope * x + intercept
    mae = round(float(np.mean(np.abs(y - y_hat))), 2)
    rmse = round(float(np.sqrt(np.mean((y - y_hat) ** 2))), 2)

    future_x = np.arange(len(y), len(y) + int(periods), dtype=float)
    future_y = [round(float(slope * fx + intercept), 2) for fx in future_x]

    return {
        "slope": round(float(slope), 4),
        "intercept": round(float(intercept), 4),
        "mae": mae,
        "rmse": rmse,
        "forecast": future_y,
    }


def generate_business_forecast(company_id, periods=3):
    """Generate linear regression forecasts for revenue, sales, cost, and profit."""
    rows = get_historical_data(company_id)
    if len(rows) < 2:
        raise ValueError(
            "At least 2 historical observations are required to generate a forecast."
        )

    historical = [dict(r) for r in rows]
    last_date = pd.to_datetime(historical[-1]["record_date"])
    future_dates = [
        (last_date + pd.DateOffset(months=i)).strftime("%Y-%m-%d")
        for i in range(1, int(periods) + 1)
    ]

    metrics = {}
    series_forecasts = {}
    for col in ("revenue", "sales", "cost", "profit"):
        res = forecast_series([r[col] for r in historical], periods=periods)
        metrics[col] = {"mae": res["mae"], "rmse": res["rmse"]}
        series_forecasts[col] = res["forecast"]

    forecast_rows = [
        {
            "record_date": future_dates[i],
            "revenue": series_forecasts["revenue"][i],
            "sales": series_forecasts["sales"][i],
            "cost": series_forecasts["cost"][i],
            "profit": series_forecasts["profit"][i],
        }
        for i in range(int(periods))
    ]

    return {
        "historical": historical,
        "forecast": forecast_rows,
        "metrics": metrics,
    }
