"""Shared enterprise UI theme, layout helpers, and placeholder components."""

import streamlit as st


def apply_enterprise_theme():
    """Apply consistent enterprise CSS styling across all pages."""
    st.markdown(
        """
        <style>
        /* Main canvas */
        .stApp {
            background-color: #f8fafc;
            color: #0f172a;
        }

        /* Dark navy sidebar */
        section[data-testid="stSidebar"] {
            background-color: #0f172a;
            border-right: 1px solid #1e293b;
        }
        section[data-testid="stSidebar"] * {
            color: #e2e8f0;
        }
        section[data-testid="stSidebar"] .stCaption {
            color: #94a3b8 !important;
        }
        section[data-testid="stSidebar"] hr {
            border-color: #1e293b;
        }

        /* KPI metric cards */
        div[data-testid="stMetric"] {
            background-color: #ffffff;
            padding: 18px 20px;
            border-radius: 10px;
            border: 1px solid #e2e8f0;
            border-left: 4px solid #2563eb;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
        }
        div[data-testid="stMetric"] label {
            color: #475569 !important;
            font-weight: 600;
            font-size: 0.85rem;
        }
        div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
            color: #0f172a !important;
            font-weight: 700;
        }

        /* Primary buttons */
        .stButton > button[kind="primary"],
        .stFormSubmitButton > button {
            background-color: #2563eb;
            color: #ffffff;
            border: none;
            border-radius: 8px;
            font-weight: 600;
            padding: 0.45rem 1.1rem;
        }
        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button:hover {
            background-color: #1d4ed8;
            color: #ffffff;
        }

        /* Secondary buttons */
        .stButton > button[kind="secondary"] {
            border-radius: 8px;
            border: 1px solid #cbd5e1;
            font-weight: 500;
        }

        /* Forms & dataframes */
        div[data-testid="stForm"] {
            background-color: #ffffff;
            padding: 20px;
            border-radius: 10px;
            border: 1px solid #e2e8f0;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }

        /* Enterprise badges */
        .biz-badge {
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.02em;
        }
        .biz-badge-active {
            background-color: #dcfce7;
            color: #166534;
            border: 1px solid #bbf7d0;
        }
        .biz-badge-dev {
            background-color: #fef3c7;
            color: #92400e;
            border: 1px solid #fde68a;
        }
        .biz-badge-teal {
            background-color: #ccfbf1;
            color: #115e59;
            border: 1px solid #99f6e4;
        }

        /* Module info card */
        .biz-card {
            background-color: #ffffff;
            padding: 18px 20px;
            border-radius: 10px;
            border: 1px solid #e2e8f0;
            margin-bottom: 12px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }
        .biz-card h4 {
            margin: 0 0 6px 0;
            color: #0f172a;
            font-size: 1rem;
        }
        .biz-card p {
            margin: 0;
            color: #475569;
            font-size: 0.88rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str, badge_text: str = None, badge_type: str = "teal"):
    """Render a consistent enterprise page header with optional status badge."""
    badge_class = {
        "active": "biz-badge-active",
        "dev": "biz-badge-dev",
        "teal": "biz-badge-teal",
    }.get(badge_type, "biz-badge-teal")

    if badge_text:
        st.markdown(
            f'<span class="biz-badge {badge_class}">{badge_text}</span>',
            unsafe_allow_html=True,
        )
    st.title(title)
    st.caption(subtitle)
    st.divider()


def render_module_placeholder(
    title: str,
    subtitle: str,
    purpose: str,
    analyses: list[str],
    expected_inputs: list[str],
    expected_outputs: list[str],
    status: str = "Planned / In Development",
):
    """Render a clearly labelled placeholder page for upcoming modules."""
    render_page_header(title, subtitle, badge_text=status, badge_type="dev")

    st.info(
        f"**Module Status: {status}** — This module is not yet implemented. "
        "The specification below outlines its planned offline-first capabilities."
    )

    st.subheader("Module Purpose")
    st.write(purpose)

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Planned Analyses")
        for item in analyses:
            st.markdown(f"- {item}")

        st.subheader("Expected Inputs")
        for item in expected_inputs:
            st.markdown(f"- {item}")

    with col2:
        st.subheader("Expected Outputs")
        for item in expected_outputs:
            st.markdown(f"- {item}")
