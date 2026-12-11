"""Agent 1 — AI Resume Analyzer page for PlaceMate AI."""

from __future__ import annotations

import json
from typing import Any

import streamlit as st

from utils.ai_helper import GeminiConfigError, get_api_key_status
from utils.db_helper import (
    MBA_SPECIALIZATIONS,
    get_resume_analyses,
    get_student_profile,
    save_resume_analysis,
)
from utils.pdf_helper import PDFExtractionError, extract_text_from_pdf, markdown_report_to_pdf_bytes
from utils.resume_agent import (
    analyze_resume_with_gemini,
    format_analysis_report_markdown,
)
from utils.ui_helper import render_page_header


def _render_analysis_results(
    filename: str,
    target_role: str,
    analysis: dict[str, Any],
) -> None:
    """Render structured Agent 1 results in clean SaaS cards."""
    overall_score = int(analysis.get("overall_score", 0))
    suitability = analysis.get("role_suitability_summary", "")

    # Top Score & Download Bar
    with st.container(border=True):
        s_col, desc_col, dl_col = st.columns([1, 3, 1], vertical_alignment="center")
        with s_col:
            st.metric(
                label="Overall Resume Score",
                value=f"{overall_score}/100",
                delta="Strong" if overall_score >= 80 else ("Moderate" if overall_score >= 65 else "Needs Work"),
            )
        with desc_col:
            st.markdown(f"#### Role Suitability: {target_role}")
            st.write(suitability)
        with dl_col:
            report_md = format_analysis_report_markdown(filename, target_role, analysis)
            report_pdf = markdown_report_to_pdf_bytes(report_md)
            st.download_button(
                label="Download PDF Report",
                data=report_pdf,
                file_name=f"PlaceMate_Resume_Report_{target_role.replace(' ', '_')}.pdf",
                mime="application/pdf",
                icon=":material/download:",
                width="stretch",
            )

    # Category-wise Scores (10 Categories in 2-column grid)
    st.markdown("#### Category-wise Evaluation (10 Dimensions)")
    categories = analysis.get("category_scores", [])
    for idx in range(0, len(categories), 2):
        cols = st.columns(2)
        for offset, col in enumerate(cols):
            if idx + offset < len(categories):
                cat = categories[idx + offset]
                score_val = int(cat.get("score", 0))
                with col:
                    with st.container(border=True):
                        top_l, top_r = st.columns([3, 1], vertical_alignment="center")
                        top_l.markdown(f"**{cat.get('category', 'Category')}**")
                        top_r.markdown(f"**{score_val}/100**")
                        st.progress(min(max(score_val, 0), 100) / 100)
                        st.caption(cat.get("explanation", ""))

    # Candidate Information (Extracted strictly from resume)
    st.markdown("#### Extracted Candidate Information")
    info = analysis.get("candidate_info", {})
    with st.container(border=True):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f"**Candidate Name:** {info.get('candidate_name', 'Not Found')}")
            st.markdown(f"**Education:** {info.get('education', 'Not Found')}")
            st.markdown(f"**MBA Specialization:** {info.get('mba_specialization', 'Not Found')}")
            st.markdown(f"**Work Experience:** {info.get('work_experience', 'Not Found')}")
            st.markdown(
                f"**Previous Companies:** {', '.join(info.get('previous_companies', ['Not Found']))}"
            )
        with c2:
            st.markdown(
                f"**Technical Skills:** {', '.join(info.get('technical_skills', ['Not Found']))}"
            )
            st.markdown(
                f"**Management Skills:** {', '.join(info.get('management_skills', ['Not Found']))}"
            )
            st.markdown(
                f"**Certifications:** {', '.join(info.get('certifications', ['Not Found']))}"
            )
            st.markdown(
                f"**Projects:** {', '.join(info.get('projects', ['Not Found']))}"
            )
            st.markdown(
                f"**Achievements:** {', '.join(info.get('achievements', ['Not Found']))}"
            )

    # Strengths & Weaknesses
    st.markdown("#### Strengths & Weaknesses")
    w_col1, w_col2 = st.columns(2)
    with w_col1:
        with st.container(border=True):
            st.markdown("##### Strengths")
            for item in analysis.get("strengths", []):
                st.markdown(f"- :green[:material/check_circle:] {item}")
    with w_col2:
        with st.container(border=True):
            st.markdown("##### Weaknesses")
            for item in analysis.get("weaknesses", []):
                st.markdown(f"- :orange[:material/warning:] {item}")

    # Missing Info & Specific Suggestions
    m_col1, m_col2 = st.columns(2)
    with m_col1:
        with st.container(border=True):
            st.markdown("##### Missing Information")
            for item in analysis.get("missing_information", []):
                st.markdown(f"- {item}")
    with m_col2:
        with st.container(border=True):
            st.markdown("##### Specific Improvement Suggestions")
            for item in analysis.get("improvement_suggestions", []):
                st.markdown(f"- {item}")

    # Better Action Verbs & Improved Bullet Examples
    with st.container(border=True):
        st.markdown("#### Better Action Verbs & Bullet Point Upgrades")
        verbs = analysis.get("better_action_verbs", [])
        if verbs:
            st.markdown("**Recommended Action Verbs:** " + " • ".join(f"`{v}`" for v in verbs))
        examples = analysis.get("improved_bullet_examples", [])
        if examples:
            st.divider()
            for idx, ex in enumerate(examples, start=1):
                st.markdown(f"**Example {idx}**")
                st.caption(f"Original: {ex.get('original_bullet', '')}")
                st.success(f"Improved: {ex.get('improved_bullet', '')}", icon=":material/auto_fix_high:")


# ---- Page Header ----
render_page_header(
    subtitle="Upload your PDF resume, choose your target MBA placement role, and get structured feedback powered by Gemini.",
    badge_text="Agent 1 • Resume Analysis Agent",
    badge_icon=":material/description:",
)
st.info(
    "**Public Demo Notice:** Avoid uploading sensitive personal resumes on a shared public demo URL. Use a sample or anonymized PDF resume.",
    icon=":material/privacy_tip:",
)

api_status = get_api_key_status()
if not api_status["configured"]:
    st.warning(
        str(api_status["message"]),
        icon=":material/key_off:",
        title="Gemini API Key Required",
    )

profile = get_student_profile()
default_spec = profile.get("specialization", MBA_SPECIALIZATIONS[0])
default_index = (
    MBA_SPECIALIZATIONS.index(default_spec) if default_spec in MBA_SPECIALIZATIONS else 0
)

# ---- Upload & Role Selection ----
with st.container(border=True):
    col_role, col_upload = st.columns([1, 2], vertical_alignment="top")
    with col_role:
        target_role = st.selectbox(
            "Target MBA Placement Role",
            options=MBA_SPECIALIZATIONS,
            index=default_index,
            help="Evaluates how well your resume fits this specific MBA placement track.",
        )
    with col_upload:
        uploaded_file = st.file_uploader(
            "Upload your MBA Resume (PDF, max 5 MB)",
            type=["pdf"],
            help="Upload a text-based PDF exported from Word, Google Docs, or Canva.",
        )

    extracted_text = ""
    page_count = 0
    pdf_valid = False

    if uploaded_file is not None:
        try:
            extracted_text, page_count = extract_text_from_pdf(uploaded_file)
            pdf_valid = True
            st.success(
                f"Extracted text from **{uploaded_file.name}** ({page_count} page(s), {len(extracted_text)} characters).",
                icon=":material/check_circle:",
            )
            with st.expander("Preview extracted resume text"):
                st.text(extracted_text[:6000])
        except PDFExtractionError as exc:
            st.error(str(exc), icon=":material/error:")

    analyze_clicked = st.button(
        "Analyze Resume",
        icon=":material/psychology:",
        type="primary",
        width="stretch",
        disabled=not pdf_valid,
    )

if analyze_clicked and pdf_valid:
    with st.status("Agent 1 is analyzing your resume with Google Gemini...", expanded=True) as status_box:
        def _on_retry_status(msg: str) -> None:
            status_box.write(msg)

        try:
            result = analyze_resume_with_gemini(
                resume_text=extracted_text,
                target_role=target_role,
                status_callback=_on_retry_status,
            )
            if not isinstance(result, dict) or not result.get("category_scores"):
                raise RuntimeError("AI response was incomplete. Please try again.")

            save_resume_analysis(
                resume_name=uploaded_file.name,
                target_role=target_role,
                specialization=target_role,
                ats_score=int(result.get("overall_score", 0)),
                strengths=result.get("strengths", []),
                gaps=result.get("weaknesses", []) + result.get("missing_information", []),
                full_analysis=result,
            )
            st.session_state["latest_resume_analysis"] = {
                "filename": uploaded_file.name,
                "target_role": target_role,
                "analysis": result,
            }
            status_box.update(
                label="Analysis complete and saved to your local SQLite database!",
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
            status_box.update(label="Analysis could not be completed", state="error", expanded=False)
            st.error(
                "Something went wrong while analyzing your resume. Please try again in a moment.",
                icon=":material/error:",
            )

# Display current session result
if "latest_resume_analysis" in st.session_state:
    st.divider()
    latest = st.session_state["latest_resume_analysis"]
    _render_analysis_results(
        filename=latest["filename"],
        target_role=latest["target_role"],
        analysis=latest["analysis"],
    )

# ---- Saved History Section ----
st.divider()
st.markdown("#### Saved Resume Analysis History")
history = get_resume_analyses(limit=5, include_sample=False)
if not history:
    st.caption("No real resume analyses saved yet. Upload a PDF above and click Analyze Resume.")
else:
    for item in history:
        with st.expander(
            f"{item['resume_name']} — {item['target_role']} | Score: {item['ats_score']}/100 ({item['created_at']})"
        ):
            try:
                parsed = json.loads(item["raw_summary"])
                _render_analysis_results(
                    filename=item["resume_name"],
                    target_role=item["target_role"],
                    analysis=parsed,
                )
            except Exception:
                st.write(f"**Strengths:** {item['strengths']}")
                st.write(f"**Gaps:** {item['gaps']}")
