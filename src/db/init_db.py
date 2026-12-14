from src.db.database import get_connection


def create_tables():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            industry TEXT,
            business_size TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS requirements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER,
            requirement_name TEXT NOT NULL,
            description TEXT,
            priority TEXT,
            status TEXT DEFAULT 'Pending',
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            decision_title TEXT NOT NULL,
            alternative_name TEXT NOT NULL,
            financial_score REAL NOT NULL,
            efficiency_score REAL NOT NULL,
            risk_score REAL NOT NULL,
            stakeholder_score REAL NOT NULL,
            forecast_score REAL NOT NULL,
            weighted_score REAL NOT NULL,
            recommendation_notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS historical_business_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            record_date TEXT NOT NULL,
            revenue REAL NOT NULL,
            sales REAL NOT NULL,
            cost REAL NOT NULL,
            profit REAL NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            decision_title TEXT NOT NULL,
            alternative_name TEXT NOT NULL,
            financial_score REAL NOT NULL,
            efficiency_score REAL NOT NULL,
            risk_score REAL NOT NULL,
            stakeholder_score REAL NOT NULL,
            forecast_score REAL NOT NULL,
            weighted_score REAL NOT NULL,
            recommendation_notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS impact_analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            requirement_id INTEGER NOT NULL,
            affected_departments TEXT,
            affected_stakeholders TEXT,
            financial_impact_amount REAL NOT NULL DEFAULT 0.0,
            financial_impact_score REAL NOT NULL,
            operational_impact_level TEXT NOT NULL,
            operational_impact_score REAL NOT NULL,
            overall_impact_score REAL NOT NULL,
            impact_category TEXT NOT NULL,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id),
            FOREIGN KEY (requirement_id) REFERENCES requirements(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS simulations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            decision_title TEXT NOT NULL,
            scenario_name TEXT NOT NULL,
            is_baseline INTEGER NOT NULL DEFAULT 0,
            selling_price REAL NOT NULL DEFAULT 0.0,
            sales_volume REAL NOT NULL DEFAULT 0.0,
            unit_cost REAL NOT NULL DEFAULT 0.0,
            additional_expenses REAL NOT NULL DEFAULT 0.0,
            revenue REAL NOT NULL DEFAULT 0.0,
            total_cost REAL NOT NULL DEFAULT 0.0,
            profit REAL NOT NULL DEFAULT 0.0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            decision_title TEXT NOT NULL,
            alternative_name TEXT NOT NULL,
            financial_score REAL NOT NULL,
            efficiency_score REAL NOT NULL,
            risk_score REAL NOT NULL,
            stakeholder_score REAL NOT NULL,
            forecast_score REAL NOT NULL,
            weighted_score REAL NOT NULL,
            recommendation_notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS historical_business_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            record_date TEXT NOT NULL,
            revenue REAL NOT NULL,
            sales REAL NOT NULL,
            cost REAL NOT NULL,
            profit REAL NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            decision_title TEXT NOT NULL,
            alternative_name TEXT NOT NULL,
            financial_score REAL NOT NULL,
            efficiency_score REAL NOT NULL,
            risk_score REAL NOT NULL,
            stakeholder_score REAL NOT NULL,
            forecast_score REAL NOT NULL,
            weighted_score REAL NOT NULL,
            recommendation_notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS risks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            requirement_id INTEGER,
            impact_analysis_id INTEGER,
            risk_title TEXT NOT NULL,
            description TEXT,
            risk_category TEXT NOT NULL,
            probability INTEGER NOT NULL,
            severity INTEGER NOT NULL,
            risk_score INTEGER NOT NULL,
            risk_level TEXT NOT NULL,
            mitigation_strategy TEXT,
            status TEXT NOT NULL DEFAULT 'Open',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id),
            FOREIGN KEY (requirement_id) REFERENCES requirements(id),
            FOREIGN KEY (impact_analysis_id) REFERENCES impact_analyses(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS process_analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            requirement_id INTEGER NOT NULL,
            process_name TEXT NOT NULL,
            existing_process TEXT,
            proposed_process TEXT,
            process_steps TEXT,
            affected_departments TEXT,
            current_time REAL NOT NULL DEFAULT 0.0,
            proposed_time REAL NOT NULL DEFAULT 0.0,
            current_cost REAL NOT NULL DEFAULT 0.0,
            proposed_cost REAL NOT NULL DEFAULT 0.0,
            time_saved REAL NOT NULL DEFAULT 0.0,
            cost_saved REAL NOT NULL DEFAULT 0.0,
            efficiency_improvement_pct REAL NOT NULL DEFAULT 0.0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id),
            FOREIGN KEY (requirement_id) REFERENCES requirements(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS simulations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            decision_title TEXT NOT NULL,
            scenario_name TEXT NOT NULL,
            is_baseline INTEGER NOT NULL DEFAULT 0,
            selling_price REAL NOT NULL DEFAULT 0.0,
            sales_volume REAL NOT NULL DEFAULT 0.0,
            unit_cost REAL NOT NULL DEFAULT 0.0,
            additional_expenses REAL NOT NULL DEFAULT 0.0,
            revenue REAL NOT NULL DEFAULT 0.0,
            total_cost REAL NOT NULL DEFAULT 0.0,
            profit REAL NOT NULL DEFAULT 0.0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            decision_title TEXT NOT NULL,
            alternative_name TEXT NOT NULL,
            financial_score REAL NOT NULL,
            efficiency_score REAL NOT NULL,
            risk_score REAL NOT NULL,
            stakeholder_score REAL NOT NULL,
            forecast_score REAL NOT NULL,
            weighted_score REAL NOT NULL,
            recommendation_notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS historical_business_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            record_date TEXT NOT NULL,
            revenue REAL NOT NULL,
            sales REAL NOT NULL,
            cost REAL NOT NULL,
            profit REAL NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            decision_title TEXT NOT NULL,
            alternative_name TEXT NOT NULL,
            financial_score REAL NOT NULL,
            efficiency_score REAL NOT NULL,
            risk_score REAL NOT NULL,
            stakeholder_score REAL NOT NULL,
            forecast_score REAL NOT NULL,
            weighted_score REAL NOT NULL,
            recommendation_notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
    """)

    connection.commit()
    connection.close()


if __name__ == "__main__":
    create_tables()
    print("BizImpact 360 database tables created successfully!")