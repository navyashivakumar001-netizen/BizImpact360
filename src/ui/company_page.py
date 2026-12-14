import streamlit as st
import pandas as pd

from src.services.company_service import add_company, get_companies
from src.ui.theme import render_page_header, render_page_purpose


def render_company_page():
    """Render the Company Management page."""
    render_page_header(
        "Your Company",
        "Add your business profile so all reports and analyses stay organized by company.",
        badge_text="Step 1",
        badge_type="active",
    )
    render_page_purpose(
        what_it_does="Stores your company name, industry, and size.",
        why_needed="Keeps your business data, risks, and reports separate for each company.",
        what_required="Company name, industry type, and business size.",
        what_result="A saved company profile ready for data upload and analysis.",
    )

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
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    st.divider()

    st.subheader("Registered Companies")
    try:
        companies = get_companies()
        if companies:
            search_query = st.text_input(
                "Search Companies",
                placeholder="Filter by company name or industry...",
                key="company_search_input",
            ).strip().lower()

            filtered = [
                c
                for c in companies
                if not search_query
                or search_query in c["company_name"].lower()
                or search_query in (c["industry"] or "").lower()
            ]

            if not filtered:
                st.info("No companies match your search.")
            else:
                df = pd.DataFrame([dict(c) for c in filtered])
                st.dataframe(df, use_container_width=True, hide_index=True)

                with st.expander("Company Profile Cards", expanded=False):
                    cols = st.columns(3)
                    for idx, comp in enumerate(filtered):
                        with cols[idx % 3]:
                            st.markdown(
                                f"""
                                <div class="biz-card">
                                    <span class="biz-badge biz-badge-teal">{comp['business_size'] or 'N/A'}</span>
                                    <h4 style="margin-top:8px;">{comp['company_name']}</h4>
                                    <p>Industry: {comp['industry'] or 'N/A'} • ID: #{comp['id']}</p>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )
        else:
            st.info("No companies registered yet.")
    except Exception as e:
        st.error(f"Failed to load companies: {e}")