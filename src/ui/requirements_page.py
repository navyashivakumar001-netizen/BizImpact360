"""Streamlit UI page for Requirements Management."""

import pandas as pd
import streamlit as st

from src.services.company_service import get_companies
from src.services.requirements_service import (
    VALID_PRIORITIES,
    VALID_STATUSES,
    add_requirement,
    delete_requirement,
    get_requirements,
    update_requirement,
)
from src.ui.theme import render_page_header, render_page_purpose


def _safe_index(options, value, default=0):
    """Return index of ``value`` in ``options``, falling back to ``default``."""
    try:
        return list(options).index(value)
    except ValueError:
        return default


def render_requirements_page():
    """Render the Requirements Management page."""
    render_page_header(
        "Business Needs",
        "Write down what improvements or changes your business needs.",
        badge_text="Active Module",
        badge_type="active",
    )
    render_page_purpose(
        what_it_does="Tracks the goals, upgrades, or fixes your business needs.",
        why_needed="Helps you prioritize what matters most and link it to impact and risk checks.",
        what_required="Select a company, enter a short name, description, priority, and status.",
        what_result="An organized list of business needs you can filter, update, or remove.",
    )

    try:
        companies = get_companies()
    except Exception as exc:
        st.error(f"Failed to load registered companies: {exc}")
        return

    if not companies:
        st.info(
            "No companies are registered yet. Please add a company in "
            "Company Management before creating requirements."
        )
        return

    company_labels = {
        c["id"]: f"{c['company_name']} (ID: {c['id']})" for c in companies
    }
    company_ids = list(company_labels.keys())

    # -------------------------------------------------
    # 1. ADD NEW REQUIREMENT
    # -------------------------------------------------
    st.subheader("Add New Requirement")
    with st.form(key="add_requirement_form", clear_on_submit=True):
        selected_company_id = st.selectbox(
            "Select Company",
            options=company_ids,
            format_func=lambda cid: company_labels[cid],
        )
        requirement_name = st.text_input("Requirement Name")
        description = st.text_area("Description")

        col1, col2 = st.columns(2)
        priority = col1.selectbox("Priority", list(VALID_PRIORITIES), index=1)
        status = col2.selectbox("Status", list(VALID_STATUSES), index=0)

        submitted = st.form_submit_button("Save Requirement")
        if submitted:
            if not requirement_name.strip():
                st.error("Please enter a requirement name.")
            else:
                try:
                    add_requirement(
                        company_id=selected_company_id,
                        requirement_name=requirement_name,
                        description=description,
                        priority=priority,
                        status=status,
                    )
                    st.success("Requirement saved successfully!")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

    st.divider()

    # -------------------------------------------------
    # 2. FILTER & DISPLAY SAVED REQUIREMENTS
    # -------------------------------------------------
    st.subheader("Saved Requirements")
    f_col1, f_col2, f_col3 = st.columns(3)

    filter_company = f_col1.selectbox(
        "Filter by Company",
        options=["All"] + company_ids,
        format_func=lambda val: "All Companies" if val == "All" else company_labels[val],
    )
    filter_priority = f_col2.selectbox(
        "Filter by Priority",
        options=["All"] + list(VALID_PRIORITIES),
    )
    filter_status = f_col3.selectbox(
        "Filter by Status",
        options=["All"] + list(VALID_STATUSES),
    )

    try:
        requirements = get_requirements(
            company_id=None if filter_company == "All" else filter_company,
            priority=None if filter_priority == "All" else filter_priority,
            status=None if filter_status == "All" else filter_status,
        )
    except Exception as exc:
        st.error(f"Failed to load requirements: {exc}")
        return

    if not requirements:
        st.info("No requirements match the selected filters.")
        return

    table_rows = [
        {
            "ID": row["id"],
            "Company": row["company_name"] or f"Company #{row['company_id']}",
            "Requirement Name": row["requirement_name"],
            "Description": row["description"] or "",
            "Priority": row["priority"],
            "Status": row["status"],
        }
        for row in requirements
    ]
    st.dataframe(
        pd.DataFrame(table_rows),
        use_container_width=True,
        hide_index=True,
    )

    st.divider()

    # -------------------------------------------------
    # 3. EDIT OR DELETE EXISTING REQUIREMENT
    # -------------------------------------------------
    st.subheader("Manage Existing Requirement")
    req_by_id = {row["id"]: row for row in requirements}
    selected_req_id = st.selectbox(
        "Select Requirement",
        options=list(req_by_id.keys()),
        format_func=lambda rid: (
            f"#{rid} - {req_by_id[rid]['requirement_name']} "
            f"({req_by_id[rid]['company_name'] or 'Unknown Company'})"
        ),
    )
    selected_req = req_by_id[selected_req_id]

    with st.form(key=f"edit_requirement_form_{selected_req_id}"):
        edit_company_id = st.selectbox(
            "Company",
            options=company_ids,
            index=_safe_index(company_ids, selected_req["company_id"], 0),
            format_func=lambda cid: company_labels[cid],
        )
        edit_name = st.text_input(
            "Requirement Name",
            value=selected_req["requirement_name"],
        )
        edit_description = st.text_area(
            "Description",
            value=selected_req["description"] or "",
        )

        e_col1, e_col2 = st.columns(2)
        edit_priority = e_col1.selectbox(
            "Priority",
            options=list(VALID_PRIORITIES),
            index=_safe_index(VALID_PRIORITIES, selected_req["priority"], 1),
        )
        edit_status = e_col2.selectbox(
            "Status",
            options=list(VALID_STATUSES),
            index=_safe_index(VALID_STATUSES, selected_req["status"], 0),
        )

        update_submitted = st.form_submit_button("Update Requirement")
        if update_submitted:
            if not edit_name.strip():
                st.error("Requirement name cannot be empty.")
            else:
                try:
                    update_requirement(
                        requirement_id=selected_req_id,
                        requirement_name=edit_name,
                        description=edit_description,
                        priority=edit_priority,
                        status=edit_status,
                        company_id=edit_company_id,
                    )
                    st.success(f"Requirement #{selected_req_id} updated successfully!")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

    # Delete workflow with explicit confirmation state (without st.confirm)
    confirm_key = "confirm_delete_requirement_id"
    if st.button("Delete Requirement", key=f"trigger_delete_{selected_req_id}"):
        st.session_state[confirm_key] = selected_req_id

    if st.session_state.get(confirm_key) == selected_req_id:
        st.warning(
            f"Confirm deletion of requirement #{selected_req_id} "
            f"('{selected_req['requirement_name']}')? This action cannot be undone."
        )
        d_col1, d_col2 = st.columns(2)
        if d_col1.button(
            "Confirm Delete",
            key=f"confirm_delete_btn_{selected_req_id}",
            type="primary",
        ):
            try:
                delete_requirement(selected_req_id)
                st.session_state.pop(confirm_key, None)
                st.success(f"Requirement #{selected_req_id} deleted successfully!")
                st.rerun()
            except Exception as exc:
                st.error(str(exc))
        if d_col2.button("Cancel", key=f"cancel_delete_btn_{selected_req_id}"):
            st.session_state.pop(confirm_key, None)
            st.rerun()
