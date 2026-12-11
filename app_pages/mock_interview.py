"""Agent 3 — AI Mock Interviewer page for PlaceMate AI."""

from __future__ import annotations

import json
from typing import Any

import streamlit as st

from utils.ai_helper import GeminiConfigError, get_api_key_status
from utils.db_helper import (
    MBA_SPECIALIZATIONS,
    get_interview_sessions,
    get_job_matches,
    get_resume_analyses,
    get_student_profile,
    save_interview_session,
)
from utils.interview_agent import (
    INTERVIEW_TYPES,
    evaluate_interview_session,
    generate_next_interview_question,
)
from utils.ui_helper import render_page_header


def _render_evaluation(
    company_name: str,
    job_position: str,
    interview_type: str,
    evaluation: dict[str, Any],
    session_id: int | None = None,
) -> None:
    """Render the Agent 3 post-interview evaluation report."""
    overall = int(evaluation.get("overall_score", 0))
    comm = int(evaluation.get("communication_score", 0))
    tech = int(evaluation.get("technical_knowledge_score", 0))
    rel = int(evaluation.get("relevance_score", 0))

    with st.container(border=True):
        header_text = f"#### Interview Evaluation: {job_position} at {company_name} ({interview_type})"
        if session_id is not None:
            st.caption(f"Saved Session ID: #{session_id}")
        st.markdown(header_text)

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Overall Score", f"{overall}/100")
        k2.metric("Communication (Written)", f"{comm}/100")
        k3.metric("Technical Knowledge", f"{tech}/100")
        k4.metric("Relevance", f"{rel}/100")

    a1, a2 = st.columns(2)
    with a1:
        with st.container(border=True):
            st.markdown("##### Confidence & Clarity (Written Responses)")
            st.write(evaluation.get("confidence_and_clarity_assessment", ""))
    with a2:
        with st.container(border=True):
            st.markdown("##### STAR Framework Assessment")
            st.write(evaluation.get("star_framework_assessment", ""))

    s_col, w_col = st.columns(2)
    with s_col:
        with st.container(border=True):
            st.markdown("##### Strengths")
            for item in evaluation.get("strengths", []):
                st.markdown(f"- :green[:material/check_circle:] {item}")
    with w_col:
        with st.container(border=True):
            st.markdown("##### Weaknesses")
            for item in evaluation.get("weaknesses", []):
                st.markdown(f"- :orange[:material/warning:] {item}")

    with st.container(border=True):
        st.markdown("##### Improvement Recommendations")
        for item in evaluation.get("improvement_recommendations", []):
            st.markdown(f"- {item}")


def _finish_and_evaluate(state: dict[str, Any]) -> None:
    """Evaluate all answered Q&As in the active session and persist to SQLite."""
    qa_history = state.get("qa_history", [])
    if not qa_history:
        st.warning("Please submit at least one answer before ending the interview.")
        return

    with st.status("Agent 3 is evaluating your interview responses...", expanded=True) as status_box:
        def _on_retry(msg: str) -> None:
            status_box.write(msg)

        try:
            evaluation = evaluate_interview_session(
                resume_record=state.get("resume_record"),
                job_match_record=state.get("job_match_record"),
                company_name=state["company_name"],
                job_position=state["job_position"],
                specialization=state["specialization"],
                interview_type=state["interview_type"],
                qa_history=qa_history,
                status_callback=_on_retry,
            )
            if not isinstance(evaluation, dict) or "overall_score" not in evaluation:
                raise RuntimeError("AI evaluation was incomplete. Please try again.")

            resume_name = (
                state["resume_record"]["resume_name"]
                if state.get("resume_record")
                else "Not Selected"
            )
            job_match_id = (
                state["job_match_record"]["id"]
                if state.get("job_match_record")
                else None
            )
            session_id = save_interview_session(
                role_title=state["job_position"],
                round_type=state["interview_type"],
                specialization=state["specialization"],
                company_name=state["company_name"],
                resume_name=resume_name,
                job_match_id=job_match_id,
                questions=[item["question"] for item in qa_history],
                answers=[item["answer"] for item in qa_history],
                evaluation=evaluation,
            )
            state["evaluation"] = evaluation
            state["session_id"] = session_id
            state["active"] = False
            status_box.update(
                label=f"Interview evaluated and saved (Session #{session_id})!",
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
            status_box.update(label="Evaluation could not be completed", state="error", expanded=False)
            st.error(
                "Something went wrong while evaluating the interview. Please try again.",
                icon=":material/error:",
            )


# ---- Page Header ----
render_page_header(
    subtitle="Practice adaptive, one-question-at-a-time MBA campus interviews personalized from Agent 1 & Agent 2.",
    badge_text="Agent 3 • Interview Preparation Agent",
    badge_icon=":material/record_voice_over:",
)

api_status = get_api_key_status()
if not api_status["configured"]:
    st.warning(
        str(api_status["message"]),
        icon=":material/key_off:",
        title="Gemini API Key Required",
    )

if "mock_interview_state" not in st.session_state:
    st.session_state["mock_interview_state"] = None

mi_state = st.session_state["mock_interview_state"]

# ---- 1. Interview Setup (shown when no session is active and no evaluation is displayed) ----
if mi_state is None:
    saved_resumes = get_resume_analyses(limit=20, include_sample=False)
    saved_matches = get_job_matches(limit=20, include_sample=False)
    profile = get_student_profile()

    if not saved_resumes or not saved_matches:
        st.info(
            "For the best personalized interview, run **Agent 1 (Resume Analyzer)** and **Agent 2 (Job Matcher)** first. "
            "You can also start right away using custom company and role details below.",
            icon=":material/tips_and_updates:",
        )

    with st.container(border=True):
        st.markdown("#### Interview Setup")

        c1, c2 = st.columns(2)
        with c1:
            resume_map: dict[str, dict[str, Any] | None] = {"None (Use general profile)": None}
            for r in saved_resumes:
                label = f"{r['resume_name']} — {r['target_role']} ({r['ats_score']}/100)"
                resume_map[label] = r
            selected_resume_label = st.selectbox(
                "Select Analyzed Resume (Agent 1)",
                options=list(resume_map.keys()),
            )
            selected_resume = resume_map[selected_resume_label]

        with c2:
            match_map: dict[str, dict[str, Any] | None] = {"None (Enter company & role manually)": None}
            for m in saved_matches:
                label = f"{m['job_title']} at {m['company_name']} ({m['match_score']}% match)"
                match_map[label] = m
            selected_match_label = st.selectbox(
                "Select Analyzed Job Match (Agent 2)",
                options=list(match_map.keys()),
            )
            selected_match = match_map[selected_match_label]

        default_company = selected_match["company_name"] if selected_match else ""
        default_role = (
            selected_match["job_title"]
            if selected_match
            else profile.get("target_role", "")
        )
        default_spec = (
            selected_match["specialization"]
            if selected_match
            else profile.get("specialization", MBA_SPECIALIZATIONS[0])
        )
        spec_index = (
            MBA_SPECIALIZATIONS.index(default_spec)
            if default_spec in MBA_SPECIALIZATIONS
            else 0
        )

        r2_c1, r2_c2, r2_c3 = st.columns(3)
        with r2_c1:
            company_name = st.text_input(
                "Company Name",
                value=default_company,
                placeholder="e.g., Deloitte, Tata Motors",
            )
        with r2_c2:
            job_position = st.text_input(
                "Job Position",
                value=default_role,
                placeholder="e.g., Management Trainee",
            )
        with r2_c3:
            specialization = st.selectbox(
                "MBA Specialization",
                options=MBA_SPECIALIZATIONS,
                index=spec_index,
                key="mi_specialization",
            )

        r3_c1, r3_c2 = st.columns([2, 1])
        with r3_c1:
            interview_type = st.selectbox(
                "Interview Type",
                options=INTERVIEW_TYPES,
            )
        with r3_c2:
            total_questions = st.slider(
                "Number of Questions",
                min_value=3,
                max_value=7,
                value=5,
            )

        start_clicked = st.button(
            "Start Mock Interview",
            icon=":material/play_arrow:",
            type="primary",
            width="stretch",
        )

    if start_clicked:
        if not company_name.strip() or not job_position.strip():
            st.error("Please enter both Company Name and Job Position.", icon=":material/error:")
        else:
            with st.status("Agent 3 is preparing your first personalized question...", expanded=True) as status_box:
                def _on_retry(msg: str) -> None:
                    status_box.write(msg)

                try:
                    q1 = generate_next_interview_question(
                        resume_record=selected_resume,
                        job_match_record=selected_match,
                        company_name=company_name.strip(),
                        job_position=job_position.strip(),
                        specialization=specialization,
                        interview_type=interview_type,
                        qa_history=[],
                        question_number=1,
                        total_questions=total_questions,
                        status_callback=_on_retry,
                    )
                    st.session_state["mock_interview_state"] = {
                        "active": True,
                        "resume_record": selected_resume,
                        "job_match_record": selected_match,
                        "company_name": company_name.strip(),
                        "job_position": job_position.strip(),
                        "specialization": specialization,
                        "interview_type": interview_type,
                        "total_questions": total_questions,
                        "current_q_num": 1,
                        "current_question": q1,
                        "current_answered": False,
                        "qa_history": [],
                        "evaluation": None,
                        "session_id": None,
                    }
                    status_box.update(label="Interview started!", state="complete", expanded=False)
                    st.rerun()
                except GeminiConfigError as exc:
                    status_box.update(label="API key configuration needed", state="error", expanded=False)
                    st.error(str(exc), icon=":material/key_off:")
                except RuntimeError as exc:
                    status_box.update(label="Gemini is temporarily unavailable", state="error", expanded=False)
                    st.error(str(exc), icon=":material/cloud_off:")
                except Exception:
                    status_box.update(label="Could not start interview", state="error", expanded=False)
                    st.error("Unable to generate the first question. Please try again.", icon=":material/error:")

# ---- 2. Active Interview Experience ----
elif mi_state.get("active"):
    q_num = mi_state["current_q_num"]
    total_q = mi_state["total_questions"]
    curr_q = mi_state["current_question"]

    # Progress Bar
    with st.container(border=True):
        p_col1, p_col2 = st.columns([3, 1], vertical_alignment="center")
        with p_col1:
            st.markdown(
                f"**{mi_state['job_position']} at {mi_state['company_name']}** • {mi_state['interview_type']} ({mi_state['specialization']})"
            )
            st.progress(q_num / total_q)
        with p_col2:
            st.metric("Progress", f"Q{q_num} of {total_q}")

    # Current Question Card
    with st.container(border=True):
        q_header_l, q_header_r = st.columns([4, 1], vertical_alignment="center")
        with q_header_l:
            st.markdown(f"#### Question {q_num}")
        with q_header_r:
            if curr_q.get("is_follow_up"):
                st.badge("Follow-up", icon=":material/subdirectory_arrow_right:", color="violet")
        st.markdown(f"### {curr_q.get('question_text', '')}")
        if curr_q.get("question_focus"):
            st.caption(f"Focus: {curr_q['question_focus']}")

        if not mi_state["current_answered"]:
            answer_text = st.text_area(
                "Your Answer",
                key=f"mi_answer_{q_num}",
                placeholder="Type your structured response here (use STAR for behavioral questions)...",
                height=160,
            )
            b1, b2 = st.columns([2, 1])
            with b1:
                submit_ans = st.button(
                    "Submit Answer",
                    icon=":material/send:",
                    type="primary",
                    width="stretch",
                )
            with b2:
                end_early = st.button(
                    "End Interview",
                    icon=":material/stop_circle:",
                    width="stretch",
                    disabled=len(mi_state["qa_history"]) == 0,
                )

            if submit_ans:
                if len(answer_text.strip()) < 10:
                    st.error("Please write a more complete answer (at least 10 characters).", icon=":material/error:")
                else:
                    mi_state["qa_history"].append(
                        {
                            "question": curr_q.get("question_text", ""),
                            "answer": answer_text.strip(),
                        }
                    )
                    mi_state["current_answered"] = True
                    st.rerun()

            if end_early:
                _finish_and_evaluate(mi_state)
                if not mi_state.get("active"):
                    st.rerun()
        else:
            st.success("Answer recorded!", icon=":material/check_circle:")
            st.markdown(f"**Your Answer:** {mi_state['qa_history'][-1]['answer']}")

            n_col1, n_col2 = st.columns(2)
            with n_col1:
                if q_num < total_q:
                    if st.button(
                        "Next Question",
                        icon=":material/arrow_forward:",
                        type="primary",
                        width="stretch",
                    ):
                        with st.status("Agent 3 is generating your next adaptive question...", expanded=True) as status_box:
                            def _on_retry(msg: str) -> None:
                                status_box.write(msg)

                            try:
                                next_q = generate_next_interview_question(
                                    resume_record=mi_state.get("resume_record"),
                                    job_match_record=mi_state.get("job_match_record"),
                                    company_name=mi_state["company_name"],
                                    job_position=mi_state["job_position"],
                                    specialization=mi_state["specialization"],
                                    interview_type=mi_state["interview_type"],
                                    qa_history=mi_state["qa_history"],
                                    question_number=q_num + 1,
                                    total_questions=total_q,
                                    status_callback=_on_retry,
                                )
                                mi_state["current_q_num"] = q_num + 1
                                mi_state["current_question"] = next_q
                                mi_state["current_answered"] = False
                                status_box.update(label="Next question ready!", state="complete", expanded=False)
                                st.rerun()
                            except GeminiConfigError as exc:
                                status_box.update(label="API key configuration needed", state="error", expanded=False)
                                st.error(str(exc), icon=":material/key_off:")
                            except RuntimeError as exc:
                                status_box.update(label="Gemini is temporarily unavailable", state="error", expanded=False)
                                st.error(str(exc), icon=":material/cloud_off:")
                            except Exception:
                                status_box.update(label="Could not generate next question", state="error", expanded=False)
                                st.error("Unable to generate the next question. Please try again.", icon=":material/error:")
                else:
                    if st.button(
                        "Finish & Evaluate Interview",
                        icon=":material/fact_check:",
                        type="primary",
                        width="stretch",
                    ):
                        _finish_and_evaluate(mi_state)
                        if not mi_state.get("active"):
                            st.rerun()
            with n_col2:
                if st.button(
                    "End Interview",
                    icon=":material/stop_circle:",
                    width="stretch",
                ):
                    _finish_and_evaluate(mi_state)
                    if not mi_state.get("active"):
                        st.rerun()

    # Previous Q&As
    past_items = mi_state["qa_history"][:-1] if mi_state["current_answered"] else mi_state["qa_history"]
    if past_items:
        st.markdown("#### Previous Questions & Answers")
        for idx, item in enumerate(past_items, start=1):
            with st.expander(f"Q{idx}: {item['question']}", expanded=False):
                st.write(item["answer"])

# ---- 3. Post-Interview Evaluation View ----
else:
    if mi_state.get("evaluation"):
        _render_evaluation(
            company_name=mi_state["company_name"],
            job_position=mi_state["job_position"],
            interview_type=mi_state["interview_type"],
            evaluation=mi_state["evaluation"],
            session_id=mi_state.get("session_id"),
        )
        with st.expander("View Full Interview Transcript"):
            for idx, item in enumerate(mi_state["qa_history"], start=1):
                st.markdown(f"**Q{idx}. {item['question']}**")
                st.write(item["answer"])
                st.divider()

    if st.button("Start New Mock Interview", icon=":material/refresh:", type="primary"):
        st.session_state["mock_interview_state"] = None
        st.rerun()

# ---- 4. Saved Interview History ----
st.divider()
st.markdown("#### Saved Mock Interview History")
history = get_interview_sessions(limit=5, include_sample=False)
if not history:
    st.caption("No completed mock interviews saved yet.")
else:
    for item in history:
        company_label = f" at {item['company_name']}" if item.get("company_name") else ""
        with st.expander(
            f"Session #{item['id']} — {item['role_title']}{company_label} ({item['round_type']}) | Score: {item['overall_score']}/100 ({item['created_at']})"
        ):
            raw_eval = item.get("raw_evaluation", "")
            if raw_eval:
                try:
                    parsed_eval = json.loads(raw_eval)
                    _render_evaluation(
                        company_name=item.get("company_name") or "-",
                        job_position=item["role_title"],
                        interview_type=item["round_type"],
                        evaluation=parsed_eval,
                        session_id=item["id"],
                    )
                except Exception:
                    st.write(item["feedback_summary"])
            else:
                st.write(item["feedback_summary"])

            try:
                qs = json.loads(item.get("questions_json", "[]"))
                ans = json.loads(item.get("answers_json", "[]"))
                if qs and ans:
                    st.markdown("**Transcript**")
                    for idx, (q, a) in enumerate(zip(qs, ans), start=1):
                        st.markdown(f"**Q{idx}.** {q}")
                        st.caption(f"Answer: {a}")
            except Exception:
                pass
