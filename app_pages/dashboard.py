"""Main Dashboard page for PlaceMate AI — Executive Agentic Workspace."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from utils.db_helper import (
    MBA_SPECIALIZATIONS,
    get_all_real_assessment_records,
    get_dashboard_metrics,
    get_performance_trend,
    get_recent_activities,
    get_student_profile,
)
from utils.readiness_engine import compute_readiness_snapshot
from utils.ui_helper import (
    render_agent_card,
    render_mini_stat_tile,
)

profile = get_student_profile()
records = get_all_real_assessment_records()
snapshot = compute_readiness_snapshot(profile, records)
sample_metrics = get_dashboard_metrics()
activities = get_recent_activities(limit=5)

has_real_data = snapshot["assessed_count"] > 0
student_name = profile.get("full_name", "MBA Candidate")
mod_scores = snapshot["module_scores"]
mod_counts = snapshot["module_counts"]

# Determine recommended next agent so we highlight it in sleek dark navy
if mod_scores["Resume Analysis"] is None:
    featured_agent = "Agent 1"
    cta_title = "Run Resume Analyzer (Agent 1)"
    cta_desc = "Upload your MBA PDF resume to unlock personalized JD matching and mock interviews."
    cta_page = "app_pages/resume_analyzer.py"
elif mod_scores["Job Matching"] is None:
    featured_agent = "Agent 2"
    cta_title = "Run Job Matcher (Agent 2)"
    cta_desc = "Compare your analyzed resume against a target campus Job Description."
    cta_page = "app_pages/job_matcher.py"
elif mod_scores["Mock Interview"] is None:
    featured_agent = "Agent 3"
    cta_title = "Run AI Mock Interview (Agent 3)"
    cta_desc = "Practice an adaptive HR or domain interview tailored to your resume & JD."
    cta_page = "app_pages/mock_interview.py"
elif mod_scores["Answer Evaluation"] is None:
    featured_agent = "Agent 4"
    cta_title = "Run Answer Evaluator (Agent 4)"
    cta_desc = "Get STAR framework scoring and a fact-preserving sample answer."
    cta_page = "app_pages/answer_evaluator.py"
elif mod_scores["GD Preparation"] is None:
    featured_agent = "Agent 5"
    cta_title = "Run GD Preparation (Agent 5)"
    cta_desc = "Practice a Group Discussion with 4 AI panelists and an AI Moderator."
    cta_page = "app_pages/gd_preparation.py"
else:
    featured_agent = "Agent 6"
    cta_title = "Open AI Career Coach (Agent 6)"
    cta_desc = "Review your 30-day roadmap, career paths, and placement strategy."
    cta_page = "app_pages/career_coach.py"

# ---- 1. Executive Welcome Strip ----
st.markdown(f"### Welcome back, {student_name}")
st.warning(
    "**Shared Public Demo:** This online demo uses dummy student data and a shared temporary SQLite database that resets on server restart. Please do **not** upload confidential or personal documents.",
    icon=":material/public:",
)
if has_real_data:
    r_txt = f"{mod_scores['Resume Analysis']}/100" if mod_scores["Resume Analysis"] is not None else "Not Assessed"
    j_txt = f"{mod_scores['Job Matching']}%" if mod_scores["Job Matching"] is not None else "Not Assessed"
    i_txt = f"{mod_scores['Mock Interview']}/100" if mod_scores["Mock Interview"] is not None else "Not Assessed"
    o_txt = f"{snapshot['overall_score']}/100 ({snapshot['readiness_category']})"
    st.caption(
        f"Placement Readiness: **{o_txt}**  •  Resume Score: **{r_txt}**  •  Job Match: **{j_txt}**  •  Interview: **{i_txt}**"
    )
else:
    st.caption(
        f"Sample Preview — Readiness: **{sample_metrics['overall_readiness']}%**  •  Resume: **{sample_metrics['resume_score']}/100**  •  Job Match: **{sample_metrics['job_match_score']}%**  •  Complete Agent 1 to unlock live scores."
    )

# ---- 2. Quick Agentic Launcher Bar (Talentry-style top bar) ----
MODULE_ROUTE_MAP = {
    "Agent 1 • Resume Analyzer": "app_pages/resume_analyzer.py",
    "Agent 2 • Job Matcher": "app_pages/job_matcher.py",
    "Agent 3 • AI Mock Interview": "app_pages/mock_interview.py",
    "Agent 4 • Answer Evaluator": "app_pages/answer_evaluator.py",
    "Agent 5 • GD Preparation": "app_pages/gd_preparation.py",
    "Step 8 • Placement Readiness": "app_pages/placement_readiness.py",
    "Agent 6 • AI Career Coach": "app_pages/career_coach.py",
}
with st.container(border=True):
    q1, q2, q3 = st.columns([2, 1.5, 1], vertical_alignment="bottom")
    with q1:
        chosen_module = st.selectbox(
            "Choose AI Agent / Workspace",
            options=list(MODULE_ROUTE_MAP.keys()),
            key="dash_quick_module",
        )
    with q2:
        default_spec = profile.get("specialization", MBA_SPECIALIZATIONS[0])
        spec_idx = MBA_SPECIALIZATIONS.index(default_spec) if default_spec in MBA_SPECIALIZATIONS else 0
        st.selectbox(
            "MBA Specialization",
            options=MBA_SPECIALIZATIONS,
            index=spec_idx,
            key="dash_quick_spec",
            disabled=True,
            help="Update your specialization anytime in Settings.",
        )
    with q3:
        if st.button("Launch →", key="dash_quick_launch", type="primary", width="stretch"):
            st.switch_page(MODULE_ROUTE_MAP[chosen_module])

# ---- 3. Main Workspace: Left 3x2 Agent Grid + Right Rail (Recommended Next Step & Progress) ----
main_grid, right_rail = st.columns([2.65, 1.15], vertical_alignment="top")

with right_rail:
    # Featured Next-Step Card
    with st.container(border=True):
        st.markdown("#### Recommended Next Step")
        st.caption(f"Specialization: **{profile.get('specialization', '-')}** • Target: **{profile.get('target_role', '-')}**")
        st.markdown(f"**{cta_title}**")
        st.write(cta_desc)
        if st.button("Start Now →", key="rail_start_next", type="primary", width="stretch"):
            st.switch_page(cta_page)
        if st.button("Edit Student Profile", icon=":material/edit:", key="rail_edit_prof", width="stretch"):
            st.switch_page("app_pages/settings.py")

    # Your Progress 2x2 Mini-Tiles + Bar
    with st.container(border=True):
        st.markdown("#### Your Progress")
        if has_real_data:
            readiness_val = int(snapshot["overall_score"] or 0)
            st.caption(f"**{snapshot['readiness_category']}** • {snapshot['assessed_count']}/5 Agents Assessed")
            r1 = st.columns(2)
            with r1[0]:
                render_mini_stat_tile(str(mod_counts["Resume Analysis"]), "Resumes", "#F5F3FF", "#6D28D9")
            with r1[1]:
                render_mini_stat_tile(str(mod_counts["Job Matching"]), "Job Matches", "#EFF6FF", "#1D4ED8")
            r2 = st.columns(2)
            with r2[0]:
                render_mini_stat_tile(
                    str(mod_counts["Mock Interview"] + mod_counts["Answer Evaluation"]),
                    "Interviews",
                    "#FFFBEB",
                    "#B45309",
                )
            with r2[1]:
                render_mini_stat_tile(str(mod_counts["GD Preparation"]), "GD Rounds", "#ECFDF5", "#047857")
        else:
            readiness_val = int(sample_metrics["overall_readiness"])
            st.caption("Sample Preview Metrics")
            r1 = st.columns(2)
            with r1[0]:
                render_mini_stat_tile(f"{sample_metrics['resume_score']}%", "Resume", "#F5F3FF", "#6D28D9")
            with r1[1]:
                render_mini_stat_tile(f"{sample_metrics['job_match_score']}%", "Job Match", "#EFF6FF", "#1D4ED8")
            r2 = st.columns(2)
            with r2[0]:
                render_mini_stat_tile(f"{sample_metrics['interview_score']}%", "Interview", "#FFFBEB", "#B45309")
            with r2[1]:
                render_mini_stat_tile("0", "Real Runs", "#ECFDF5", "#047857")

        st.caption(f"Overall Placement Readiness: **{readiness_val}%**")
        st.progress(min(max(readiness_val, 0), 100) / 100)
        if st.button("Placement Readiness →", icon=":material/analytics:", key="rail_readiness", width="stretch"):
            st.switch_page("app_pages/placement_readiness.py")

with main_grid:
    def _status_label(mod_key: str, suffix: str = "/100") -> str:
        sc = mod_scores.get(mod_key)
        return f"Score: {sc}{suffix}" if sc is not None else "Ready"

    agents_grid = [
        (
            "Resume Analyzer",
            "Upload your PDF resume for 10-dimension ATS scoring & bullet rewrites.",
            "Agent 1",
            _status_label("Resume Analysis"),
            "PDF • 10 Dimensions • Report",
            "grid_a1",
            "app_pages/resume_analyzer.py",
        ),
        (
            "Job Matcher",
            "Compare your Agent 1 resume against target JDs and uncover skill gaps.",
            "Agent 2",
            _status_label("Job Matching", "%"),
            "JD Fit • Gaps • 5 Questions",
            "grid_a2",
            "app_pages/job_matcher.py",
        ),
        (
            "AI Mock Interview",
            "Practice adaptive HR, behavioral & domain rounds tailored to your profile.",
            "Agent 3",
            _status_label("Mock Interview"),
            "5 Round Types • Adaptive Q&A",
            "grid_a3",
            "app_pages/mock_interview.py",
        ),
        (
            "Answer Evaluator",
            "Score manual or Agent 3 answers on 8 parameters & STAR framework.",
            "Agent 4",
            _status_label("Answer Evaluation"),
            "STAR • Sample Answer • PDF",
            "grid_a4",
            "app_pages/answer_evaluator.py",
        ),
        (
            "GD Preparation",
            "Discuss MBA topics with 4 AI panelists and an AI Moderator.",
            "Agent 5",
            _status_label("GD Preparation"),
            "9 Categories • 4 Personas • PDF",
            "grid_a5",
            "app_pages/gd_preparation.py",
        ),
        (
            "AI Career Coach",
            "Full-context mentor chat, career paths, and 30-day learning roadmap.",
            "Agent 6",
            "All Context Connected" if has_real_data else "Mentor Ready",
            "Chat • 30-Day Plan • Strategy",
            "grid_a6",
            "app_pages/career_coach.py",
        ),
    ]

    g_row1 = st.columns(3)
    for col, (t, d, tag, st_p, meta, key, pg) in zip(g_row1, agents_grid[:3]):
        with col:
            render_agent_card(t, d, tag, st_p, meta, key, pg, is_featured=(tag == featured_agent))

    g_row2 = st.columns(3)
    for col, (t, d, tag, st_p, meta, key, pg) in zip(g_row2, agents_grid[3:]):
        with col:
            render_agent_card(t, d, tag, st_p, meta, key, pg, is_featured=(tag == featured_agent))

    # Bottom Analytics & Activity Row inside Main Grid
    bot_l, bot_r = st.columns(2)
    with bot_l:
        with st.container(border=True):
            st.markdown("#### Readiness Trend")
            timeline = snapshot["timeline"]
            if has_real_data and len(timeline) >= 2:
                fig_prog = go.Figure()
                fig_prog.add_trace(
                    go.Scatter(
                        x=[f"#{t['step']}" for t in timeline],
                        y=[t["readiness_score"] for t in timeline],
                        mode="lines+markers",
                        line={"color": "#5B5BD6", "width": 3},
                        marker={"color": "#0F172A", "size": 8},
                        fill="tozeroy",
                        fillcolor="rgba(91, 91, 214, 0.12)",
                    )
                )
                fig_prog.update_layout(
                    margin={"l": 10, "r": 10, "t": 10, "b": 10},
                    height=210,
                    yaxis={"range": [0, 100], "title": "Score (%)"},
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    showlegend=False,
                )
                st.plotly_chart(fig_prog, width="stretch")
            elif not has_real_data:
                trend = get_performance_trend()
                fig_sample = go.Figure()
                fig_sample.add_trace(
                    go.Scatter(
                        x=[item["category"] for item in trend],
                        y=[item["score"] for item in trend],
                        mode="lines+markers",
                        line={"color": "#5B5BD6", "width": 3},
                        marker={"color": "#0F172A", "size": 8},
                        fill="tozeroy",
                        fillcolor="rgba(91, 91, 214, 0.12)",
                    )
                )
                fig_sample.update_layout(
                    margin={"l": 10, "r": 10, "t": 10, "b": 10},
                    height=210,
                    yaxis={"range": [0, 100], "title": "Sample (%)"},
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    showlegend=False,
                )
                st.plotly_chart(fig_sample, width="stretch")
            else:
                st.info("Complete one more assessment to plot your trend.", icon=":material/timeline:")

    with bot_r:
        with st.container(border=True):
            st.markdown("#### Recent Activities")
            if activities:
                for item in activities[:4]:
                    st.markdown(f"**{item['module']}** · `{item['status']}`")
                    st.caption(item["detail"])
            else:
                st.caption("No recent activity recorded yet.")
