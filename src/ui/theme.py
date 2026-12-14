"""Shared dark enterprise UI theme, layout helpers, and placeholder components."""

import streamlit as st


def apply_enterprise_theme():
    """Apply consolidated high-contrast dark enterprise CSS across all 10 modules."""
    st.markdown(
        """
        <style>
        /* =========================================================
           1. GLOBAL CANVAS & TYPOGRAPHY
           ========================================================= */
        .stApp,
        [data-testid="stAppViewContainer"] {
            background-color: #0B1120 !important;
            color: #F8FAFC !important;
        }

        [data-testid="stHeader"] {
            background-color: rgba(11, 17, 32, 0.9) !important;
        }

        /* Headings */
        [data-testid="stAppViewContainer"] h1,
        [data-testid="stAppViewContainer"] h2,
        [data-testid="stAppViewContainer"] h3,
        [data-testid="stAppViewContainer"] h4 {
            color: #F8FAFC !important;
            font-weight: 700 !important;
        }

        /* Body & markdown text */
        [data-testid="stAppViewContainer"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stAppViewContainer"] [data-testid="stMarkdownContainer"] li,
        [data-testid="stAppViewContainer"] [data-testid="stMarkdownContainer"] span {
            color: #CBD5E1 !important;
        }

        /* Captions & muted text */
        [data-testid="stAppViewContainer"] [data-testid="stCaptionContainer"],
        [data-testid="stAppViewContainer"] [data-testid="stCaptionContainer"] p,
        [data-testid="stAppViewContainer"] .stCaption {
            color: #94A3B8 !important;
            opacity: 1 !important;
        }

        hr {
            border-color: #334155 !important;
        }

        /* =========================================================
           2. SIDEBAR – HIGH-CONTRAST DARK NAVIGATION
           ========================================================= */
        section[data-testid="stSidebar"] {
            background-color: #111827 !important;
            border-right: 1px solid #334155 !important;
        }

        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
            color: #F8FAFC !important;
        }

        section[data-testid="stSidebar"] .stCaption,
        section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
            color: #94A3B8 !important;
        }

        /* Sidebar radio group items */
        section[data-testid="stSidebar"] [role="radiogroup"] label {
            background-color: transparent !important;
            border-radius: 8px !important;
            padding: 8px 12px !important;
            margin-bottom: 4px !important;
            border-left: 3px solid transparent !important;
            transition: background-color 0.15s ease, border-color 0.15s ease !important;
        }

        section[data-testid="stSidebar"] [role="radiogroup"] label:hover {
            background-color: #1E293B !important;
        }

        section[data-testid="stSidebar"] [role="radiogroup"] label p,
        section[data-testid="stSidebar"] [role="radiogroup"] label span {
            color: #CBD5E1 !important;
            font-weight: 500 !important;
        }

        /* Active navigation item */
        section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
            background-color: #1E40AF !important;
            border-left: 3px solid #06B6D4 !important;
        }

        section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p,
        section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) span {
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }

        /* =========================================================
           3. CARDS, METRICS & FORMS
           ========================================================= */
        div[data-testid="stMetric"] {
            background-color: #172235 !important;
            padding: 18px 20px !important;
            border-radius: 10px !important;
            border: 1px solid #334155 !important;
            border-left: 4px solid #3B82F6 !important;
        }

        div[data-testid="stMetric"] label,
        div[data-testid="stMetric"] [data-testid="stMetricLabel"] p {
            color: #CBD5E1 !important;
            font-weight: 600 !important;
        }

        div[data-testid="stMetric"] [data-testid="stMetricValue"] {
            color: #F8FAFC !important;
            font-weight: 700 !important;
        }

        div[data-testid="stForm"] {
            background-color: #172235 !important;
            padding: 20px !important;
            border-radius: 10px !important;
            border: 1px solid #334155 !important;
        }

        .biz-card {
            background-color: #172235;
            padding: 18px 20px;
            border-radius: 10px;
            border: 1px solid #334155;
            margin-bottom: 12px;
            transition: border-color 0.15s ease;
        }
        .biz-card:hover {
            border-color: #3B82F6;
        }
        .biz-card h4 {
            margin: 0 0 6px 0;
            color: #F8FAFC !important;
            font-size: 1rem;
        }
        .biz-card p {
            margin: 0;
            color: #CBD5E1 !important;
            font-size: 0.88rem;
        }

        /* =========================================================
           4. FORM INPUTS, LABELS, DROPDOWNS & BUTTONS
           ========================================================= */
        [data-testid="stAppViewContainer"] [data-testid="stWidgetLabel"] label,
        [data-testid="stAppViewContainer"] [data-testid="stWidgetLabel"] p {
            color: #F8FAFC !important;
            font-weight: 600 !important;
            opacity: 1 !important;
        }

        [data-testid="stAppViewContainer"] input,
        [data-testid="stAppViewContainer"] textarea {
            background-color: #1E293B !important;
            color: #F8FAFC !important;
            border: 1px solid #334155 !important;
            border-radius: 8px !important;
        }

        [data-testid="stAppViewContainer"] input::placeholder,
        [data-testid="stAppViewContainer"] textarea::placeholder {
            color: #94A3B8 !important;
            opacity: 1 !important;
        }

        [data-testid="stAppViewContainer"] [data-baseweb="select"] > div {
            background-color: #1E293B !important;
            color: #F8FAFC !important;
            border-color: #334155 !important;
        }
        [data-testid="stAppViewContainer"] [data-baseweb="select"] span {
            color: #F8FAFC !important;
        }
        [data-baseweb="menu"],
        [data-baseweb="menu"] li {
            background-color: #1E293B !important;
            color: #F8FAFC !important;
        }
        [data-baseweb="menu"] li:hover {
            background-color: #334155 !important;
        }

        /* Buttons */
        .stButton > button[kind="primary"],
        .stFormSubmitButton > button {
            background-color: #3B82F6 !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            padding: 0.45rem 1.1rem !important;
        }
        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button:hover {
            background-color: #2563EB !important;
            color: #FFFFFF !important;
        }

        .stButton > button[kind="secondary"],
        .stDownloadButton > button {
            background-color: #1E293B !important;
            color: #F8FAFC !important;
            border: 1px solid #334155 !important;
            border-radius: 8px !important;
            font-weight: 500 !important;
        }
        .stButton > button[kind="secondary"]:hover,
        .stDownloadButton > button:hover {
            border-color: #3B82F6 !important;
            color: #FFFFFF !important;
        }

        /* Expanders, Tabs & File Uploader */
        [data-testid="stExpander"] {
            background-color: #172235 !important;
            border: 1px solid #334155 !important;
            border-radius: 10px !important;
        }
        [data-testid="stExpander"] summary p {
            color: #F8FAFC !important;
            font-weight: 600 !important;
        }

        [data-testid="stFileUploader"] section {
            background-color: #1E293B !important;
            border: 1px dashed #334155 !important;
            color: #CBD5E1 !important;
        }

        /* Badges */
        .biz-badge {
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.02em;
        }
        .biz-badge-active {
            background-color: rgba(34, 197, 94, 0.16);
            color: #4ADE80;
            border: 1px solid rgba(34, 197, 94, 0.4);
        }
        .biz-badge-dev {
            background-color: rgba(245, 158, 11, 0.16);
            color: #FBBF24;
            border: 1px solid rgba(245, 158, 11, 0.4);
        }
        .biz-badge-teal {
            background-color: rgba(6, 182, 212, 0.16);
            color: #22D3EE;
            border: 1px solid rgba(6, 182, 212, 0.4);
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


def render_page_purpose(what_it_does: str, why_needed: str, what_required: str, what_result: str):
    """Render a plain-English 4-part purpose guide at the top of a page."""
    st.markdown(
        f"""
        <div class="biz-card" style="border-left: 4px solid #06B6D4;">
            <p style="margin-bottom:6px;"><strong>What this page does:</strong> {what_it_does}</p>
            <p style="margin-bottom:6px;"><strong>Why you need it:</strong> {why_needed}</p>
            <p style="margin-bottom:6px;"><strong>What you need to provide:</strong> {what_required}</p>
            <p style="margin-bottom:0;"><strong>What you will get:</strong> {what_result}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_simple_finding(
    what_we_found: str,
    why_it_matters: str,
    what_you_can_do: str,
    evidence: str,
    kind: str = "info",
):
    """Render an analysis finding in plain English with supporting evidence."""
    border_color = {
        "warning": "#F59E0B",
        "opportunity": "#22C55E",
        "danger": "#EF4444",
    }.get(kind, "#3B82F6")

    st.markdown(
        f"""
        <div class="biz-card" style="border-left: 4px solid {border_color};">
            <p style="margin-bottom:6px;"><strong>WHAT WE FOUND:</strong> {what_we_found}</p>
            <p style="margin-bottom:6px;"><strong>WHY IT MATTERS:</strong> {why_it_matters}</p>
            <p style="margin-bottom:6px;"><strong>WHAT YOU CAN DO:</strong> {what_you_can_do}</p>
            <p style="margin-bottom:0; color:#94A3B8;"><strong>EVIDENCE:</strong> {evidence}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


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
