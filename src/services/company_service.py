from src.db.database import get_connection


def add_company(company_name, industry, business_size):
    """Insert a new company into the ``companies`` table.

    Errors are caught and re‑raised as a generic ``Exception`` with a clear
    message so that the UI layer can display a friendly ``st.error`` without
    leaking SQLite internals.
    """
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO companies (company_name, industry, business_size)
            VALUES (?, ?, ?)
            """,
            (company_name, industry, business_size),
        )
        connection.commit()
    except Exception as e:
        # Re‑raise a user‑friendly error while preserving the original traceback
        raise Exception(f"Failed to add company: {e}")
    finally:
        # Ensure the connection is always closed
        connection.close()

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO companies (company_name, industry, business_size)
        VALUES (?, ?, ?)
    """, (company_name, industry, business_size))

    connection.commit()
    connection.close()


def get_companies():
    """Return a list of companies ordered by newest first.

    Errors are caught and re‑raised as a generic ``Exception`` so the UI can
    display a clean message.
    """
    try:
        connection = get_connection()
        companies = connection.execute(
            "SELECT * FROM companies ORDER BY id DESC"
        ).fetchall()
        return companies
    except Exception as e:
        raise Exception(f"Failed to retrieve companies: {e}")
    finally:
        connection.close()
    connection = get_connection()

    companies = connection.execute(
        "SELECT * FROM companies ORDER BY id DESC"
    ).fetchall()

    connection.close()
    return companies