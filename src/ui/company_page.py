import streamlit as st
import pandas as pd

from src.services.company_service import add_company, get_companies


def render_company_page():
    """Render the Company Management page.

    The page shows a registration form (Company Name, Industry, Business Size)
    and a table of already‑registered companies. Errors from the service layer
    are caught and displayed with ``st.error`` so the UI stays responsive.
    """
    st.title("Company Management")
    st.write("Register and manage business details.")

    st.subheader("Register New Company")

    # ----- Registration form -----
    with st.form(key="company_form"):
        company_name = st.text_input("Company Name")
        industry = st.selectbox(
            "Industry",
            ["Retail", "Healthcare", "IT", "Manufacturing", "Finance", "Other"]
        )
        business_size = st.selectbox(
            "Business Size",
            ["Small", "Medium", "Large"]
        )
        submitted = st.form_submit_button("Save Company")

        if submitted:
            if not company_name.strip():
                st.error("Please enter the company name.")
            else:
                try:
                    add_company(company_name, industry, business_size)
                    st.success("Company details saved successfully!")
                    # Refresh the page so the new entry appears in the table
                    st.experimental_rerun()
                except Exception as e:
                    st.error(str(e))

    st.divider()

    st.subheader("Registered Companies")
    try:
        companies = get_companies()
        if companies:
            df = pd.DataFrame([dict(c) for c in companies])
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No companies registered yet.")
    except Exception as e:
        st.error(f"Failed to load companies: {e}")


    st.title("Company Management")
    st.write("Register and manage business details.")

    st.subheader("Register New Company")

    with st.form("company_form"):

        company_name = st.text_input("Company Name")

        industry = st.selectbox(
            "Industry",
            ["Retail", "Healthcare", "IT", "Manufacturing", "Finance", "Other"]
        )

        business_size = st.selectbox(
            "Business Size",
            ["Small", "Medium", "Large"]
        )

        submitted = st.form_submit_button("Save Company")

        if submitted:

            if company_name.strip():

                add_company(
                    company_name,
                    industry,
                    business_size
                )
                st.success("Company details saved successfully!")
                # Refresh the page so the new company appears in the list
                st.experimental_rerun()

            else:
                st.error("Please enter the company name.")

    st.divider()

    st.subheader("Registered Companies")

    companies = get_companies()

    if companies:
        df = pd.DataFrame(
            [dict(company) for company in companies]
        )
        st.dataframe(df, use_container_width=True)
    else:
        st.info("No companies registered yet.")