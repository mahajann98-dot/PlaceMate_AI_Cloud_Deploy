"""Step 8 — Placement Readiness Dashboard page for PlaceMate AI."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from utils.ai_helper import GeminiConfigError, get_api_key_status
from utils.db_helper import get_all_real_assessment_records, get_student_profile
from utils.pdf_helper import markdown_report_to_pdf_bytes
from utils.readiness_engine import (
    MODULE_WEIGHTS,
    compute_data_fingerprint,
    compute_readiness_snapshot,
    format_readiness_report_markdown,
    generate_readiness_insights,
)
from utils.ui_helper import render_page_header

CATEGORY_COLORS = {
    "Needs Improvement": "red",
    "Developing": "orange",
    "Almost Ready": "blue",
    "Placement Ready": "green",
    "Not Assessed": "gray",
}

render_page_header(
    subtitle="Consolidated placement readiness across Agents 1–5 using real saved SQLite assessments—no fabricated scores.",
    badge_text="Analytics • Placement Readiness",
    badge_icon=":material/analytics:",
)

try:
    profile = get_student_profile()
    records = get_all_real_assessment_records()
    snapshot = compute_readiness_snapshot(profile, records)
except Exception as exc:
    st.error(f"Could not load placement readiness data: {exc}", icon=":material/error:")
    st.stop()

fingerprint = compute_data_fingerprint(profile, snapshot)
if "readiness_ai_cache" not in st.session_state:
    st.session_state["readiness_ai_cache"] = {}

cached_ai = st.session_state["readiness_ai_cache"].get(fingerprint)

# ---- 1. Overall Placement Readiness Header ----
overall = snapshot["overall_score"]
category = snapshot["readiness_category"]
badge_color = CATEGORY_COLORS.get(category, "gray")

with st.container(border=True):
    c_score, c_meta, c_dl = st.columns([1.4, 2.4, 1.2], vertical_alignment="center")
    with c_score:
        st.metric(
            label="Overall Placement Readiness",
            value=f"{overall}/100" if overall is not None else "Not Assessed",
        )
        st.badge(category, icon=":material/verified:", color=badge_color)
    with c_meta:
        m1, m2 = st.columns(2)
        m1.metric("Modules Assessed", f"{snapshot['assessed_count']} / 5")
        m2.metric("Modules Pending", f"{snapshot['pending_count']} / 5")
        st.caption(
            "Weighted formula (normalized over assessed modules only): "
            "Resume 20% • Job Match 15% • Mock Interview 20% • Answer Eval 20% • GD 25%."
        )
    with c_dl:
        report_md = format_readiness_report_markdown(profile, snapshot, cached_ai)
        report_pdf = markdown_report_to_pdf_bytes(report_md)
        st.download_button(
            label="Download PDF Report",
            data=report_pdf,
            file_name="PlaceMate_Placement_Readiness_Report.pdf",
            mime="application/pdf",
            icon=":material/download:",
            width="stretch",
        )

if snapshot["assessed_count"] == 0:
    st.info(
        "You have not completed any real assessments yet. Complete at least one module "
        "(Resume Analyzer, Job Matcher, AI Mock Interview, Answer Evaluator, or GD Preparation) "
        "to unlock your Placement Readiness score and personalized coaching.",
        icon=":material/info:",
        title="No Assessments Completed Yet",
    )

# ---- 2. Module-wise Performance ----
st.markdown("#### Module-wise Performance")
mod_cols = st.columns(5)
for col, (mod_name, weight) in zip(mod_cols, MODULE_WEIGHTS.items()):
    sc = snapshot["module_scores"][mod_name]
    cnt = snapshot["module_counts"][mod_name]
    with col:
        with st.container(border=True):
            st.caption(f"Weight: {int(weight * 100)}%")
            st.markdown(f"**{mod_name}**")
            if sc is not None:
                st.metric(label="Average", value=f"{sc}/100")
                st.progress(min(max(sc, 0), 100) / 100)
                st.caption(f"{cnt} completed")
            else:
                st.metric(label="Average", value="Not Assessed")
                st.caption("0 completed")

# ---- 3. Skill-wise Analysis & 4. Strengths / Weaknesses ----
st.markdown("#### Skill-wise Analysis & Key Insights")
sk_col, sw_col = st.columns([3, 2])

with sk_col:
    with st.container(border=True):
        st.markdown("##### Skill Breakdown (8 Core Competencies)")
        assessed_skills = {k: v for k, v in snapshot["skills"].items() if v is not None}
        unassessed_skills = [k for k, v in snapshot["skills"].items() if v is None]

        if assessed_skills:
            fig_skills = go.Figure()
            fig_skills.add_trace(
                go.Bar(
                    y=list(assessed_skills.keys()),
                    x=list(assessed_skills.values()),
                    orientation="h",
                    marker_color="#5B5BD6",
                    text=[f"{v}%" for v in assessed_skills.values()],
                    textposition="auto",
                )
            )
            fig_skills.update_layout(
                margin={"l": 10, "r": 20, "t": 10, "b": 20},
                height=290,
                xaxis={"range": [0, 100], "title": "Score (%)"},
                yaxis={"autorange": "reversed"},
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                showlegend=False,
            )
            st.plotly_chart(fig_skills, width="stretch")
        else:
            st.caption("No skill scores available yet. Complete modules to populate this chart.")

        if unassessed_skills:
            st.caption("**Not Assessed yet:** " + " • ".join(unassessed_skills))

with sw_col:
    with st.container(border=True):
        st.markdown("##### Highest & Lowest Modules")
        h_mod = snapshot["highest_module"]
        l_mod = snapshot["lowest_module"]
        hl1, hl2 = st.columns(2)
        with hl1:
            if h_mod:
                st.metric("Highest Module", f"{h_mod[1]}/100", delta=h_mod[0])
            else:
                st.metric("Highest Module", "Not Assessed")
        with hl2:
            if l_mod:
                st.metric("Lowest Module", f"{l_mod[1]}/100", delta=l_mod[0], delta_color="inverse")
            else:
                st.metric("Lowest Module", "Not Assessed")

        st.divider()
        st.markdown("##### Top 3 Strengths")
        if snapshot["top_strengths"]:
            for item in snapshot["top_strengths"]:
                st.markdown(f"- :green[:material/check_circle:] {item['point']}")
                st.caption(f"Basis: {item['basis']}")
        else:
            st.caption("No recorded strengths yet.")

        st.markdown("##### Top 3 Improvement Areas")
        if snapshot["top_weaknesses"]:
            for item in snapshot["top_weaknesses"]:
                st.markdown(f"- :orange[:material/warning:] {item['point']}")
                st.caption(f"Basis: {item['basis']}")
        else:
            st.caption("No recorded improvement areas yet.")

# ---- 5. Historical Progress Tracking ----
st.markdown("#### Historical Progress Over Time")
with st.container(border=True):
    timeline = snapshot["timeline"]
    if len(timeline) < 2:
        st.info(
            "At least **2 completed assessments** across different timestamps are needed to show a historical trend. "
            f"Currently recorded: {len(timeline)} assessment(s).",
            icon=":material/timeline:",
        )
    else:
        prev_r = snapshot["previous_readiness"]
        curr_r = snapshot["current_readiness"]
        delta_val = (curr_r - prev_r) if (curr_r is not None and prev_r is not None) else 0
        t1, t2, t3 = st.columns(3)
        t1.metric("Previous Readiness", f"{prev_r}/100")
        t2.metric("Current Readiness", f"{curr_r}/100", delta=f"{delta_val:+d} pts")
        t3.metric("Total Assessments", str(len(timeline)))

        fig_hist = go.Figure()
        fig_hist.add_trace(
            go.Scatter(
                x=[f"#{t['step']} ({t['module']})" for t in timeline],
                y=[t["readiness_score"] for t in timeline],
                mode="lines+markers",
                line={"color": "#1E3A8A", "width": 3},
                marker={"color": "#7C3AED", "size": 9},
                fill="tozeroy",
                fillcolor="rgba(124, 58, 237, 0.12)",
                name="Cumulative Readiness",
            )
        )
        fig_hist.update_layout(
            margin={"l": 20, "r": 20, "t": 15, "b": 20},
            height=260,
            yaxis={"range": [0, 100], "title": "Readiness (%)"},
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            showlegend=False,
        )
        st.plotly_chart(fig_hist, width="stretch")

    if timeline:
        with st.expander("View Assessment History Table"):
            header = "| Step | Date | Module | Assessment | Module Score | Cumulative Readiness |\n|---|---|---|---|---|---|"
            rows = [
                f"| {t['step']} | {t['date']} | {t['module']} | {t['label']} | {t['module_score']}/100 | {t['readiness_score']}/100 |"
                for t in timeline
            ]
            st.markdown(header + "\n" + "\n".join(rows))

# ---- 6. Personalized Action Plan & Suitable Job Roles (Gemini) ----
st.markdown("#### AI Action Plan & Suitable Job Role Recommendations")
api_status = get_api_key_status()

with st.container(border=True):
    if snapshot["assessed_count"] == 0:
        st.caption("Complete at least one assessment first to generate an AI-personalized action plan.")
    else:
        btn_label = (
            "Refresh AI Action Plan & Job Roles"
            if cached_ai
            else "Generate AI Action Plan & Job Roles"
        )
        if not api_status["configured"]:
            st.warning(str(api_status["message"]), icon=":material/key_off:")
        elif st.button(btn_label, icon=":material/auto_awesome:", type="primary"):
            with st.status("Analyzing your saved records with Google Gemini...", expanded=True) as status_box:
                def _on_retry(msg: str) -> None:
                    status_box.write(msg)

                try:
                    insights = generate_readiness_insights(
                        profile=profile,
                        records=records,
                        snapshot=snapshot,
                        status_callback=_on_retry,
                    )
                    st.session_state["readiness_ai_cache"][fingerprint] = insights
                    cached_ai = insights
                    status_box.update(
                        label="Personalized Action Plan & Job Roles ready!",
                        state="complete",
                        expanded=False,
                    )
                    st.rerun()
                except GeminiConfigError as exc:
                    status_box.update(label="API key configuration needed", state="error", expanded=False)
                    st.error(str(exc), icon=":material/key_off:")
                except RuntimeError as exc:
                    status_box.update(label="Gemini is temporarily unavailable", state="error", expanded=False)
                    st.error(str(exc), icon=":material/cloud_off:")
                except Exception:
                    status_box.update(label="Could not generate insights", state="error", expanded=False)
                    st.error("Unable to generate AI recommendations right now.", icon=":material/error:")

        if cached_ai:
            st.info(cached_ai.get("executive_summary", ""), icon=":material/psychology:")

            ap_col, jr_col = st.columns(2)
            with ap_col:
                st.markdown("##### Personalized Action Plan")
                for item in cached_ai.get("action_plan", []):
                    prio = item.get("priority", "Medium")
                    p_color = "red" if prio == "High" else ("orange" if prio == "Medium" else "blue")
                    with st.container(border=True):
                        st.badge(f"{prio} Priority", color=p_color)
                        st.markdown(f"**{item.get('problem_identified', '')}**")
                        st.caption(f"Why it matters: {item.get('why_it_matters', '')}")
                        st.markdown(f"**Action:** {item.get('recommended_action', '')}")
                        st.caption(f"Practice: {item.get('suggested_practice_activity', '')}")

            with jr_col:
                st.markdown("##### Suitable MBA Job Roles")
                for role in cached_ai.get("suitable_job_roles", []):
                    src = role.get("source_type", "AI-Suggested Role")
                    src_color = "green" if "Actual" in src else "violet"
                    with st.container(border=True):
                        st.badge(src, color=src_color)
                        st.markdown(f"**{role.get('role_title', '')}**")
                        st.write(role.get("fit_reason", ""))
        else:
            st.caption(
                "Click the button above to generate recommendations grounded in your actual SQLite records. "
                "Results are cached until your underlying scores change."
            )
