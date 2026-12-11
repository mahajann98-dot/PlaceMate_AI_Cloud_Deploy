"""PlaceMate AI — Main Streamlit entry point (Multi-User Cloud Edition).

Handles student authentication (Sign In / Register), profile completion routing,
per-user Light/Dark theme persistence, Smartphone Simulator, and 9-page navigation.
"""

from pathlib import Path

import streamlit as st

from utils.ai_helper import get_api_key_status
from utils.auth_helper import authenticate_user, logout_user, register_user
from utils.db_helper import get_all_real_assessment_records, get_student_profile, init_db, update_user_theme
from utils.readiness_engine import compute_readiness_snapshot
from utils.ui_helper import (
    VIEW_DESKTOP,
    VIEW_MOBILE,
    inject_saas_polish,
    is_dark_mode,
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
    """Create SQLite tables once per server startup."""
    init_db()
    return True


DB_FILE_PATH = Path(__file__).resolve().parent / "placemate.db"
if not DB_FILE_PATH.exists():
    initialize_database.clear()
initialize_database()

if "app_view_mode" not in st.session_state:
    st.session_state["app_view_mode"] = VIEW_DESKTOP
if "mobile_menu_open" not in st.session_state:
    st.session_state["mobile_menu_open"] = False
if "theme_mode" not in st.session_state:
    st.session_state["theme_mode"] = "Light"


def _switch_to_mobile() -> None:
    st.session_state["app_view_mode"] = VIEW_MOBILE
    st.session_state["mobile_menu_open"] = False


def _switch_to_desktop() -> None:
    st.session_state["app_view_mode"] = VIEW_DESKTOP
    st.session_state["mobile_menu_open"] = False


def _toggle_mobile_menu() -> None:
    st.session_state["mobile_menu_open"] = not st.session_state.get("mobile_menu_open", False)


# ---- AUTHENTICATION GATE ----
auth_user = st.session_state.get("auth_user")

if not auth_user:
    inject_saas_polish(is_mobile=False, is_dark=False)
    _, mid_col, _ = st.columns([1, 1.8, 1])
    with mid_col:
        if LOGO_PATH.exists():
            st.image(str(LOGO_PATH), width=230)
        st.markdown("## Welcome to PlaceMate AI")
        st.caption(
            "Sign in or create your student account to access your private MBA placement workspace."
        )

        tab_login, tab_register, tab_forgot = st.tabs(
            ["Sign In", "Create Account", "Forgot Password"]
        )

        with tab_login:
            with st.form("login_form"):
                login_email = st.text_input("Email Address", placeholder="student@college.edu", key="login_email")
                login_pw = st.text_input("Password", type="password", key="login_pw")
                login_btn = st.form_submit_button(
                    "Sign In",
                    icon=":material/login:",
                    type="primary",
                    width="stretch",
                )
            if login_btn:
                ok, result = authenticate_user(login_email, login_pw)
                if ok and isinstance(result, dict):
                    st.session_state["auth_user"] = result
                    st.session_state["theme_mode"] = result.get("theme_mode", "Light")
                    st.rerun()
                else:
                    st.error(str(result), icon=":material/error:")

        with tab_register:
            with st.form("register_form"):
                reg_email = st.text_input("Email Address", placeholder="student@college.edu", key="reg_email")
                reg_pw = st.text_input("Password (min 8 characters)", type="password", key="reg_pw")
                reg_pw2 = st.text_input("Confirm Password", type="password", key="reg_pw2")
                reg_btn = st.form_submit_button(
                    "Create Account",
                    icon=":material/person_add:",
                    type="primary",
                    width="stretch",
                )
            if reg_btn:
                ok, result = register_user(reg_email, reg_pw, reg_pw2)
                if ok and isinstance(result, dict):
                    st.session_state["auth_user"] = result
                    st.session_state["theme_mode"] = "Light"
                    st.success("Account created! Redirecting to Profile Setup...", icon=":material/check_circle:")
                    st.rerun()
                else:
                    st.error(str(result), icon=":material/error:")

        with tab_forgot:
            st.info(
                "Automated password-reset emails require an SMTP service or external auth provider "
                "(such as Supabase Auth) configured in Streamlit Secrets. If you forgot your password on a "
                "new demo session, please create a new account or contact your administrator.",
                icon=":material/lock_reset:",
                title="Password Reset Notice",
            )
    st.stop()


# ---- AUTHENTICATED WORKSPACE ----
profile_completed = bool(auth_user.get("profile_completed", False))
if "theme_mode" not in st.session_state:
    st.session_state["theme_mode"] = auth_user.get("theme_mode", "Light")

pages = {
    "Overview": [
        st.Page(
            PAGES_DIR / "dashboard.py",
            title="Dashboard",
            icon=":material/dashboard:",
            default=profile_completed,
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
            default=not profile_completed,
            help="Complete your student profile, switch Light/Dark mode, and check API status.",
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

    display_name = profile.get("full_name") or auth_user.get("email", "Student")
    initials = "".join(part[0].upper() for part in display_name.split()[:2]) or "MB"
    sub_line = (
        f"{profile.get('specialization', '')} • {profile.get('graduation_year', '')}"
        if profile
        else auth_user.get("email", "")
    )
    st.html(
        f"""
        <div style="
            display: flex;
            align-items: center;
            gap: 10px;
            background: {'#1E293B' if is_dark_mode() else '#F8FAFC'};
            border: 1px solid {'#334155' if is_dark_mode() else '#E2E8F0'};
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
                <div style="font-weight: 700; font-size: 0.88rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                    {display_name}
                </div>
                <div style="font-size: 0.74rem; opacity: 0.8;">
                    {sub_line}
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
        st.button(VIEW_MOBILE, key="enter_mobile_btn", on_click=_switch_to_mobile, width="stretch")
    else:
        st.button(VIEW_DESKTOP, key="sidebar_exit_mobile_btn", on_click=_switch_to_desktop, width="stretch")

    st.caption("AI ENGINE STATUS")
    if api_status["configured"]:
        st.badge("Gemini Key Ready", icon=":material/check_circle:", color="green")
    else:
        st.badge("API Key Not Set", icon=":material/key_off:", color="orange")

    st.divider()
    st.button("Sign Out", icon=":material/logout:", key="sidebar_logout_btn", on_click=logout_user, width="stretch")


def _toggle_theme_mode() -> None:
    """Toggle between Light and Dark Mode and persist to the user's account."""
    new_mode = "Light" if is_dark_mode() else "Dark"
    st.session_state["theme_mode"] = new_mode
    if st.session_state.get("auth_user"):
        st.session_state["auth_user"]["theme_mode"] = new_mode
    uid = int((st.session_state.get("auth_user") or {}).get("id") or 0)
    if uid > 0:
        update_user_theme(uid, new_mode)


inject_saas_polish(is_mobile=is_mobile_view(), is_dark=is_dark_mode())

if is_mobile_view():
    render_mobile_phone_chrome(is_dark=is_dark_mode())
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
            st.divider()
            st.button("Sign Out", icon=":material/logout:", key="mob_logout_btn", on_click=logout_user, width="stretch")

with st.container(key="top_header_bar"):
    col_ratios = [2.2, 1.15] if is_mobile_view() else [5.2, 1.05]
    title_col, theme_col = st.columns(col_ratios, vertical_alignment="center")
    with title_col:
        st.title(current_page.title, icon=current_page.icon)
    with theme_col:
        theme_btn_label = "🌙 Dark" if is_dark_mode() else "☀️ Light"
        theme_btn_help = "Switch to Light Mode" if is_dark_mode() else "Switch to Dark Mode"
        st.button(
            theme_btn_label,
            key="top_theme_toggle_btn",
            on_click=_toggle_theme_mode,
            help=theme_btn_help,
            type="secondary",
        )
current_page.run()
