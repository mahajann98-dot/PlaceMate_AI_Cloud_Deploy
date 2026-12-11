"""Agent 6 — AI Career Coach page for PlaceMate AI."""

from __future__ import annotations

import streamlit as st

from utils.ai_helper import GeminiConfigError, get_api_key_status
from utils.career_coach_agent import (
    SUGGESTED_QUESTIONS,
    ask_career_coach,
    build_full_coach_context,
    generate_30_day_roadmap,
    generate_career_strategy_and_skills,
)
from utils.db_helper import (
    get_all_real_assessment_records,
    get_coach_chats,
    get_latest_career_roadmap,
    get_student_profile,
    save_career_roadmap,
    save_coach_chat,
    toggle_roadmap_task,
)
from utils.readiness_engine import compute_data_fingerprint, compute_readiness_snapshot
from utils.ui_helper import render_page_header

render_page_header(
    subtitle="Your personal MBA placement mentor—grounded in your actual profile, Agents 1–5 records, and Placement Readiness.",
    badge_text="Agent 6 • AI Career Coach",
    badge_icon=":material/psychology:",
)

api_status = get_api_key_status()
if not api_status["configured"]:
    st.warning(
        str(api_status["message"]),
        icon=":material/key_off:",
        title="Gemini API Key Required",
    )

try:
    profile = get_student_profile()
    records = get_all_real_assessment_records()
    snapshot = compute_readiness_snapshot(profile, records)
    coach_ctx = build_full_coach_context(profile, records, snapshot)
except Exception as exc:
    st.error(f"Could not load student context: {exc}", icon=":material/error:")
    st.stop()

fingerprint = compute_data_fingerprint(profile, snapshot)
if "coach_strategy_cache" not in st.session_state:
    st.session_state["coach_strategy_cache"] = {}
cached_strategy = st.session_state["coach_strategy_cache"].get(fingerprint)

# Context Summary Strip
with st.container(border=True):
    st.caption("LIVE CONTEXT CONNECTED TO YOUR COACH")
    st.write(coach_ctx["context_summary"])

tab_chat, tab_roadmap, tab_careers, tab_strategy = st.tabs(
    [
        "Coach Chat",
        "30-Day Roadmap",
        "Career Paths & Skills",
        "Placement Strategy",
    ]
)


def _handle_coach_question(question_text: str) -> None:
    """Send a question to Agent 6, display status, and persist to SQLite."""
    history = get_coach_chats(limit=10)
    with st.status("AI Career Coach is reviewing your profile and records...", expanded=True) as status_box:
        def _on_retry(msg: str) -> None:
            status_box.write(msg)

        try:
            reply = ask_career_coach(
                question=question_text,
                context_text=coach_ctx["context_text"],
                chat_history=history,
                status_callback=_on_retry,
            )
            if not reply:
                raise RuntimeError("AI Career Coach returned an empty response. Please try again.")
            save_coach_chat(
                question=question_text,
                response=reply,
                context_summary=coach_ctx["context_summary"],
            )
            status_box.update(label="Response ready!", state="complete", expanded=False)
            st.rerun()
        except GeminiConfigError as exc:
            status_box.update(label="API key configuration needed", state="error", expanded=False)
            st.error(str(exc), icon=":material/key_off:")
        except RuntimeError as exc:
            status_box.update(label="Gemini is temporarily unavailable", state="error", expanded=False)
            st.error(str(exc), icon=":material/cloud_off:")
        except Exception:
            status_box.update(label="Could not complete request", state="error", expanded=False)
            st.error("Unable to get a response right now. Please try again.", icon=":material/error:")


# ---- TAB 1: COACH CHAT ----
with tab_chat:
    st.markdown("#### Suggested Questions")
    q_cols = st.columns(3)
    for idx, q_text in enumerate(SUGGESTED_QUESTIONS):
        with q_cols[idx % 3]:
            if st.button(q_text, key=f"coach_sugg_{idx}", width="stretch"):
                _handle_coach_question(q_text)

    st.divider()
    st.markdown("#### Conversation")
    chats = get_coach_chats(limit=20)
    if not chats:
        st.info(
            "Ask any MBA placement question below or click a suggested question above to start.",
            icon=":material/chat:",
        )
    else:
        for ch in chats:
            with st.chat_message("user"):
                st.write(ch["question"])
                st.caption(f"{ch['created_at']}")
            with st.chat_message("assistant"):
                st.write(ch["response"])
                st.caption(f"Context used: {ch['context_summary']}")

    with st.form("coach_chat_form", clear_on_submit=True):
        user_q = st.text_input(
            "Ask your AI Career Coach",
            placeholder="e.g., What should I focus on during the next 30 days?",
        )
        send_q = st.form_submit_button(
            "Ask Career Coach",
            icon=":material/send:",
            type="primary",
            width="stretch",
        )
    if send_q:
        if len(user_q.strip()) < 4:
            st.error("Please enter a valid question.", icon=":material/error:")
        else:
            _handle_coach_question(user_q.strip())


# ---- TAB 2: 30-DAY LEARNING ROADMAP ----
with tab_roadmap:
    roadmap = get_latest_career_roadmap()

    top_l, top_r = st.columns([3, 1], vertical_alignment="center")
    with top_l:
        st.markdown("#### Personalized 30-Day Placement Roadmap")
        st.caption("Prioritizes your weakest assessed areas and missing modules from Agents 1–5.")
    with top_r:
        rm_btn_label = "Regenerate 30-Day Roadmap" if roadmap else "Generate 30-Day Roadmap"
        if st.button(rm_btn_label, icon=":material/route:", type="primary", width="stretch"):
            with st.status("Building your personalized 30-day roadmap...", expanded=True) as status_box:
                def _on_retry(msg: str) -> None:
                    status_box.write(msg)

                try:
                    plan = generate_30_day_roadmap(
                        profile=profile,
                        context_text=coach_ctx["context_text"],
                        status_callback=_on_retry,
                    )
                    days = plan.get("days", [])
                    if len(days) < 10:
                        raise RuntimeError("Generated roadmap was incomplete. Please try again.")
                    save_career_roadmap(
                        title=plan.get("title", "30-Day MBA Placement Roadmap"),
                        specialization=profile.get("specialization", "General Management"),
                        focus_summary=plan.get("focus_summary", ""),
                        tasks=days,
                    )
                    status_box.update(label="30-day roadmap saved!", state="complete", expanded=False)
                    st.rerun()
                except GeminiConfigError as exc:
                    status_box.update(label="API key configuration needed", state="error", expanded=False)
                    st.error(str(exc), icon=":material/key_off:")
                except RuntimeError as exc:
                    status_box.update(label="Gemini is temporarily unavailable", state="error", expanded=False)
                    st.error(str(exc), icon=":material/cloud_off:")
                except Exception:
                    status_box.update(label="Roadmap generation failed", state="error", expanded=False)
                    st.error("Unable to generate roadmap right now.", icon=":material/error:")

    if not roadmap:
        st.info(
            "No 30-day roadmap generated yet. Click **Generate 30-Day Roadmap** above to create your personalized plan.",
            icon=":material/calendar_month:",
        )
    else:
        tasks = roadmap.get("tasks", [])
        done_count = sum(1 for t in tasks if t["is_completed"])
        total_count = len(tasks) or 1

        with st.container(border=True):
            st.markdown(f"##### {roadmap['title']}")
            st.write(roadmap["focus_summary"])
            st.progress(done_count / total_count)
            st.caption(f"Progress: **{done_count} of {total_count} days completed** ({round(done_count * 100 / total_count)}%)")

        week_filter = st.segmented_control(
            "Filter Days",
            options=["All 30 Days", "Week 1 (1–7)", "Week 2 (8–14)", "Week 3 (15–21)", "Week 4 (22–30)"],
            default="Week 1 (1–7)",
        )

        bounds = {
            "All 30 Days": (1, 30),
            "Week 1 (1–7)": (1, 7),
            "Week 2 (8–14)": (8, 14),
            "Week 3 (15–21)": (15, 21),
            "Week 4 (22–30)": (22, 30),
        }
        low_d, high_d = bounds.get(week_filter or "All 30 Days", (1, 30))

        for t in tasks:
            if low_d <= int(t["day_number"]) <= high_d:
                with st.container(border=True):
                    c_chk, c_body = st.columns([0.4, 5], vertical_alignment="top")
                    with c_chk:
                        checked = st.checkbox(
                            f"Day {t['day_number']}",
                            value=bool(t["is_completed"]),
                            key=f"rm_task_{t['id']}",
                            label_visibility="collapsed",
                        )
                        if checked != bool(t["is_completed"]):
                            toggle_roadmap_task(t["id"], checked)
                            st.rerun()
                    with c_body:
                        h_l, h_r = st.columns([3, 1])
                        h_l.markdown(f"**Day {t['day_number']}: {t['objective']}**")
                        h_r.badge(f"{t['priority_area']} • {t['time_required']}", color="violet")
                        st.write(t["activity"])
                        st.caption(f"Expected outcome: {t['expected_outcome']}")


# ---- TAB 3 & TAB 4: CAREER PATHS, SKILL GUIDANCE & PLACEMENT STRATEGY ----
def _render_strategy_generator_banner() -> None:
    btn_txt = (
        "Refresh Career Paths, Skill Guide & Strategy"
        if cached_strategy
        else "Generate Career Paths, Skill Guide & Placement Strategy"
    )
    if st.button(btn_txt, icon=":material/auto_awesome:", type="primary", key="gen_strategy_btn"):
        with st.status("Synthesizing Career Paths, Skill Guide & Placement Strategy...", expanded=True) as status_box:
            def _on_retry(msg: str) -> None:
                status_box.write(msg)

            try:
                pack = generate_career_strategy_and_skills(
                    profile=profile,
                    context_text=coach_ctx["context_text"],
                    status_callback=_on_retry,
                )
                st.session_state["coach_strategy_cache"][fingerprint] = pack
                status_box.update(label="Strategy & guidance ready!", state="complete", expanded=False)
                st.rerun()
            except GeminiConfigError as exc:
                status_box.update(label="API key configuration needed", state="error", expanded=False)
                st.error(str(exc), icon=":material/key_off:")
            except RuntimeError as exc:
                status_box.update(label="Gemini is temporarily unavailable", state="error", expanded=False)
                st.error(str(exc), icon=":material/cloud_off:")
            except Exception:
                status_box.update(label="Generation failed", state="error", expanded=False)
                st.error("Unable to generate strategy right now.", icon=":material/error:")


with tab_careers:
    _render_strategy_generator_banner()
    if not cached_strategy:
        st.info(
            "Click the button above to generate personalized Career Path Recommendations and 6-Area Skill Guidance.",
            icon=":material/work:",
        )
    else:
        st.markdown("#### Suitable MBA Career Paths")
        for cp in cached_strategy.get("suitable_career_paths", []):
            src = cp.get("source_type", "AI-Suggested Career Path")
            src_color = "green" if "Actual" in src else "violet"
            with st.container(border=True):
                st.badge(f"{src} • {cp.get('specialization', '')}", color=src_color)
                st.markdown(f"**{cp.get('role_title', '')}**")
                st.write(cp.get("fit_reason", ""))

        st.markdown("#### Skill Improvement Guidance (With Practical Exercises)")
        skills_list = cached_strategy.get("skill_guidance", [])
        for idx in range(0, len(skills_list), 2):
            s_cols = st.columns(2)
            for offset, col in enumerate(s_cols):
                if idx + offset < len(skills_list):
                    sg = skills_list[idx + offset]
                    with col:
                        with st.container(border=True):
                            st.markdown(f"##### {sg.get('area', '')}")
                            st.caption(f"Current Status: {sg.get('current_status', 'Not Assessed')}")
                            st.write(sg.get("recommendation", ""))
                            st.info(f"**Exercise:** {sg.get('practical_exercise', '')}", icon=":material/fitness_center:")

with tab_strategy:
    if not cached_strategy:
        st.info(
            "Generate your Career Paths & Placement Strategy in the **Career Paths & Skills** tab (or click the button there) to view your full Placement Strategy here.",
            icon=":material/strategy:",
        )
    else:
        strat = cached_strategy.get("placement_strategy", {})
        c1, c2 = st.columns(2)
        with c1:
            with st.container(border=True):
                st.markdown("##### Target Job Roles")
                for item in strat.get("target_job_roles", []):
                    st.markdown(f"- {item}")
                st.divider()
                st.markdown("##### Industries & Company Types to Explore")
                st.caption("Exploratory guidance only — does not claim active hiring.")
                for item in strat.get("industries_to_explore", []):
                    st.markdown(f"- {item}")
        with c2:
            with st.container(border=True):
                st.markdown("##### Priority Skills to Improve")
                for item in strat.get("skills_to_improve", []):
                    st.markdown(f"- {item}")
                st.divider()
                st.markdown("##### Weekly Preparation Priorities")
                for item in strat.get("weekly_priorities", []):
                    st.markdown(f"- {item}")

        p1, p2 = st.columns(2)
        with p1:
            with st.container(border=True):
                st.markdown("##### Resume Preparation Plan")
                st.write(strat.get("resume_prep_plan", ""))
        with p2:
            with st.container(border=True):
                st.markdown("##### Interview Preparation Plan")
                st.write(strat.get("interview_prep_plan", ""))
