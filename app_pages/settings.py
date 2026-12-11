"""Settings page — Student Profile & Gemini API Key status."""

import streamlit as st

from utils.ai_helper import get_api_key_status
from utils.db_helper import (
    MBA_SPECIALIZATIONS,
    get_student_profile,
    update_student_profile,
)
from utils.ui_helper import render_page_header

render_page_header(
    subtitle="Manage your MBA student profile and verify your local Gemini API configuration.",
    badge_text="Profile & Configuration",
    badge_icon=":material/settings:",
)

profile = get_student_profile()
api_status = get_api_key_status()

col_profile, col_api = st.columns([3, 2])

with col_profile:
    with st.container(border=True):
        st.markdown("#### Student Profile")
        st.caption("This profile personalizes every AI agent across PlaceMate AI.")
        with st.form("student_profile_form"):
            full_name = st.text_input("Full Name", value=profile.get("full_name", ""))
            college_name = st.text_input("Business School / College", value=profile.get("college_name", ""))

            current_spec = profile.get("specialization", MBA_SPECIALIZATIONS[0])
            spec_index = (
                MBA_SPECIALIZATIONS.index(current_spec)
                if current_spec in MBA_SPECIALIZATIONS
                else 0
            )
            specialization = st.selectbox(
                "MBA Specialization",
                options=MBA_SPECIALIZATIONS,
                index=spec_index,
            )

            target_role = st.text_input("Target Placement Role", value=profile.get("target_role", ""))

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
                    st.error("Please fill in your Name, College, and Target Role.")
                else:
                    update_student_profile(
                        full_name=full_name.strip(),
                        college_name=college_name.strip(),
                        specialization=specialization,
                        target_role=target_role.strip(),
                        graduation_year=int(graduation_year),
                        cgpa=float(cgpa),
                        bio=bio.strip(),
                    )
                    st.success("Profile saved to local SQLite database!", icon=":material/check_circle:")
                    st.rerun()

with col_api:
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
