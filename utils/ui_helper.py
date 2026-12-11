"""Shared SaaS UI helper components and Smartphone Simulator for PlaceMate AI."""

from __future__ import annotations

import streamlit as st

VIEW_DESKTOP = "🖥️ Desktop View"
VIEW_MOBILE = "📱 Mobile View"


def is_mobile_view() -> bool:
    """Return True when Mobile View is active in durable session state."""
    return st.session_state.get("app_view_mode") == VIEW_MOBILE


def is_dark_mode() -> bool:
    """Return True when the user's saved theme preference is Dark."""
    return st.session_state.get("theme_mode", "Light") == "Dark"


def render_mobile_phone_chrome(is_dark: bool = False) -> None:
    """Render the sleek Dynamic Island bar inside the top of the smartphone screen."""
    bar_bg = "#0B1120" if is_dark else "#ffffff"
    st.html(
        f"""
        <div style="
            position: sticky;
            top: 0;
            z-index: 40;
            background: {bar_bg};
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


def inject_saas_polish(is_mobile: bool = False, is_dark: bool = False) -> None:
    """Apply centralized Light/Dark SaaS theme variables and 78.0mm x 163.4mm Smartphone Simulator."""
    theme_vars = (
        """
        :root {
            --pm-bg: #0B1120;
            --pm-sidebar: #111827;
            --pm-surface: #172033;
            --pm-surface-alt: #0F172A;
            --pm-input-bg: #1E293B;
            --pm-text: #F8FAFC;
            --pm-secondary-text: #CBD5E1;
            --pm-muted: #94A3B8;
            --pm-border: #334155;
            --pm-input-border: #475569;
            --pm-accent: #6366F1;
            --pm-accent-hover: #818CF8;
            --pm-disabled-bg: #1E293B;
            --pm-sidebar-active-bg: #1E1B4B;
            --pm-sidebar-active-text: #C7D2FE;
            --pm-info-bg: #172554;
            --pm-info-border: #3B82F6;
            --pm-info-text: #EFF6FF;
            --pm-warn-bg: #451A03;
            --pm-warn-border: #D97706;
            --pm-warn-text: #FEF3C7;
            --pm-success-bg: #052E16;
            --pm-success-border: #10B981;
            --pm-success-text: #ECFDF5;
            --pm-error-bg: #450A0A;
            --pm-error-border: #EF4444;
            --pm-error-text: #FEE2E2;
            --pm-chart-text: #E2E8F0;
            --pm-backdrop: linear-gradient(180deg, #020617 0%, #0F172A 100%);
        }
        """
        if is_dark
        else """
        :root {
            --pm-bg: #F8FAFC;
            --pm-sidebar: #FFFFFF;
            --pm-surface: #FFFFFF;
            --pm-surface-alt: #F1F5F9;
            --pm-input-bg: #FFFFFF;
            --pm-text: #0F172A;
            --pm-secondary-text: #334155;
            --pm-muted: #64748B;
            --pm-border: #E2E8F0;
            --pm-input-border: #CBD5E1;
            --pm-accent: #4F46E5;
            --pm-accent-hover: #4338CA;
            --pm-disabled-bg: #F1F5F9;
            --pm-sidebar-active-bg: #EEF2FF;
            --pm-sidebar-active-text: #3730A3;
            --pm-info-bg: #EFF6FF;
            --pm-info-border: #93C5FD;
            --pm-info-text: #1E3A8A;
            --pm-warn-bg: #FFFBEB;
            --pm-warn-border: #FCD34D;
            --pm-warn-text: #92400E;
            --pm-success-bg: #ECFDF5;
            --pm-success-border: #6EE7B7;
            --pm-success-text: #065F46;
            --pm-error-bg: #FEF2F2;
            --pm-error-border: #FCA5A5;
            --pm-error-text: #991B1B;
            --pm-chart-text: #334155;
            --pm-backdrop: linear-gradient(180deg, #fafaf9 0%, #f1f5f9 100%);
        }
        """
    )

    phone_bg = "#0B1120" if is_dark else "#FFFFFF"
    phone_border = "#334155" if is_dark else "#111827"

    mobile_css = ""
    if is_mobile:
        mobile_css = f"""
        /* Hide desktop sidebar & chrome in Mobile Simulator mode */
        section[data-testid="stSidebar"],
        button[data-testid="stSidebarCollapsedControl"],
        div[data-testid="collapsedControl"],
        header[data-testid="stHeader"] {{
            display: none !important;
        }}
        section.stMain, div[data-testid="stAppViewContainer"] {{
            background: var(--pm-backdrop) !important;
        }}
        /* Exact Physical Smartphone Dimensions: 78.0 mm (3.07 in) x 163.4 mm (6.43 in) */
        div[data-testid="stMainBlockContainer"],
        section.stMain .block-container {{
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
            background-color: {phone_bg} !important;
            border: 9px solid {phone_border} !important;
            border-radius: 38px !important;
            box-shadow: 0 28px 65px rgba(15, 23, 42, 0.28), 0 0 0 2px #475569 !important;
        }}
        @media (max-width: 520px) {{
            div[data-testid="stMainBlockContainer"],
            section.stMain .block-container {{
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
            }}
        }}
        div[data-testid="stHorizontalBlock"] {{
            flex-direction: column !important;
            gap: 0.6rem !important;
        }}
        div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {{
            width: 100% !important;
            min-width: 100% !important;
            flex: 1 1 100% !important;
        }}
        .st-key-mobile_nav_row div[data-testid="stHorizontalBlock"],
        .st-key-top_header_bar div[data-testid="stHorizontalBlock"] {{
            flex-direction: row !important;
            gap: 0.45rem !important;
        }}
        .st-key-mobile_nav_row div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"],
        .st-key-top_header_bar div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {{
            width: auto !important;
            min-width: 0 !important;
            flex: 1 1 0% !important;
        }}
        .stButton > button, .stDownloadButton > button {{
            width: 100% !important;
            height: auto !important;
            min-height: 2.35rem !important;
            white-space: normal !important;
            word-break: break-word !important;
            line-height: 1.35 !important;
            padding: 0.45rem 0.7rem !important;
        }}
        .st-key-top_theme_toggle_btn button {{
            width: auto !important;
            min-height: 2rem !important;
            padding: 0.3rem 0.7rem !important;
        }}
        .stButton > button p, .stDownloadButton > button p {{
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: unset !important;
        }}
        div[data-baseweb="tab-list"] {{
            flex-wrap: wrap !important;
            gap: 0.2rem 0.65rem !important;
        }}
        div[data-baseweb="tab-list"] button[role="tab"] {{
            font-size: 0.85rem !important;
            padding: 0.35rem 0.25rem !important;
        }}
        div[data-testid="stSegmentedControl"] > div {{
            flex-wrap: wrap !important;
        }}
        div[data-testid="stExpander"] summary p,
        div[data-testid="stAlert"] p {{
            white-space: normal !important;
            word-break: break-word !important;
            font-size: 0.92rem !important;
        }}
        div[data-testid="stMetricValue"] {{
            font-size: 1.45rem !important;
        }}
        h1 {{ font-size: 1.4rem !important; line-height: 1.25 !important; }}
        h2, h3 {{ font-size: 1.12rem !important; }}
        h4, h5 {{ font-size: 0.98rem !important; }}
        p, li, label {{ font-size: 0.88rem !important; }}
        div[data-testid="stPlotlyChart"],
        div[data-testid="stFileUploader"] {{
            max-width: 100% !important;
            overflow-x: hidden !important;
        }}
        table {{
            display: block !important;
            max-width: 100% !important;
            overflow-x: auto !important;
            -webkit-overflow-scrolling: touch;
        }}
        """

    st.html(
        f"""
        <style>
        {theme_vars}

        /* Global App Surface & Typography */
        html, body, .stApp, div[data-testid="stAppViewContainer"], section.stMain, header[data-testid="stHeader"] {{
            background-color: var(--pm-bg) !important;
            color: var(--pm-text) !important;
        }}
        h1, h2, h3, h4, h5, h6, p, li, label,
        div[data-testid="stMarkdownContainer"] p,
        div[data-testid="stMarkdownContainer"] li,
        div[data-testid="stMarkdownContainer"] strong,
        div[data-testid="stMetricValue"],
        div[data-testid="stMetricLabel"] p,
        div[data-testid="stExpander"] summary p,
        div[data-testid="stExpander"] summary svg {{
            color: var(--pm-text) !important;
        }}
        div[data-testid="stCaptionContainer"] p, small {{
            color: var(--pm-muted) !important;
        }}

        /* Sidebar Navigation & Snapshot */
        section[data-testid="stSidebar"], section[data-testid="stSidebar"] > div {{
            background-color: var(--pm-sidebar) !important;
            border-right: 1px solid var(--pm-border) !important;
            color: var(--pm-text) !important;
        }}
        section[data-testid="stSidebar"] a,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] span:not(.stMarkdownBadge):not(.stMarkdownBadge *),
        section[data-testid="stSidebar"] svg {{
            color: var(--pm-text) !important;
            fill: currentColor;
        }}
        {"div[data-testid='stSidebarHeader'] img, img[data-testid='stLogo'] { filter: invert(0.92) hue-rotate(180deg) brightness(1.15); }" if is_dark else ""}
        {"div[data-testid='stMarkdownContainer'] a { color: #93C5FD !important; }" if is_dark else ""}
        /* Badges & Tooltips */
        {"""
        .stMarkdownBadge, [data-testid="stBadge"], span[data-testid="stBadge"] {
            background-color: var(--pm-surface) !important;
            border: 1px solid var(--pm-border) !important;
            color: var(--pm-text) !important;
        }
        .stMarkdownBadge *, [data-testid="stBadge"] *, span[data-testid="stBadge"] * {
            color: var(--pm-text) !important;
        }
        """ if is_dark else ""}
        div[data-testid="stTooltipContent"],
        div[data-baseweb="tooltip"],
        div[data-baseweb="tooltip"] > div,
        div[role="tooltip"],
        div[role="tooltip"] > div {{
            background-color: var(--pm-surface) !important;
            color: var(--pm-text) !important;
            border-color: var(--pm-border) !important;
        }}
        div[data-testid="stTooltipContent"] *,
        div[data-baseweb="tooltip"] *,
        div[role="tooltip"] * {{
            color: var(--pm-text) !important;
        }}
        .stTooltipIcon svg,
        button[aria-label^="Help"] svg,
        div[data-testid="stSelectbox"] .stTooltipIcon svg {{
            color: var(--pm-secondary-text) !important;
            stroke: var(--pm-secondary-text) !important;
            fill: none !important;
        }}
        section[data-testid="stSidebar"] a[aria-current="page"],
        div[data-testid="stSidebarNav"] a[aria-current="page"] {{
            background-color: var(--pm-sidebar-active-bg) !important;
            border-radius: 8px !important;
        }}
        section[data-testid="stSidebar"] a[aria-current="page"] span,
        div[data-testid="stSidebarNav"] a[aria-current="page"] span {{
            color: var(--pm-sidebar-active-text) !important;
            font-weight: 700 !important;
        }}

        /* Crisp SaaS Cards & Expanders */
        div[data-testid="stVerticalBlockBorderWrapper"],
        div[data-testid="stExpander"] {{
            background-color: var(--pm-surface) !important;
            border-radius: 14px !important;
            border-color: var(--pm-border) !important;
            color: var(--pm-text) !important;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.05);
            transition: box-shadow 0.2s ease, transform 0.2s ease;
        }}
        div[data-testid="stVerticalBlockBorderWrapper"]:hover {{
            box-shadow: 0 8px 22px rgba(30, 58, 138, 0.10);
        }}

        /* Compact Top-Right Theme Button */
        .st-key-top_theme_toggle_btn {{
            display: flex;
            justify-content: flex-end;
        }}
        .st-key-top_theme_toggle_btn button {{
            width: auto !important;
            min-width: 96px !important;
            padding: 0.35rem 0.9rem !important;
            border-radius: 999px !important;
            font-size: 0.84rem !important;
            font-weight: 600 !important;
            background-color: var(--pm-surface) !important;
            color: var(--pm-text) !important;
            border: 1px solid var(--pm-border) !important;
            box-shadow: 0 1px 4px rgba(15, 23, 42, 0.08) !important;
        }}
        .st-key-top_theme_toggle_btn button:hover {{
            border-color: var(--pm-accent) !important;
            color: var(--pm-accent) !important;
        }}

        /* Inputs, Textareas, Selectboxes (BaseWeb + React-Aria ComboBox) & Opened Dropdown Menus */
        input, textarea, select,
        div[data-baseweb="input"] > div,
        div[data-baseweb="textarea"] > div,
        div[data-baseweb="select"] > div,
        div[data-testid="stSelectbox"] div[role="group"],
        div.react-aria-ComboBox div[role="group"] {{
            background-color: var(--pm-input-bg) !important;
            color: var(--pm-text) !important;
            -webkit-text-fill-color: var(--pm-text) !important;
            caret-color: var(--pm-text) !important;
            border-color: var(--pm-input-border) !important;
        }}
        div[data-baseweb="select"] div,
        div[data-testid="stSelectbox"] button[aria-label="Open"],
        div.react-aria-ComboBox button {{
            background-color: transparent !important;
            border: none !important;
            color: var(--pm-text) !important;
        }}
        div[data-testid="stSelectbox"] div[role="group"] svg,
        div.react-aria-ComboBox div[role="group"] svg {{
            color: var(--pm-text) !important;
            fill: var(--pm-text) !important;
        }}
        div[data-baseweb="popover"],
        div[data-baseweb="popover"] > div,
        div[data-baseweb="menu"],
        div[data-testid="stSelectboxVirtualDropdown"],
        div[role="listbox"],
        ul[role="listbox"],
        div[role="option"],
        li[role="option"] {{
            background-color: var(--pm-surface) !important;
            color: var(--pm-text) !important;
            border-color: var(--pm-border) !important;
        }}
        div[role="option"]:hover,
        div[role="option"][aria-selected="true"],
        li[role="option"]:hover,
        li[role="option"][aria-selected="true"] {{
            background-color: var(--pm-surface-alt) !important;
            color: var(--pm-text) !important;
        }}
        input::placeholder, textarea::placeholder {{
            color: var(--pm-muted) !important;
            -webkit-text-fill-color: var(--pm-muted) !important;
            opacity: 1 !important;
        }}
        button[data-testid="stNumberInputStepDown"],
        button[data-testid="stNumberInputStepUp"] {{
            background-color: var(--pm-surface) !important;
            color: var(--pm-text) !important;
            border-color: var(--pm-input-border) !important;
        }}

        /* File Uploader (Dropzone, Instructions, Nested Upload Button & File Chips) */
        div[data-testid="stFileUploader"] section,
        section[data-testid="stFileUploaderDropzone"],
        div[data-testid="stFileUploaderDropzone"] {{
            background-color: var(--pm-input-bg) !important;
            border: 1px dashed var(--pm-input-border) !important;
            color: var(--pm-text) !important;
            border-radius: 12px !important;
        }}
        div[data-testid="stFileUploaderDropzoneInstructions"],
        div[data-testid="stFileUploaderDropzoneInstructions"] span,
        div[data-testid="stFileUploaderDropzoneInstructions"] small,
        div[data-testid="stFileUploaderDropzone"] small {{
            color: var(--pm-secondary-text) !important;
        }}
        section[data-testid="stFileUploaderDropzone"] button,
        section[data-testid="stFileUploaderDropzone"] button[data-testid="stBaseButton-secondary"],
        div[data-testid="stFileUploaderDropzone"] button {{
            background-color: var(--pm-surface) !important;
            color: var(--pm-text) !important;
            border: 1px solid var(--pm-input-border) !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
        }}
        section[data-testid="stFileUploaderDropzone"] button p,
        section[data-testid="stFileUploaderDropzone"] button span,
        section[data-testid="stFileUploaderDropzone"] button svg {{
            color: var(--pm-text) !important;
            fill: currentColor !important;
        }}
        section[data-testid="stFileUploaderDropzone"] button:hover,
        section[data-testid="stFileUploaderDropzone"] button:focus-visible {{
            background-color: var(--pm-surface-alt) !important;
            border-color: var(--pm-accent) !important;
            color: var(--pm-text) !important;
            outline: 2px solid var(--pm-accent) !important;
            outline-offset: 1px !important;
        }}
        section[data-testid="stFileUploaderDropzone"] button:disabled {{
            background-color: var(--pm-disabled-bg) !important;
            color: var(--pm-muted) !important;
            opacity: 0.6 !important;
        }}
        div[data-testid="stFileUploaderFile"],
        div[data-testid="stFileUploaderFileName"] {{
            color: var(--pm-text) !important;
        }}
        div[data-testid="stFileUploaderDeleteBtn"] button {{
            background-color: transparent !important;
            color: var(--pm-muted) !important;
            border: none !important;
        }}

        /* Segmented Control (Streamlit 1.57 ButtonGroup + React-Aria RadioGroup) */
        div[data-testid="stButtonGroup"],
        div[data-testid="stSegmentedControl"] {{
            background-color: var(--pm-surface-alt) !important;
            border: 1px solid var(--pm-border) !important;
            border-radius: 10px !important;
            padding: 3px !important;
        }}
        div[data-testid="stButtonGroup"] button[data-variant="segmented_control"],
        div[data-testid="stSegmentedControl"] button {{
            background-color: var(--pm-surface) !important;
            color: var(--pm-secondary-text) !important;
            border: 1px solid var(--pm-border) !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease;
        }}
        div[data-testid="stButtonGroup"] button[data-variant="segmented_control"] p,
        div[data-testid="stButtonGroup"] button[data-variant="segmented_control"] span,
        div[data-testid="stButtonGroup"] button[data-variant="segmented_control"] svg,
        div[data-testid="stSegmentedControl"] button * {{
            color: inherit !important;
            fill: currentColor !important;
        }}
        div[data-testid="stButtonGroup"] button[data-variant="segmented_control"]:hover,
        div[data-testid="stButtonGroup"] button[data-variant="segmented_control"]:focus-visible,
        div[data-testid="stSegmentedControl"] button:hover {{
            background-color: var(--pm-surface-alt) !important;
            border-color: var(--pm-accent) !important;
            color: var(--pm-text) !important;
        }}
        div[data-testid="stButtonGroup"] button[data-variant="segmented_control"][aria-checked="true"],
        div[data-testid="stButtonGroup"] button[data-variant="segmented_control"][data-selected="true"],
        div[data-testid="stSegmentedControl"] button[aria-checked="true"],
        div[data-testid="stSegmentedControl"] button[aria-pressed="true"] {{
            background-color: var(--pm-accent) !important;
            color: #FFFFFF !important;
            border-color: var(--pm-accent) !important;
        }}

        /* Buttons (Primary, Secondary, Form Submit, Download, Popover, Disabled) */
        .stButton > button,
        .stDownloadButton > button,
        .stFormSubmitButton > button,
        div[data-testid="stPopover"] > button,
        button[data-testid="stBaseButton-secondary"] {{
            background-color: var(--pm-surface) !important;
            color: var(--pm-text) !important;
            border: 1px solid var(--pm-input-border) !important;
            font-weight: 600;
            border-radius: 10px !important;
            transition: transform 0.14s ease, box-shadow 0.16s ease, border-color 0.16s ease;
        }}
        .stButton > button p,
        .stDownloadButton > button p,
        .stFormSubmitButton > button p,
        .stButton > button span,
        .stDownloadButton > button span,
        div[data-testid="stPopover"] > button * {{
            color: inherit !important;
        }}
        .stButton > button[kind="primary"],
        .stFormSubmitButton > button[kind="primary"],
        button[data-testid="stBaseButton-primary"] {{
            background-color: var(--pm-accent) !important;
            color: #FFFFFF !important;
            border-color: var(--pm-accent) !important;
        }}
        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button[kind="primary"]:hover,
        button[data-testid="stBaseButton-primary"]:hover {{
            background-color: var(--pm-accent-hover) !important;
            border-color: var(--pm-accent-hover) !important;
        }}
        .stButton > button:hover,
        .stDownloadButton > button:hover,
        .stFormSubmitButton > button:hover,
        div[data-testid="stPopover"] > button:hover {{
            transform: translateY(-1px);
            border-color: var(--pm-accent) !important;
            box-shadow: 0 4px 12px rgba(99, 102, 241, 0.18);
        }}
        .stButton > button:focus-visible,
        .stDownloadButton > button:focus-visible,
        .stFormSubmitButton > button:focus-visible {{
            outline: 2px solid var(--pm-accent) !important;
            outline-offset: 2px !important;
        }}
        .stButton > button:disabled,
        .stDownloadButton > button:disabled,
        .stFormSubmitButton > button:disabled {{
            opacity: 0.58 !important;
            cursor: not-allowed !important;
            transform: none !important;
            box-shadow: none !important;
        }}

        /* Radio, Checkbox, Toggle, Slider, MultiSelect, Date/Time, Popover Body, DataFrame, Chat Input, Status & Progress */
        div[data-testid="stRadio"] label,
        div[data-testid="stCheckbox"] label,
        div[data-testid="stToggle"] label {{
            color: var(--pm-text) !important;
        }}
        div[data-testid="stSlider"] div[data-testid="stTickBarMin"],
        div[data-testid="stSlider"] div[data-testid="stTickBarMax"],
        div[data-testid="stSlider"] div[data-testid="stThumbValue"] {{
            color: var(--pm-text) !important;
        }}
        div[data-testid="stMultiSelect"] span[data-baseweb="tag"] {{
            background-color: var(--pm-accent) !important;
            color: #FFFFFF !important;
        }}
        div[data-testid="stPopoverBody"] {{
            background-color: var(--pm-surface) !important;
            color: var(--pm-text) !important;
            border: 1px solid var(--pm-border) !important;
        }}
        div[data-testid="stChatInput"],
        div[data-testid="stChatInput"] > div {{
            background-color: var(--pm-input-bg) !important;
            border-color: var(--pm-input-border) !important;
            color: var(--pm-text) !important;
        }}
        div[data-testid="stChatInput"] textarea {{
            color: var(--pm-text) !important;
            -webkit-text-fill-color: var(--pm-text) !important;
        }}
        div[data-testid="stChatInput"] button {{
            background-color: var(--pm-accent) !important;
            color: #FFFFFF !important;
        }}
        div[data-testid="stStatusWidget"] {{
            background-color: var(--pm-surface) !important;
            border-color: var(--pm-border) !important;
            color: var(--pm-text) !important;
        }}
        div[data-testid="stDataFrame"],
        div[data-testid="stDataEditor"] {{
            border: 1px solid var(--pm-border) !important;
            border-radius: 10px !important;
        }}
        div[data-testid="stProgress"] div[data-testid="stProgressBarTrack"] {{
            background-color: var(--pm-border) !important;
        }}
        div[data-testid="stProgress"] div[data-testid="stProgressBarTrack"] > div {{
            background-color: var(--pm-accent) !important;
        }}

        /* Alerts & Banners (Info, Warning, Success, Error) */
        div[data-testid="stAlert"],
        div[data-testid="stAlert"] > div,
        div[data-testid="stAlert"] div[role="alert"] {{
            background-color: var(--pm-surface) !important;
            border-color: var(--pm-border) !important;
            color: var(--pm-text) !important;
        }}
        div[data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) > div {{
            background-color: var(--pm-info-bg) !important;
            border: 1px solid var(--pm-info-border) !important;
        }}
        div[data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) p,
        div[data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) strong,
        div[data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) span,
        div[data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) svg {{
            color: var(--pm-info-text) !important;
        }}
        div[data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) > div {{
            background-color: var(--pm-warn-bg) !important;
            border: 1px solid var(--pm-warn-border) !important;
        }}
        div[data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) p,
        div[data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) strong,
        div[data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) span,
        div[data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) svg {{
            color: var(--pm-warn-text) !important;
        }}
        div[data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) > div {{
            background-color: var(--pm-success-bg) !important;
            border: 1px solid var(--pm-success-border) !important;
        }}
        div[data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) p,
        div[data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) strong,
        div[data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) span,
        div[data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) svg {{
            color: var(--pm-success-text) !important;
        }}
        div[data-testid="stAlert"]:has([data-testid="stAlertContentError"]) > div {{
            background-color: var(--pm-error-bg) !important;
            border: 1px solid var(--pm-error-border) !important;
        }}
        div[data-testid="stAlert"]:has([data-testid="stAlertContentError"]) p,
        div[data-testid="stAlert"]:has([data-testid="stAlertContentError"]) strong,
        div[data-testid="stAlert"]:has([data-testid="stAlertContentError"]) span,
        div[data-testid="stAlert"]:has([data-testid="stAlertContentError"]) svg {{
            color: var(--pm-error-text) !important;
        }}

        /* Chat Messages, Code, Tables, Tabs, Metrics, Charts */
        div[data-testid="stChatMessage"] {{
            background-color: var(--pm-surface) !important;
            border: 1px solid var(--pm-border) !important;
            color: var(--pm-text) !important;
        }}
        code {{
            background-color: var(--pm-surface-alt) !important;
            color: var(--pm-accent) !important;
        }}
        table, th, td {{
            background-color: var(--pm-surface) !important;
            color: var(--pm-text) !important;
            border-color: var(--pm-border) !important;
        }}
        div[data-baseweb="tab-list"] button[role="tab"] {{
            color: var(--pm-muted) !important;
        }}
        div[data-baseweb="tab-list"] button[aria-selected="true"] {{
            color: var(--pm-accent) !important;
        }}
        div[data-testid="stMetricLabel"] p {{
            white-space: normal !important;
            line-height: 1.25 !important;
        }}
        .js-plotly-plot .xtick text,
        .js-plotly-plot .ytick text,
        .js-plotly-plot .ytitle,
        .js-plotly-plot .xtitle,
        .js-plotly-plot .gtitle,
        .js-plotly-plot .legendtext {{
            fill: var(--pm-chart-text) !important;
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
    """Render a Talentry-inspired executive SaaS card (crisp white/dark or featured navy)."""
    dark = is_dark_mode()
    if is_featured:
        bg, border = "#312E81" if dark else "#0F172A", "#4F46E5" if dark else "#0F172A"
        title_col, desc_col = "#FFFFFF", "#E2E8F0"
        pill_bg, pill_col = "#5B5BD6", "#FFFFFF"
        status_bg, status_col = "rgba(16, 185, 129, 0.22)", "#6EE7B7"
        btn_bg, btn_txt, btn_hover = "#FFFFFF", "#0F172A", "#E2E8F0"
    elif dark:
        bg, border = "#172033", "#334155"
        title_col, desc_col = "#F8FAFC", "#CBD5E1"
        pill_bg, pill_col = "#312E81", "#C7D2FE"
        status_bg, status_col = "rgba(16, 185, 129, 0.18)", "#6EE7B7"
        btn_bg, btn_txt, btn_hover = "#172033", "#F8FAFC", "#1E293B"
    else:
        bg, border = "#FFFFFF", "#E2E8F0"
        title_col, desc_col = "#0F172A", "#475569"
        pill_bg, pill_col = "#F1F5F9", "#1E3A8A"
        status_bg, status_col = "#ECFDF5", "#047857"
        btn_bg, btn_txt, btn_hover = "#FFFFFF", "#0F172A", "#F8FAFC"

    st.html(
        f"""
        <style>
        .st-key-{button_key} {{
            margin-top: -1rem !important;
        }}
        div.st-key-{button_key} button {{
            background-color: {btn_bg} !important;
            color: {btn_txt} !important;
            border: 1px solid {border} !important;
            border-radius: 0 0 16px 16px !important;
            font-weight: 700 !important;
            padding: 0.48rem 1rem !important;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06) !important;
        }}
        div.st-key-{button_key} button:hover {{
            background-color: {btn_hover} !important;
            color: {btn_txt} !important;
            border-color: var(--pm-accent) !important;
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
                <div style="display:flex; justify-content:space-between; align-items:center; gap:4px; margin-bottom:8px; flex-wrap:nowrap;">
                    <span style="
                        font-size: 0.68rem;
                        font-weight: 700;
                        white-space: nowrap;
                        background: {pill_bg};
                        color: {pill_col};
                        padding: 2px 7px;
                        border-radius: 999px;
                    ">{agent_tag}</span>
                    <span style="
                        font-size: 0.68rem;
                        font-weight: 600;
                        white-space: nowrap;
                        background: {status_bg};
                        color: {status_col};
                        padding: 2px 7px;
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
    """Render a clean pastel-tinted stat tile (adapts cleanly in Dark Mode)."""
    dark = is_dark_mode()
    bg_style = "#0F172A" if dark else tint_bg
    border_col = "#334155" if dark else "rgba(15, 23, 42, 0.06)"
    val_col = "#A5B4FC" if dark else accent_color
    lbl_col = "#CBD5E1" if dark else "#334155"
    st.html(
        f"""
        <div style="
            background: {bg_style};
            border: 1px solid {border_col};
            border-radius: 12px;
            padding: 0.75rem 0.9rem;
            margin-bottom: 0.35rem;
        ">
            <div style="font-size: 1.45rem; font-weight: 700; color: {val_col}; line-height: 1.1;">
                {value}
            </div>
            <div style="font-size: 0.82rem; font-weight: 600; color: {lbl_col}; margin-top: 3px;">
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
