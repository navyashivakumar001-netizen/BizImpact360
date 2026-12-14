# BizImpact 360

**BizImpact 360** is an offline-first Business Impact & Decision Intelligence Assistant built with Python, Streamlit, Plotly, Pandas, NumPy, and SQLite.

## Key Capabilities
- **Business Overview & Guided Workflow**: Live SQLite KPIs, Business Health Score, and an 8-step guided checklist.
- **Automatic Business Check**: Single-upload CSV/Excel ingestion, data-quality report, KPIs, insights, risk indicators, backtested forecasts, what-if scenarios, and decision recommendations.
- **Business Advisor & Alerts**: Smart alerts, monthly goal tracker, synthetic Demo Mode (`SmartRetail (Demo)`), and plain-English Q&A (via local Ollama when running, or offline Rule-Based Assistant).
- **Full Suite of Modules**: Company Management, Business Needs (Requirements), Impact Analysis, Process Improvement, What-if Simulation, Risk Analysis (5×5 Matrix), Future Prediction, Decision Intelligence (MCDA), and Executive Reports.

## Technology Stack
- **Frontend / UI**: Streamlit, Plotly
- **Data & Analytics**: Pandas, NumPy, OpenPyXL
- **Database**: SQLite (`src/db/database.py`, `src/db/init_db.py`)
- **Optional Local AI**: Ollama (`http://localhost:11434`) with offline Rule-Based fallback
- **Testing**: Pytest

## Architecture
- `app.py`: Main Streamlit entry point and 12-module navigation router.
- `src/config/settings.py`: Environment-aware configuration (`APP_MODE`, `APP_DB_PATH`).
- `src/db/`: SQLite connection management and idempotent schema initialization.
- `src/services/`: Modular business logic (company, requirements, impact, process, risk, simulation, prediction, decision, insights, auto-analysis, advisor).
- `src/ui/`: Dark enterprise Streamlit pages and shared theme components.
- `tests/`: Isolated unit, integration, and deployment smoke tests.

## Demo Instructions
1. Launch the app (`streamlit run app.py`).
2. Open **💡 Business Advisor** in the sidebar and click **Load Synthetic Demo Data (SmartRetail)**.
3. Explore **📈 Business Overview**, **🤖 Automatic Business Check**, **⚠️ What Could Go Wrong?**, **📉 What May Happen Next**, and **📄 Business Reports** using the synthetic `SmartRetail (Demo)` company.

## Local Setup & Run
```bash
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Running Tests
```bash
.\venv\Scripts\python.exe -m pytest -v
```

## Streamlit Community Cloud Deployment
1. Push the repository to GitHub (**ensure `data/*.db`, `.env`, and `venv/` are excluded via `.gitignore`**).
2. Go to [share.streamlit.io](https://share.streamlit.io) and connect your GitHub repository.
3. Set the main file path to `app.py` and Python version to `3.13`.
4. Click **Deploy**.

### Important Deployment Limitations
- **Ephemeral SQLite Storage**: On Streamlit Community Cloud, local SQLite (`data/bizimpact.db`) is stored in the container filesystem and **resets when the container restarts or redeploys**. Do not claim permanent cloud database persistence with local SQLite; use a managed database (e.g., PostgreSQL) for permanent multi-session cloud persistence.
- **Local Ollama AI**: Ollama is optional and only runs locally (`http://localhost:11434`). On Streamlit Community Cloud, the app automatically falls back to the offline **Rule-Based Business Assistant**.
- **Excel Uploads**: `.xlsx`/`.xls` uploads require `openpyxl` if enabled; CSV uploads work out of the box.
