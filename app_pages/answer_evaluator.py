"""Agent 4 — AI Answer Evaluator page for PlaceMate AI."""

from __future__ import annotations

import json
from typing import Any

import streamlit as st

from utils.ai_helper import GeminiConfigError, get_api_key_status
from utils.answer_evaluator_agent import (
    EVALUATION_CATEGORIES,
    evaluate_single_answer,
    format_answer_evaluation_markdown,
)
from utils.db_helper import (
    get_answer_evaluations,
    get_interview_sessions,
    save_answer_evaluation,
)
from utils.pdf_helper import markdown_report_to_pdf_bytes
from utils.ui_helper import render_page_header


def _map_round_type_to_category(round_type: str) -> str:
    """Map an Agent 3 round_type string to one of Agent 4's 5 categories."""
    lower = round_type.lower()
    for cat in EVALUATION_CATEGORIES:
        if cat.lower() in lower:
            return cat
    return "HR"


def _render_evaluation_results(
    question: str,
    original_answer: str,
    category: str,
    evaluation: dict[str, Any],
    evaluation_id: int | None = None,
) -> None:
    """Render the full Agent 4 evaluation dashboard."""
    overall = int(evaluation.get("overall_score", 0))
    rel = int(evaluation.get("relevance_score", 0))
    struct = int(evaluation.get("structure_score", 0))
    clar = int(evaluation.get("clarity_score", 0))
    pract = int(evaluation.get("practical_knowledge_score", 0))
    star_app = bool(evaluation.get("star_applicable", False))
    star_score = int(evaluation.get("star_overall_score", 0))

    # Top Score & Download Bar
    with st.container(border=True):
        top_l, top_r = st.columns([4, 1], vertical_alignment="center")
        with top_l:
            if evaluation_id is not None:
                st.caption(f"Saved Evaluation ID: #{evaluation_id} • Category: {category}")
            else:
                st.caption(f"Category: {category}")
            st.markdown("#### Answer Evaluation Scorecard")
        with top_r:
            report_md = format_answer_evaluation_markdown(
                question=question,
                original_answer=original_answer,
                category=category,
                evaluation=evaluation,
                evaluation_id=evaluation_id,
            )
            report_pdf = markdown_report_to_pdf_bytes(report_md)
            st.download_button(
                label="Download PDF Report",
                data=report_pdf,
                file_name=f"PlaceMate_Answer_Eval_{category.replace(' ', '_')}.pdf",
                mime="application/pdf",
                icon=":material/download:",
                width="stretch",
            )

        score_items = [
            ("Overall Score", overall),
            ("Relevance", rel),
            ("Structure", struct),
            ("Clarity", clar),
            ("Practical / Tech", pract),
        ]
        if star_app:
            score_items.append(("STAR Score", star_score))

        cols = st.columns(len(score_items))
        for col, (label, val) in zip(cols, score_items):
            with col:
                st.metric(label=label, value=f"{val}/100")
                st.progress(min(max(val, 0), 100) / 100)

    # 8-Parameter Detailed Assessment
    st.markdown("#### Detailed Evaluation (8 Parameters)")
    params = [
        ("Relevance to Question", evaluation.get("relevance_feedback", "")),
        ("Answer Structure", evaluation.get("structure_feedback", "")),
        ("Clarity & Communication", evaluation.get("clarity_communication_feedback", "")),
        ("Logical Thinking", evaluation.get("logical_thinking_feedback", "")),
        ("Practical Understanding", evaluation.get("practical_understanding_feedback", "")),
        ("Professional Language", evaluation.get("professional_language_feedback", "")),
        ("Use of Examples", evaluation.get("examples_usage_feedback", "")),
        ("Written Confidence & Tone", evaluation.get("written_confidence_feedback", "")),
    ]
    for idx in range(0, len(params), 2):
        p_cols = st.columns(2)
        for offset, col in enumerate(p_cols):
            if idx + offset < len(params):
                title, body = params[idx + offset]
                with col:
                    with st.container(border=True):
                        st.markdown(f"**{title}**")
                        st.caption(body)

    # STAR Framework Analysis
    star = evaluation.get("star_analysis", {})
    st.markdown("#### STAR Framework Analysis")
    if star_app:
        star_parts = [
            ("Situation", star.get("situation_score", 0), star.get("situation_feedback", "")),
            ("Task", star.get("task_score", 0), star.get("task_feedback", "")),
            ("Action", star.get("action_score", 0), star.get("action_feedback", "")),
            ("Result", star.get("result_score", 0), star.get("result_feedback", "")),
        ]
        s_cols = st.columns(4)
        for col, (name, sc, fb) in zip(s_cols, star_parts):
            sc_int = int(sc)
            with col:
                with st.container(border=True):
                    st.metric(label=name, value=f"{sc_int}/100")
                    st.progress(min(max(sc_int, 0), 100) / 100)
                    st.caption(fb)
        missing_star = star.get("missing_star_components", [])
        if missing_star and missing_star != ["None"]:
            st.warning(
                f"**Missing STAR Components:** {', '.join(missing_star)}",
                icon=":material/warning:",
            )
    else:
        with st.container(border=True):
            st.info(
                "STAR is not required for this question type. Use the recommended structure below instead.",
                icon=":material/account_tree:",
            )
            st.write(
                star.get("alternative_structure_note")
                or evaluation.get("suggested_answer_structure", "")
            )

    # Strengths & Weaknesses
    st.markdown("#### Strengths & Weaknesses")
    sw1, sw2 = st.columns(2)
    with sw1:
        with st.container(border=True):
            st.markdown("##### What You Did Well")
            for item in evaluation.get("what_did_well", []):
                st.markdown(f"- :green[:material/check_circle:] {item}")
    with sw2:
        with st.container(border=True):
            st.markdown("##### Weak Points & Missing Elements")
            for item in evaluation.get("weak_points", []):
                st.markdown(f"- :orange[:material/warning:] {item}")
            for item in evaluation.get("what_was_missing", []):
                st.markdown(f"- :red[:material/remove_circle_outline:] Missing: {item}")

    # Improvement Suggestions
    st.markdown("#### Actionable Improvement Suggestions")
    imp1, imp2 = st.columns(2)
    with imp1:
        with st.container(border=True):
            st.markdown("##### How to Improve")
            for item in evaluation.get("how_to_improve", []):
                st.markdown(f"- {item}")
            st.divider()
            st.markdown("##### Points to Consider Adding")
            for item in evaluation.get("points_to_consider_adding", []):
                st.markdown(f"- {item}")
    with imp2:
        with st.container(border=True):
            st.markdown("##### Better Opening Sentence")
            st.info(evaluation.get("better_opening_sentence", ""), icon=":material/format_quote:")
            st.markdown("##### Suggested Answer Structure")
            st.write(evaluation.get("suggested_answer_structure", ""))
            verbs = evaluation.get("stronger_action_verbs", [])
            if verbs:
                st.markdown("**Stronger Action Verbs:** " + " • ".join(f"`{v}`" for v in verbs))

    # Expandable AI-Improved Sample Answer
    with st.expander(
        "View AI-Improved Sample Answer (Preserving Your Original Facts)",
        expanded=True,
    ):
        st.caption(
            "Labelled as an AI-improved sample answer based strictly on the facts you provided. "
            "Replace any bracketed placeholders like [Add your metric] with your real numbers."
        )
        st.success(evaluation.get("improved_sample_answer", ""), icon=":material/auto_fix_high:")


# ---- Page Header ----
render_page_header(
    subtitle="Evaluate any interview answer manually or pull a real Q&A from your Agent 3 Mock Interview for deep STAR and clarity coaching.",
    badge_text="Agent 4 • Answer Evaluation Agent",
    badge_icon=":material/fact_check:",
)

api_status = get_api_key_status()
if not api_status["configured"]:
    st.warning(
        str(api_status["message"]),
        icon=":material/key_off:",
        title="Gemini API Key Required",
    )

# ---- Input Mode Selection ----
mode = st.segmented_control(
    "Choose Evaluation Mode",
    options=[
        "Option A: Manual Evaluation",
        "Option B: From Previous Mock Interview (Agent 3)",
    ],
    default="Option A: Manual Evaluation",
)

selected_session_id: int | None = None
question_to_eval = ""
answer_to_eval = ""
category_to_eval = EVALUATION_CATEGORIES[0]
context_note = ""
ready_to_evaluate = False

if mode == "Option A: Manual Evaluation":
    with st.container(border=True):
        st.markdown("#### Option A — Manual Answer Evaluation")
        category_to_eval = st.selectbox(
            "Interview Category",
            options=EVALUATION_CATEGORIES,
            key="ae_manual_category",
        )
        question_to_eval = st.text_input(
            "Interview Question",
            placeholder="e.g., Tell me about a time you led a team through a tight deadline.",
            key="ae_manual_question",
        )
        answer_to_eval = st.text_area(
            "Your Answer",
            placeholder="Paste or type your interview answer here...",
            height=180,
            key="ae_manual_answer",
        )
        ready_to_evaluate = True
else:
    sessions = get_interview_sessions(limit=20, include_sample=False)
    if not sessions:
        with st.container(border=True):
            st.info(
                "No completed Agent 3 mock interview sessions found yet. Complete at least one mock interview in **AI Mock Interview** first, or switch to **Option A: Manual Evaluation**.",
                icon=":material/record_voice_over:",
                title="No Saved Mock Interviews Found",
            )
            if st.button("Go to AI Mock Interview", icon=":material/arrow_forward:", type="primary"):
                st.switch_page("app_pages/mock_interview.py")
    else:
        session_map = {
            f"Session #{s['id']} — {s['role_title']} at {s.get('company_name') or 'Company'} ({s['round_type']} | {s['overall_score']}/100)": s
            for s in sessions
        }
        chosen_session_label = st.selectbox(
            "Select Completed Interview (from Agent 3)",
            options=list(session_map.keys()),
        )
        chosen_session = session_map[chosen_session_label]
        selected_session_id = int(chosen_session["id"])

        try:
            questions_list = json.loads(chosen_session.get("questions_json", "[]"))
            answers_list = json.loads(chosen_session.get("answers_json", "[]"))
        except json.JSONDecodeError:
            questions_list, answers_list = [], []

        qa_pairs = list(zip(questions_list, answers_list))
        if not qa_pairs:
            st.warning(
                "This interview session does not contain saved question-answer pairs.",
                icon=":material/warning:",
            )
        else:
            pair_labels = [
                f"Q{idx}: {q[:95]}{'...' if len(q) > 95 else ''}"
                for idx, (q, _) in enumerate(qa_pairs, start=1)
            ]
            chosen_pair_label = st.selectbox(
                "Select Question & Answer Pair to Evaluate",
                options=pair_labels,
            )
            pair_idx = pair_labels.index(chosen_pair_label)
            question_to_eval, answer_to_eval = qa_pairs[pair_idx]
            category_to_eval = _map_round_type_to_category(chosen_session.get("round_type", "HR"))
            context_note = (
                f"Role: {chosen_session.get('role_title', '')}, "
                f"Company: {chosen_session.get('company_name', '')}, "
                f"Specialization: {chosen_session.get('specialization', '')}"
            )
            ready_to_evaluate = True

            with st.container(border=True):
                st.markdown("##### Retrieved from Agent 3 (No re-typing needed)")
                st.markdown(f"**Category:** {category_to_eval} • **Role:** {chosen_session.get('role_title', '-')}")
                st.markdown(f"**Question:** {question_to_eval}")
                st.markdown("**Your Saved Answer:**")
                st.write(answer_to_eval)

if ready_to_evaluate:
    evaluate_clicked = st.button(
        "Evaluate Answer",
        icon=":material/fact_check:",
        type="primary",
        width="stretch",
    )

    if evaluate_clicked:
        if len(question_to_eval.strip()) < 5:
            st.error("Please enter a valid interview question (at least 5 characters).", icon=":material/error:")
        elif len(answer_to_eval.strip()) < 15:
            st.error("Please enter a more complete answer (at least 15 characters).", icon=":material/error:")
        else:
            with st.status("Agent 4 is evaluating your answer with Google Gemini...", expanded=True) as status_box:
                def _on_retry(msg: str) -> None:
                    status_box.write(msg)

                try:
                    eval_result = evaluate_single_answer(
                        question=question_to_eval.strip(),
                        answer=answer_to_eval.strip(),
                        category=category_to_eval,
                        context_note=context_note,
                        status_callback=_on_retry,
                    )
                    if not isinstance(eval_result, dict) or "overall_score" not in eval_result:
                        raise RuntimeError("AI evaluation response was incomplete. Please try again.")

                    eval_id = save_answer_evaluation(
                        question=question_to_eval.strip(),
                        original_answer=answer_to_eval.strip(),
                        category=category_to_eval,
                        evaluation=eval_result,
                        interview_session_id=selected_session_id,
                    )
                    st.session_state["latest_answer_evaluation"] = {
                        "evaluation_id": eval_id,
                        "question": question_to_eval.strip(),
                        "original_answer": answer_to_eval.strip(),
                        "category": category_to_eval,
                        "evaluation": eval_result,
                    }
                    status_box.update(
                        label=f"Evaluation complete and saved (Evaluation #{eval_id})!",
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
                        "Something went wrong while evaluating your answer. Please try again.",
                        icon=":material/error:",
                    )

# Display latest evaluation
if "latest_answer_evaluation" in st.session_state:
    st.divider()
    latest = st.session_state["latest_answer_evaluation"]
    _render_evaluation_results(
        question=latest["question"],
        original_answer=latest["original_answer"],
        category=latest["category"],
        evaluation=latest["evaluation"],
        evaluation_id=latest["evaluation_id"],
    )

# ---- Saved Evaluation History ----
st.divider()
st.markdown("#### Saved Answer Evaluation History")
history = get_answer_evaluations(limit=10)
if not history:
    st.caption("No answer evaluations saved yet.")
else:
    for item in history:
        session_tag = (
            f" • From Interview #{item['interview_session_id']}"
            if item.get("interview_session_id")
            else ""
        )
        q_preview = item["question"][:70] + ("..." if len(item["question"]) > 70 else "")
        with st.expander(
            f"Eval #{item['id']} ({item['category']}{session_tag}) — {item['overall_score']}/100 | {q_preview} ({item['created_at']})"
        ):
            try:
                parsed_eval = json.loads(item["raw_evaluation"])
                _render_evaluation_results(
                    question=item["question"],
                    original_answer=item["original_answer"],
                    category=item["category"],
                    evaluation=parsed_eval,
                    evaluation_id=item["id"],
                )
            except Exception:
                st.write(f"**Question:** {item['question']}")
                st.write(f"**Original Answer:** {item['original_answer']}")
                st.write(f"**Improved Sample Answer:** {item['improved_answer']}")
