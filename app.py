"""PlaceMate AI — Main Streamlit entry point.

Configures the page, initializes the local SQLite database automatically,
applies the SaaS design system, and defines the 9-page sidebar navigation.
"""

from pathlib import Path

import streamlit as st

from utils.ai_helper import get_api_key_status
from utils.db_helper import get_all_real_assessment_records, get_student_profile, init_db
from utils.readiness_engine import compute_readiness_snapshot
from utils.ui_helper import (
    VIEW_DESKTOP,
    VIEW_MOBILE,
    inject_saas_polish,
    is_mobile_view,
    render_mobile_phone_chrome,
)

PAGES_DIR = Path(__file__).resolve().parent / "app_pages"
LOGO_PATH = Path(__file__).resolve().parent / "assets" / "placemate_logo.svg"

st.set_page_config(
    page_title="PlaceMate AI — MBA Placement Prep",
    page_icon=":material/school:",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def initialize_database() -> bool:
    """Create SQLite tables and initial sample data once per server startup."""
    init_db()
    return True


initialize_database()
if "app_view_mode" not in st.session_state:
    st.session_state["app_view_mode"] = VIEW_DESKTOP
if "mobile_menu_open" not in st.session_state:
    st.session_state["mobile_menu_open"] = False


def _switch_to_mobile() -> None:
    st.session_state["app_view_mode"] = VIEW_MOBILE
    st.session_state["mobile_menu_open"] = False


def _switch_to_desktop() -> None:
    st.session_state["app_view_mode"] = VIEW_DESKTOP
    st.session_state["mobile_menu_open"] = False


def _toggle_mobile_menu() -> None:
    st.session_state["mobile_menu_open"] = not st.session_state.get("mobile_menu_open", False)

pages = {
    "Overview": [
        st.Page(
            PAGES_DIR / "dashboard.py",
            title="Dashboard",
            icon=":material/dashboard:",
            default=True,
            help="Placement readiness overview, KPIs, quick access, and recommended next actions.",
        ),
    ],
    "Agentic Prep Suite": [
        st.Page(
            PAGES_DIR / "resume_analyzer.py",
            title="Resume Analyzer",
            icon=":material/description:",
            help="Agent 1: Upload and analyze your MBA resume for ATS fit and impact.",
        ),
        st.Page(
            PAGES_DIR / "job_matcher.py",
            title="Job Matcher",
            icon=":material/work_outline:",
            help="Agent 2: Match your analyzed resume against target MBA job descriptions.",
        ),
        st.Page(
            PAGES_DIR / "mock_interview.py",
            title="AI Mock Interview",
            icon=":material/record_voice_over:",
            help="Agent 3: Practice HR, behavioral, and domain interviews tailored to your profile.",
        ),
        st.Page(
            PAGES_DIR / "answer_evaluator.py",
            title="Answer Evaluator",
            icon=":material/fact_check:",
            help="Agent 4: Get structured STAR and domain feedback on your interview answers.",
        ),
        st.Page(
            PAGES_DIR / "gd_preparation.py",
            title="GD Preparation",
            icon=":material/groups:",
            help="Agent 5: Practice Group Discussions with 4 AI panelists and an AI Moderator.",
        ),
    ],
    "Insights & Coaching": [
        st.Page(
            PAGES_DIR / "placement_readiness.py",
            title="Placement Readiness",
            icon=":material/analytics:",
            help="Consolidated readiness analytics across all five agents.",
        ),
        st.Page(
            PAGES_DIR / "career_coach.py",
            title="AI Career Coach",
            icon=":material/psychology:",
            help="Agent 6: Personalized placement mentor, 30-day roadmap, and strategy.",
        ),
        st.Page(
            PAGES_DIR / "settings.py",
            title="Settings",
            icon=":material/settings:",
            help="Manage your student profile and check your Gemini API key configuration.",
        ),
    ],
}

if LOGO_PATH.exists():
    st.logo(str(LOGO_PATH), size="large")

current_page = st.navigation(pages, position="sidebar")

with st.sidebar:
    try:
        profile = get_student_profile()
        records = get_all_real_assessment_records()
        snap = compute_readiness_snapshot(profile, records)
    except Exception:
        profile = {}
        snap = {"overall_score": None, "readiness_category": "Unavailable", "assessed_count": 0}
    api_status = get_api_key_status()

    if profile:
        full_name = profile.get("full_name", "MBA Candidate")
        initials = "".join(part[0].upper() for part in full_name.split()[:2]) or "MB"
        st.html(
            f"""
            <div style="
                display: flex;
                align-items: center;
                gap: 10px;
                background: #F8FAFC;
                border: 1px solid #E2E8F0;
                border-radius: 12px;
                padding: 8px 10px;
                margin-bottom: 8px;
            ">
                <div style="
                    width: 36px;
                    height: 36px;
                    border-radius: 50%;
                    background: linear-gradient(135deg, #5B5BD6 0%, #1E3A8A 100%);
                    color: #ffffff;
                    font-weight: 700;
                    font-size: 0.85rem;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    flex-shrink: 0;
                ">{initials}</div>
                <div style="overflow: hidden;">
                    <div style="font-weight: 700; font-size: 0.88rem; color: #0F172A; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                        {full_name}
                    </div>
                    <div style="font-size: 0.75rem; color: #475569;">
                        {profile.get('specialization', '')} • {profile.get('graduation_year', '')}
                    </div>
                </div>
            </div>
            """
        )

    st.caption("READINESS SNAPSHOT")
    if snap["overall_score"] is not None:
        st.markdown(f"**{snap['overall_score']}/100** ({snap['readiness_category']})")
        st.caption(f"{snap['assessed_count']} of 5 agents assessed")
    else:
        st.caption("0 of 5 agents assessed yet")

    st.caption("DISPLAY MODE")
    if not is_mobile_view():
        st.button(
            VIEW_MOBILE,
            key="enter_mobile_btn",
            on_click=_switch_to_mobile,
            width="stretch",
        )
    else:
        st.button(
            VIEW_DESKTOP,
            key="sidebar_exit_mobile_btn",
            on_click=_switch_to_desktop,
            width="stretch",
        )

    st.caption("AI ENGINE STATUS")
    if api_status["configured"]:
        st.badge("Gemini Key Ready", icon=":material/check_circle:", color="green")
    else:
        st.badge("API Key Not Set", icon=":material/key_off:", color="orange")

inject_saas_polish(is_mobile=is_mobile_view())

if is_mobile_view():
    render_mobile_phone_chrome()
    with st.container(key="mobile_nav_row"):
        nav_col, exit_col = st.columns(2)
        with nav_col:
            menu_icon = ":material/close:" if st.session_state["mobile_menu_open"] else ":material/menu:"
            st.button(
                "Menu",
                icon=menu_icon,
                key="mob_menu_toggle",
                type="primary" if st.session_state["mobile_menu_open"] else "secondary",
                on_click=_toggle_mobile_menu,
                width="stretch",
            )
        with exit_col:
            st.button(
                "Desktop",
                icon=":material/desktop_windows:",
                key="exit_mobile_btn",
                on_click=_switch_to_desktop,
                width="stretch",
            )

    if st.session_state["mobile_menu_open"]:
        with st.container(border=True):
            st.caption("PLACEMATE AI NAVIGATION")
            for section_name, section_pages in pages.items():
                st.caption(section_name.upper())
                for pg in section_pages:
                    is_curr = pg.title == current_page.title
                    if st.button(
                        pg.title,
                        key=f"mob_nav_{pg.title}",
                        icon=pg.icon,
                        type="primary" if is_curr else "secondary",
                        width="stretch",
                    ):
                        st.session_state["mobile_menu_open"] = False
                        st.switch_page(pg)

st.title(current_page.title, icon=current_page.icon)
current_page.run()
