"""Agent 2 — AI Job Description Matcher page for PlaceMate AI."""

from __future__ import annotations

import json
from typing import Any

import streamlit as st

from utils.ai_helper import GeminiConfigError, get_api_key_status
from utils.db_helper import (
    MBA_SPECIALIZATIONS,
    get_job_matches,
    get_resume_analyses,
    get_student_profile,
    save_job_match,
)
from utils.job_matcher_agent import match_resume_to_jd
from utils.ui_helper import render_page_header


def _render_candidate_snapshot(resume_record: dict[str, Any]) -> None:
    """Display extracted education, experience, and skills from an Agent 1 record."""
    raw = resume_record.get("raw_summary", "")
    parsed: dict[str, Any] = {}
    if raw:
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = {}

    info = parsed.get("candidate_info", {})
    with st.container(border=True):
        st.markdown("##### Selected Candidate Context (from Agent 1)")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f"**Candidate:** {info.get('candidate_name', 'Not Found')}")
            st.markdown(f"**Education:** {info.get('education', 'Not Found')}")
            st.markdown(f"**Experience:** {info.get('work_experience', 'Not Found')}")
        with c2:
            tech = ", ".join(info.get("technical_skills", ["Not Found"]))
            mgmt = ", ".join(info.get("management_skills", ["Not Found"]))
            st.markdown(f"**Technical Skills:** {tech}")
            st.markdown(f"**Management Skills:** {mgmt}")
            st.markdown(f"**Agent 1 Score:** {resume_record.get('ats_score', 0)}/100 ({resume_record.get('target_role', '-')})")


def _render_match_results(
    company_name: str,
    job_title: str,
    specialization: str,
    result: dict[str, Any],
) -> None:
    """Render Agent 2 matching scores, skill gaps, and recommendations."""
    overall = int(result.get("overall_match_score", 0))
    verdict = result.get("overall_verdict", "")

    # Overall Match Banner
    with st.container(border=True):
        s_col, v_col = st.columns([1, 3], vertical_alignment="center")
        with s_col:
            st.metric(
                label="Overall Job Match",
                value=f"{overall}%",
                delta="Strong Fit" if overall >= 75 else ("Moderate Fit" if overall >= 55 else "Needs Upskilling"),
            )
        with v_col:
            st.markdown(f"#### {job_title} at {company_name} ({specialization})")
            st.write(verdict)

    # 4 Dimension Score Cards
    st.markdown("#### Match Breakdown")
    dimensions = [
        ("Education Match", result.get("education_match", 0), result.get("education_match_reason", "")),
        ("Skills Match", result.get("skills_match", 0), result.get("skills_match_reason", "")),
        ("Experience Match", result.get("experience_match", 0), result.get("experience_match_reason", "")),
        ("Role Alignment", result.get("role_alignment", 0), result.get("role_alignment_reason", "")),
    ]
    d_cols = st.columns(4)
    for col, (label, val, reason) in zip(d_cols, dimensions):
        score_val = int(val)
        with col:
            with st.container(border=True):
                st.metric(label=label, value=f"{score_val}%")
                st.progress(min(max(score_val, 0), 100) / 100)
                st.caption(reason)

    # Skill Comparison & Gap Analysis
    st.markdown("#### Skill Comparison & Gap Analysis")
    g_col1, g_col2, g_col3 = st.columns(3)
    with g_col1:
        with st.container(border=True):
            st.markdown("##### Matching Skills")
            for item in result.get("matching_skills", []):
                st.markdown(f"- :green[:material/check_circle:] {item}")
    with g_col2:
        with st.container(border=True):
            st.markdown("##### Missing Mandatory Skills")
            for item in result.get("missing_mandatory_skills", []):
                st.markdown(f"- :red[:material/cancel:] {item}")
    with g_col3:
        with st.container(border=True):
            st.markdown("##### Missing Preferred Skills")
            for item in result.get("missing_preferred_skills", []):
                st.markdown(f"- :orange[:material/warning:] {item}")

    sr_col1, sr_col2 = st.columns(2)
    with sr_col1:
        with st.container(border=True):
            st.markdown("##### Relevant Strengths")
            for item in result.get("relevant_strengths", []):
                st.markdown(f"- {item}")
    with sr_col2:
        with st.container(border=True):
            st.markdown("##### Experience Gaps")
            for item in result.get("experience_gaps", []):
                st.markdown(f"- {item}")

    # AI Recommendations & Interview Prep
    st.markdown("#### Personalized Recommendations & Interview Prep")
    rec_col1, rec_col2 = st.columns(2)
    with rec_col1:
        with st.container(border=True):
            st.markdown("##### Skills to Improve")
            for item in result.get("skills_to_improve", []):
                st.markdown(f"- {item}")
            st.divider()
            st.markdown("##### Recommended Certifications")
            for item in result.get("recommended_certifications", []):
                st.markdown(f"- {item}")
    with rec_col2:
        with st.container(border=True):
            st.markdown("##### Resume Tailoring Suggestions")
            for item in result.get("resume_improvement_suggestions", []):
                st.markdown(f"- {item}")
            st.divider()
            st.markdown("##### Interview Preparation Topics")
            for item in result.get("interview_prep_topics", []):
                st.markdown(f"- {item}")

    with st.container(border=True):
        st.markdown("##### 5 Likely Interview Questions for This Role")
        for idx, q in enumerate(result.get("likely_interview_questions", [])[:5], start=1):
            st.markdown(f"**Q{idx}.** {q}")


# ---- Page Header ----
render_page_header(
    subtitle="Compare your Agent 1 analyzed resume against a target campus Job Description to uncover skill gaps and prep questions.",
    badge_text="Agent 2 • Job Matching Agent",
    badge_icon=":material/work_outline:",
)

api_status = get_api_key_status()
if not api_status["configured"]:
    st.warning(
        str(api_status["message"]),
        icon=":material/key_off:",
        title="Gemini API Key Required",
    )

# ---- 1. Resume Selection (from Agent 1) ----
saved_resumes = get_resume_analyses(limit=20, include_sample=False)

if not saved_resumes:
    with st.container(border=True):
        st.info(
            "No analyzed resumes found yet. Run **Agent 1 (Resume Analyzer)** first so Agent 2 can use your real extracted skills, education, and experience.",
            icon=":material/description:",
            title="Step Required: Analyze a Resume First",
        )
        if st.button("Go to Resume Analyzer", icon=":material/arrow_forward:", type="primary"):
            st.switch_page("app_pages/resume_analyzer.py")
else:
    resume_options = {
        f"{r['resume_name']} — {r['target_role']} (Score: {r['ats_score']}/100 | {r['created_at']})": r
        for r in saved_resumes
    }
    selected_label = st.selectbox(
        "Select Analyzed Resume (from Agent 1)",
        options=list(resume_options.keys()),
    )
    selected_resume = resume_options[selected_label]
    _render_candidate_snapshot(selected_resume)

    # ---- 2. Job Description Input ----
    profile = get_student_profile()
    default_spec = profile.get("specialization", MBA_SPECIALIZATIONS[0])
    default_index = (
        MBA_SPECIALIZATIONS.index(default_spec) if default_spec in MBA_SPECIALIZATIONS else 0
    )

    with st.container(border=True):
        st.markdown("#### Target Job Description")
        r1_c1, r1_c2, r1_c3 = st.columns(3)
        with r1_c1:
            company_name = st.text_input("Company Name", placeholder="e.g., Deloitte, Hindustan Unilever")
        with r1_c2:
            job_title = st.text_input("Job Title", placeholder="e.g., Management Trainee - Marketing")
        with r1_c3:
            specialization = st.selectbox(
                "MBA Specialization",
                options=MBA_SPECIALIZATIONS,
                index=default_index,
                key="jm_specialization",
            )

        job_description = st.text_area(
            "Paste Job Description (JD)",
            placeholder="Paste the full campus placement job description, responsibilities, and required skills here...",
            height=200,
        )

        analyze_jd_clicked = st.button(
            "Analyze Job Match",
            icon=":material/compare_arrows:",
            type="primary",
            width="stretch",
        )

    if analyze_jd_clicked:
        if not company_name.strip() or not job_title.strip():
            st.error("Please enter both the Company Name and Job Title.", icon=":material/error:")
        elif len(job_description.strip()) < 40:
            st.error(
                "Please paste a fuller Job Description (at least 40 characters) for an accurate match.",
                icon=":material/error:",
            )
        else:
            with st.status("Agent 2 is comparing your resume against the Job Description...", expanded=True) as status_box:
                def _on_retry_status(msg: str) -> None:
                    status_box.write(msg)

                try:
                    match_result = match_resume_to_jd(
                        resume_record=selected_resume,
                        company_name=company_name.strip(),
                        job_title=job_title.strip(),
                        specialization=specialization,
                        job_description=job_description.strip(),
                        status_callback=_on_retry_status,
                    )
                    if not isinstance(match_result, dict) or "overall_match_score" not in match_result:
                        raise RuntimeError("AI response was incomplete. Please try again.")

                    save_job_match(
                        job_title=job_title.strip(),
                        company_name=company_name.strip(),
                        specialization=specialization,
                        match_score=int(match_result.get("overall_match_score", 0)),
                        matched_skills=match_result.get("matching_skills", []),
                        missing_skills=(
                            match_result.get("missing_mandatory_skills", [])
                            + match_result.get("missing_preferred_skills", [])
                        ),
                        resume_name=selected_resume["resume_name"],
                        full_match=match_result,
                    )
                    st.session_state["latest_job_match"] = {
                        "company_name": company_name.strip(),
                        "job_title": job_title.strip(),
                        "specialization": specialization,
                        "result": match_result,
                    }
                    status_box.update(
                        label="Job match complete and saved to your local SQLite database!",
                        state="complete",
                        expanded=False,
                    )
                except GeminiConfigError as exc:
                    status_box.update(label="API key configuration needed", state="error", expanded=False)
                    st.error(str(exc), icon=":material/key_off:")
                except RuntimeError as exc:
                    status_box.update(label="Gemini is temporarily unavailable", state="error", expanded=False)
                    st.error(str(exc), icon=":material/cloud_off:")
                except Exception:
                    status_box.update(label="Job match could not be completed", state="error", expanded=False)
                    st.error(
                        "Something went wrong while analyzing the job match. Please try again.",
                        icon=":material/error:",
                    )

    if "latest_job_match" in st.session_state:
        st.divider()
        latest = st.session_state["latest_job_match"]
        _render_match_results(
            company_name=latest["company_name"],
            job_title=latest["job_title"],
            specialization=latest["specialization"],
            result=latest["result"],
        )

# ---- Saved Job Match History ----
st.divider()
st.markdown("#### Saved Job Match History")
match_history = get_job_matches(limit=5, include_sample=False)
if not match_history:
    st.caption("No real job match analyses saved yet.")
else:
    for item in match_history:
        with st.expander(
            f"{item['job_title']} at {item['company_name']} — {item['specialization']} | Match: {item['match_score']}% ({item['created_at']})"
        ):
            raw = item.get("raw_summary", "")
            if raw:
                try:
                    parsed = json.loads(raw)
                    _render_match_results(
                        company_name=item["company_name"],
                        job_title=item["job_title"],
                        specialization=item["specialization"],
                        result=parsed,
                    )
                except Exception:
                    st.write(f"**Matching Skills:** {item['matched_skills']}")
                    st.write(f"**Missing Skills:** {item['missing_skills']}")
            else:
                st.write(f"**Matching Skills:** {item['matched_skills']}")
                st.write(f"**Missing Skills:** {item['missing_skills']}")
