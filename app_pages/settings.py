"""Settings & Profile Completion page — PlaceMate AI (Multi-User Cloud Edition)."""

from __future__ import annotations

import streamlit as st

from utils.ai_helper import get_api_key_status
from utils.db_helper import (
    MBA_SPECIALIZATIONS,
    get_student_profile,
    update_student_profile,
)
from utils.ui_helper import render_page_header

render_page_header(
    subtitle="Manage your MBA student profile, appearance theme, and Gemini API configuration.",
    badge_text="Profile & Configuration",
    badge_icon=":material/settings:",
)

auth_user = st.session_state.get("auth_user", {})
user_id = int(auth_user.get("id", 0))
is_first_setup = not bool(auth_user.get("profile_completed", False))

if is_first_setup:
    st.info(
        "Welcome to PlaceMate AI! Complete your academic and career profile below, then click **Save Profile** to go straight to your Dashboard.",
        icon=":material/person:",
        title="Step 1: Complete Your Student Profile",
    )

profile = get_student_profile(user_id=user_id)
api_status = get_api_key_status()

col_profile, col_right = st.columns([3, 2])

with col_profile:
    with st.container(border=True):
        st.markdown("#### Student Profile Setup" if is_first_setup else "#### Edit Student Profile")
        st.caption("Private Visitor Workspace • Personalizes all 6 AI agents.")
        with st.form("student_profile_form"):
            full_name = st.text_input("Full Name *", value=profile.get("full_name", ""), key="prof_full_name")
            college_name = st.text_input("Business School / College *", value=profile.get("college_name", ""), key="prof_college")

            current_spec = profile.get("specialization", MBA_SPECIALIZATIONS[0])
            spec_index = (
                MBA_SPECIALIZATIONS.index(current_spec)
                if current_spec in MBA_SPECIALIZATIONS
                else 0
            )
            specialization = st.selectbox(
                "MBA Specialization *",
                options=MBA_SPECIALIZATIONS,
                index=spec_index,
            )

            target_role = st.text_input("Target Placement Role *", value=profile.get("target_role", ""), key="prof_target_role")

            c1, c2 = st.columns(2)
            with c1:
                graduation_year = st.number_input(
                    "Graduation Year",
                    min_value=2024,
                    max_value=2032,
                    value=int(profile.get("graduation_year", 2027)),
                    step=1,
                )
            with c2:
                cgpa = st.number_input(
                    "Current CGPA (out of 10)",
                    min_value=0.0,
                    max_value=10.0,
                    value=float(profile.get("cgpa", 7.5)),
                    step=0.1,
                )

            bio = st.text_area(
                "Short Background / Career Goal",
                value=profile.get("bio", ""),
                height=100,
            )

            submitted = st.form_submit_button(
                "Save Profile",
                icon=":material/save:",
                type="primary",
                width="stretch",
            )
            if submitted:
                if not full_name.strip() or not college_name.strip() or not target_role.strip():
                    st.error("Please fill in Full Name, College, and Target Placement Role.")
                else:
                    update_student_profile(
                        full_name=full_name.strip(),
                        college_name=college_name.strip(),
                        specialization=specialization,
                        target_role=target_role.strip(),
                        graduation_year=int(graduation_year),
                        cgpa=float(cgpa),
                        bio=bio.strip(),
                        user_id=user_id,
                    )
                    st.session_state["auth_user"]["profile_completed"] = True
                    st.toast("Profile saved! Redirecting to Dashboard...", icon=":material/check_circle:")
                    st.switch_page("app_pages/dashboard.py")

with col_right:
    with st.container(border=True):
        st.markdown("#### Gemini API Key Status")
        if api_status["configured"]:
            st.success(str(api_status["message"]), icon=":material/verified_user:")
        else:
            st.warning(str(api_status["message"]), icon=":material/key:")

        st.markdown(
            """
            **How to configure securely:**
            - **Streamlit Community Cloud:** Open **App Settings → Secrets** and add:
              `GEMINI_API_KEY = "your_key_here"`
            - **Local Computer:** Open `.env` in your project folder and add:
              `GEMINI_API_KEY=your_key_here`

            *Your key is never hardcoded or displayed on screen.*
            """
        )
