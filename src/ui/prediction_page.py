"""Streamlit UI page for Future Prediction."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.services.company_service import get_companies
from src.services.prediction_service import (
    generate_business_forecast,
    get_historical_data,
    save_historical_data,
    validate_and_parse_csv,
)
from src.ui.theme import render_page_header, render_page_purpose


def render_prediction_page():
    """Render the Future Prediction page."""
    render_page_header(
        "What May Happen Next",
        "Upload your past business numbers to estimate what may happen in the coming months.",
        badge_text="Active Module",
        badge_type="active",
    )
    render_page_purpose(
        what_it_does="Uses your past business data to estimate future money earned, spent, and profit.",
        why_needed="Helps you plan ahead for upcoming months.",
        what_required="A CSV file with date, money earned, sales, money spent, and profit.",
        what_result="Charts showing past actuals alongside future estimates.",
    )

    st.info(
        "**Statistical Forecast Notice:** Forecasts are generated using ordinary least "
        "squares linear regression on your uploaded historical data. Actual values are "
        "clearly separated from forecasted estimates."
    )

    try:
        companies = get_companies()
    except Exception as exc:
        st.error(f"Failed to load companies: {exc}")
        return

    if not companies:
        st.info(
            "No companies are registered yet. Please add a company in "
            "Company Management first."
        )
        return

    company_labels = {
        c["id"]: f"{c['company_name']} (ID: {c['id']})" for c in companies
    }
    selected_company_id = st.selectbox(
        "Select Registered Company",
        options=list(company_labels.keys()),
        format_func=lambda cid: company_labels[cid],
        key="pred_company_select",
    )

    # -------------------------------------------------
    # 1. CSV IMPORT
    # -------------------------------------------------
    st.subheader("1. Import Historical Business Data (CSV)")
    st.caption("Required CSV columns: `date`, `revenue`, `sales`, `cost`, `profit`")
    uploaded_file = st.file_uploader(
        "Upload Historical CSV",
        type=["csv"],
        key="pred_csv_uploader",
    )
    if uploaded_file is not None:
        try:
            parsed_df = validate_and_parse_csv(uploaded_file)
            st.dataframe(parsed_df.head(10), use_container_width=True, hide_index=True)
            if st.button("Save Historical Data to SQLite", key="pred_save_csv_btn"):
                count = save_historical_data(selected_company_id, parsed_df)
                st.success(f"Saved {count} historical records for {company_labels[selected_company_id]}.")
                st.rerun()
        except Exception as exc:
            st.error(f"CSV validation error: {exc}")

    st.divider()

    # -------------------------------------------------
    # 2. HISTORICAL TRENDS & FORECASTING
    # -------------------------------------------------
    historical_rows = get_historical_data(selected_company_id)
    if not historical_rows:
        st.info("No historical data stored for this company yet. Upload a CSV above to begin.")
        return

    hist_df = pd.DataFrame([dict(r) for r in historical_rows])
    st.subheader("2. Historical Business Trends (Actual Data)")
    fig_hist = px.line(
        hist_df,
        x="record_date",
        y=["revenue", "cost", "profit"],
        markers=True,
        title="Historical Revenue, Cost, and Profit (Actual)",
    )
    fig_hist.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig_hist, use_container_width=True)

    if len(historical_rows) < 2:
        st.warning("At least 2 historical observations are required to generate a forecast.")
        return

    periods = st.slider(
        "Select Forecast Periods (Months)",
        min_value=1,
        max_value=12,
        value=3,
        key="pred_periods_slider",
    )

    try:
        result = generate_business_forecast(selected_company_id, periods=periods)
    except Exception as exc:
        st.error(str(exc))
        return

    forecast_df = pd.DataFrame(result["forecast"])
    next_period = forecast_df.iloc[0]
    last_actual = hist_df.iloc[-1]

    st.subheader("3. Forecast Summary KPIs (Next Period Estimate)")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Latest Actual Revenue", f"${last_actual['revenue']:,.2f}")
    k2.metric("Next Forecast Revenue", f"${next_period['revenue']:,.2f}")
    k3.metric("Latest Actual Profit", f"${last_actual['profit']:,.2f}")
    k4.metric("Next Forecast Profit", f"${next_period['profit']:,.2f}")

    # Combined Actual vs Forecasted Chart
    actual_plot = hist_df[["record_date", "revenue", "profit"]].copy()
    actual_plot["Series Type"] = "Actual"
    forecast_plot = forecast_df[["record_date", "revenue", "profit"]].copy()
    forecast_plot["Series Type"] = "Forecasted"
    combined_df = pd.concat([actual_plot, forecast_plot], ignore_index=True)

    c_left, c_right = st.columns(2)
    with c_left:
        fig_rev = px.line(
            combined_df,
            x="record_date",
            y="revenue",
            color="Series Type",
            markers=True,
            title="Actual vs. Forecasted Revenue",
            color_discrete_map={"Actual": "#0f172a", "Forecasted": "#2563eb"},
        )
        fig_rev.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_rev, use_container_width=True)

    with c_right:
        fig_prof = px.line(
            combined_df,
            x="record_date",
            y="profit",
            color="Series Type",
            markers=True,
            title="Actual vs. Forecasted Profit",
            color_discrete_map={"Actual": "#0f172a", "Forecasted": "#0d9488"},
        )
        fig_prof.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_prof, use_container_width=True)

    st.subheader("Forecasted Values Table")
    st.dataframe(forecast_df, use_container_width=True, hide_index=True)

    st.subheader("Model Evaluation Metrics (In-Sample Fit)")
    metrics_df = pd.DataFrame(
        [
            {"Metric": name.capitalize(), "MAE": vals["mae"], "RMSE": vals["rmse"]}
            for name, vals in result["metrics"].items()
        ]
    )
    st.dataframe(metrics_df, use_container_width=True, hide_index=True)

    with st.expander("Limitations & Assumptions", expanded=False):
        st.markdown(
            """
            - **Linear Trend Assumption:** Ordinary least squares linear regression assumes
              historical trends continue linearly without seasonality or structural breaks.
            - **Sample Size:** Small historical datasets produce higher uncertainty; MAE and RMSE
              reflect in-sample fit rather than guaranteed future accuracy.
            """
        )
