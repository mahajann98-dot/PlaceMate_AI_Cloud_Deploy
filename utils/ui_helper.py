"""Shared SaaS UI helper components and Smartphone Simulator for PlaceMate AI."""

from __future__ import annotations

import streamlit as st

VIEW_DESKTOP = "🖥️ Desktop View"
VIEW_MOBILE = "📱 Mobile View"


def is_mobile_view() -> bool:
    """Return True when Mobile View is active in durable session state."""
    return st.session_state.get("app_view_mode") == VIEW_MOBILE


def render_mobile_phone_chrome() -> None:
    """Render the sleek Dynamic Island bar inside the top of the smartphone screen."""
    st.html(
        """
        <div style="
            position: sticky;
            top: 0;
            z-index: 40;
            background: #ffffff;
            padding: 10px 4px 6px 4px;
            margin: 0 -4px 4px -4px;
            display: flex;
            align-items: center;
            justify-content: center;
        ">
            <div style="
                width: 84px;
                height: 19px;
                background: #0f172a;
                border-radius: 999px;
                display: flex;
                align-items: center;
                justify-content: flex-end;
                padding-right: 7px;
                box-shadow: inset 0 0 0 1px #334155;
            ">
                <span style="
                    width: 7px;
                    height: 7px;
                    border-radius: 50%;
                    background: #1e293b;
                    border: 1px solid #475569;
                    display: inline-block;
                "></span>
            </div>
        </div>
        """
    )


def inject_saas_polish(is_mobile: bool = False) -> None:
    """Apply modern SaaS card styling, gradient polish, and 78.0mm x 163.4mm Smartphone Simulator."""
    mobile_css = ""
    if is_mobile:
        mobile_css = """
        /* Hide desktop sidebar & chrome in Mobile Simulator mode */
        section[data-testid="stSidebar"],
        button[data-testid="stSidebarCollapsedControl"],
        div[data-testid="collapsedControl"],
        header[data-testid="stHeader"] {
            display: none !important;
        }
        /* Clean studio backdrop behind the centered phone */
        section.stMain, div[data-testid="stAppViewContainer"] {
            background: linear-gradient(180deg, #fafaf9 0%, #f1f5f9 100%) !important;
        }
        /* Exact Physical Smartphone Dimensions: 78.0 mm (3.07 in) x 163.4 mm (6.43 in) */
        div[data-testid="stMainBlockContainer"],
        section.stMain .block-container {
            box-sizing: border-box !important;
            width: 78.0mm !important;
            max-width: 78.0mm !important;
            min-width: 78.0mm !important;
            height: 163.4mm !important;
            min-height: 163.4mm !important;
            max-height: 163.4mm !important;
            overflow-y: auto !important;
            overflow-x: hidden !important;
            margin: 1.25rem auto 1.5rem auto !important;
            padding: 0 0.65rem 1.5rem 0.65rem !important;
            background-color: #ffffff !important;
            border: 9px solid #111827 !important;
            border-radius: 38px !important;
            box-shadow: 0 28px 65px rgba(15, 23, 42, 0.25), 0 0 0 2px #475569 !important;
        }
        /* On actual mobile viewports, drop the outer bezel so it fills 100% cleanly */
        @media (max-width: 520px) {
            div[data-testid="stMainBlockContainer"],
            section.stMain .block-container {
                width: 100% !important;
                max-width: 100% !important;
                min-width: 0 !important;
                height: auto !important;
                min-height: 0 !important;
                max-height: none !important;
                margin: 0 !important;
                border: none !important;
                border-radius: 0 !important;
                box-shadow: none !important;
                padding: 0.5rem 0.65rem 1.5rem 0.65rem !important;
            }
        }
        /* Stack multi-column page layouts vertically inside the phone screen */
        div[data-testid="stHorizontalBlock"] {
            flex-direction: column !important;
            gap: 0.6rem !important;
        }
        div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
            width: 100% !important;
            min-width: 100% !important;
            flex: 1 1 100% !important;
        }
        /* Keep the compact 2-button mobile top nav row horizontal */
        .st-key-mobile_nav_row div[data-testid="stHorizontalBlock"] {
            flex-direction: row !important;
            gap: 0.45rem !important;
        }
        .st-key-mobile_nav_row div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
            width: auto !important;
            min-width: 0 !important;
            flex: 1 1 0% !important;
        }
        /* Touch-friendly full-width buttons with multi-line text wrapping */
        .stButton > button, .stDownloadButton > button {
            width: 100% !important;
            height: auto !important;
            min-height: 2.35rem !important;
            white-space: normal !important;
            word-break: break-word !important;
            line-height: 1.35 !important;
            padding: 0.45rem 0.7rem !important;
        }
        .stButton > button p, .stDownloadButton > button p {
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: unset !important;
        }
        /* Wrap tabs & segmented controls so tab titles never clip */
        div[data-baseweb="tab-list"] {
            flex-wrap: wrap !important;
            gap: 0.2rem 0.65rem !important;
        }
        div[data-baseweb="tab-list"] button[role="tab"] {
            font-size: 0.85rem !important;
            padding: 0.35rem 0.25rem !important;
        }
        div[data-testid="stSegmentedControl"] > div {
            flex-wrap: wrap !important;
        }
        div[data-testid="stExpander"] summary p,
        div[data-testid="stAlert"] p,
        div[data-testid="stMetricValue"] {
            white-space: normal !important;
            word-break: break-word !important;
            font-size: 0.92rem !important;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.45rem !important;
        }
        h1 { font-size: 1.4rem !important; line-height: 1.25 !important; }
        h2, h3 { font-size: 1.12rem !important; }
        h4, h5 { font-size: 0.98rem !important; }
        p, li, label { font-size: 0.88rem !important; }
        div[data-testid="stPlotlyChart"],
        div[data-testid="stFileUploader"] {
            max-width: 100% !important;
            overflow-x: hidden !important;
        }
        table {
            display: block !important;
            max-width: 100% !important;
            overflow-x: auto !important;
            -webkit-overflow-scrolling: touch;
        }
        """

    st.html(
        f"""
        <style>
        /* Crisp SaaS cards with soft ambient shadow */
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: #FFFFFF;
            border-radius: 14px;
            border-color: #E2E8F0 !important;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04), 0 1px 2px rgba(15, 23, 42, 0.03);
            transition: box-shadow 0.2s ease, transform 0.2s ease;
        }}
        div[data-testid="stVerticalBlockBorderWrapper"]:hover {{
            box-shadow: 0 8px 22px rgba(30, 58, 138, 0.08);
        }}
        /* Modern SaaS buttons */
        .stButton > button, .stDownloadButton > button {{
            font-weight: 600;
            border-radius: 10px !important;
            transition: transform 0.14s ease, box-shadow 0.16s ease;
        }}
        .stButton > button:hover, .stDownloadButton > button:hover {{
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(91, 91, 214, 0.18);
        }}
        /* Prevent metric label clipping */
        div[data-testid="stMetricLabel"] p {{
            white-space: normal !important;
            line-height: 1.25 !important;
        }}
        {mobile_css}
        </style>
        """
    )


def render_page_header(
    subtitle: str,
    badge_text: str,
    badge_icon: str = ":material/smart_toy:",
    badge_color: str = "violet",
) -> None:
    """Render a consistent SaaS subtitle + agent/module badge across all pages."""
    st.caption(subtitle)
    st.badge(badge_text, icon=badge_icon, color=badge_color)


def render_agent_card(
    title: str,
    description: str,
    agent_tag: str,
    status_pill: str,
    meta_tags: str,
    button_key: str,
    target_page: str,
    is_featured: bool = False,
) -> None:
    """Render a Talentry-inspired executive SaaS card (crisp white or featured dark navy)."""
    bg = "#0F172A" if is_featured else "#FFFFFF"
    border = "#0F172A" if is_featured else "#E2E8F0"
    title_col = "#FFFFFF" if is_featured else "#0F172A"
    desc_col = "#CBD5E1" if is_featured else "#475569"
    pill_bg = "#5B5BD6" if is_featured else "#F1F5F9"
    pill_col = "#FFFFFF" if is_featured else "#1E3A8A"
    status_bg = "rgba(16, 185, 129, 0.18)" if is_featured else "#ECFDF5"
    status_col = "#6EE7B7" if is_featured else "#047857"
    btn_bg = "#FFFFFF" if is_featured else "#0F172A"
    btn_txt = "#0F172A" if is_featured else "#FFFFFF"
    btn_hover = "#E2E8F0" if is_featured else "#1E293B"

    st.html(
        f"""
        <style>
        .st-key-{button_key} {{
            margin-top: -1rem !important;
        }}
        .st-key-{button_key} button {{
            background: {btn_bg} !important;
            color: {btn_txt} !important;
            border: 1px solid {border} !important;
            border-top: none !important;
            border-radius: 0 0 16px 16px !important;
            font-weight: 700 !important;
            padding: 0.48rem 1rem !important;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06) !important;
        }}
        .st-key-{button_key} button:hover {{
            background: {btn_hover} !important;
            color: {btn_txt} !important;
        }}
        </style>
        <div style="
            background: {bg};
            border: 1px solid {border};
            border-bottom: none;
            border-radius: 16px 16px 0 0;
            padding: 1rem 1.05rem 0.9rem 1.05rem;
            min-height: 126px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        ">
            <div>
                <div style="display:flex; justify-content:space-between; align-items:center; gap:6px; margin-bottom:8px;">
                    <span style="
                        font-size: 0.7rem;
                        font-weight: 700;
                        background: {pill_bg};
                        color: {pill_col};
                        padding: 3px 9px;
                        border-radius: 999px;
                    ">{agent_tag}</span>
                    <span style="
                        font-size: 0.7rem;
                        font-weight: 600;
                        background: {status_bg};
                        color: {status_col};
                        padding: 3px 9px;
                        border-radius: 999px;
                    ">{status_pill}</span>
                </div>
                <div style="font-size: 1.02rem; font-weight: 700; color: {title_col}; line-height: 1.25; margin-bottom: 4px;">
                    {title}
                </div>
                <div style="font-size: 0.81rem; color: {desc_col}; line-height: 1.35; margin-bottom: 8px;">
                    {description}
                </div>
            </div>
            <div style="font-size: 0.74rem; color: {desc_col}; opacity: 0.9;">
                {meta_tags}
            </div>
        </div>
        """
    )
    if st.button("Open Module →", key=button_key, width="stretch"):
        st.switch_page(target_page)


def render_mini_stat_tile(
    value: str,
    label: str,
    tint_bg: str,
    accent_color: str,
) -> None:
    """Render a clean pastel-tinted stat tile (matching the Sidekick 'Your Progress' tiles)."""
    st.html(
        f"""
        <div style="
            background: {tint_bg};
            border: 1px solid rgba(15, 23, 42, 0.06);
            border-radius: 12px;
            padding: 0.75rem 0.9rem;
            margin-bottom: 0.35rem;
        ">
            <div style="font-size: 1.45rem; font-weight: 700; color: {accent_color}; line-height: 1.1;">
                {value}
            </div>
            <div style="font-size: 0.82rem; font-weight: 600; color: #334155; margin-top: 3px;">
                {label}
            </div>
        </div>
        """
    )


def render_score_card(
    label: str,
    score: int | None,
    suffix: str = "/100",
    caption: str = "",
) -> None:
    """Render a consistent KPI scorecard with status badge and progress bar."""
    with st.container(border=True):
        if score is None:
            st.metric(label=label, value="Not Assessed")
            st.badge("Pending", color="gray")
            if caption:
                st.caption(caption)
            return

        val = int(score)
        if val >= 75:
            status_txt, status_col = "Strong", "green"
        elif val >= 55:
            status_txt, status_col = "Developing", "blue"
        else:
            status_txt, status_col = "Needs Work", "orange"

        st.metric(label=label, value=f"{val}{suffix}")
        st.progress(min(max(val, 0), 100) / 100)
        st.badge(status_txt, color=status_col)
        if caption:
            st.caption(caption)


def render_module_preview(
    agent_badge: str,
    subtitle: str,
    what_it_does: list[str],
    receives_from: str,
    passes_to: str,
) -> None:
    """Render a consistent SaaS preview card for module templates."""
    render_page_header(subtitle=subtitle, badge_text=agent_badge)
    with st.container(border=True):
        st.markdown("#### Module Overview")
        for bullet in what_it_does:
            st.markdown(f"- {bullet}")
    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.markdown("##### Context Received")
            st.write(receives_from)
    with col2:
        with st.container(border=True):
            st.markdown("##### Context Passed Forward")
            st.write(passes_to)
