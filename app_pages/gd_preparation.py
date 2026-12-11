"""Agent 5 — AI Group Discussion (GD) Preparation page for PlaceMate AI."""

from __future__ import annotations

import json
from typing import Any

import streamlit as st

from utils.ai_helper import GeminiConfigError, get_api_key_status
from utils.db_helper import get_gd_sessions, save_gd_session
from utils.gd_agent import (
    AI_PARTICIPANTS,
    GD_CATEGORIES,
    GD_DIFFICULTIES,
    evaluate_gd_session,
    format_gd_report_markdown,
    generate_gd_topic,
    run_gd_round,
)
from utils.pdf_helper import markdown_report_to_pdf_bytes
from utils.ui_helper import render_page_header

DURATION_OPTIONS = {
    "Short (3 Rounds • ~5 mins)": 3,
    "Standard (4 Rounds • ~8 mins)": 4,
    "Extended (5 Rounds • ~10 mins)": 5,
}


def _render_gd_evaluation(
    topic: str,
    category: str,
    difficulty: str,
    evaluation: dict[str, Any],
    transcript: list[dict[str, Any]],
    session_id: int | None = None,
) -> None:
    """Render post-GD scorecards, qualitative checks, recommendations, and download."""
    with st.container(border=True):
        top_l, top_r = st.columns([4, 1], vertical_alignment="center")
        with top_l:
            if session_id is not None:
                st.caption(f"Saved GD Session #{session_id} • {category} ({difficulty})")
            else:
                st.caption(f"{category} ({difficulty})")
            st.markdown(f"#### GD Evaluation: {topic}")
        with top_r:
            report_md = format_gd_report_markdown(
                topic=topic,
                category=category,
                difficulty=difficulty,
                evaluation=evaluation,
                transcript=transcript,
                session_id=session_id,
            )
            report_pdf = markdown_report_to_pdf_bytes(report_md)
            st.download_button(
                label="Download PDF Report",
                data=report_pdf,
                file_name=f"PlaceMate_GD_Report_{category.replace(' ', '_')}.pdf",
                mime="application/pdf",
                icon=":material/download:",
                width="stretch",
            )

        scores = [
            ("Overall GD", evaluation.get("overall_gd_score", 0)),
            ("Communication", evaluation.get("communication_clarity_score", 0)),
            ("Content Quality", evaluation.get("content_quality_score", 0)),
            ("Logical Thinking", evaluation.get("logical_thinking_score", 0)),
            ("Leadership", evaluation.get("leadership_initiative_score", 0)),
            ("Collaboration", evaluation.get("team_collaboration_score", 0)),
            ("Topic Relevance", evaluation.get("relevance_to_topic_score", 0)),
        ]
        row1 = st.columns(4)
        for col, (label, val) in zip(row1, scores[:4]):
            v = int(val)
            with col:
                st.metric(label, f"{v}/100")
                st.progress(min(max(v, 0), 100) / 100)

        row2 = st.columns(3)
        for col, (label, val) in zip(row2, scores[4:]):
            v = int(val)
            with col:
                st.metric(label, f"{v}/100")
                st.progress(min(max(v, 0), 100) / 100)

    # Qualitative Indicators
    with st.container(border=True):
        st.markdown("#### Participation & Reasoning Checklist (Text-Based)")
        st.write(evaluation.get("qualitative_summary", ""))
        checks = [
            ("Introduced useful points", bool(evaluation.get("introduced_useful_points", False)), True),
            ("Supported with examples", bool(evaluation.get("supported_with_examples", False)), True),
            ("Acknowledged other viewpoints", bool(evaluation.get("acknowledged_other_viewpoints", False)), True),
            ("Contributed meaningfully", bool(evaluation.get("contributed_meaningfully", False)), True),
            ("Demonstrated balanced thinking", bool(evaluation.get("demonstrated_balanced_thinking", False)), True),
            ("Avoided repeating points", not bool(evaluation.get("repeated_points", False)), True),
        ]
        c_cols = st.columns(3)
        for idx, (label, passed, _) in enumerate(checks):
            with c_cols[idx % 3]:
                if passed:
                    st.markdown(f":green[:material/check_circle:] {label}")
                else:
                    st.markdown(f":orange[:material/info:] Needs work: {label}")

    # Strengths, Weaknesses, Missed Opportunities, Better Arguments
    sw1, sw2 = st.columns(2)
    with sw1:
        with st.container(border=True):
            st.markdown("##### Top Strengths")
            for item in evaluation.get("top_strengths", []):
                st.markdown(f"- :green[:material/check_circle:] {item}")
            st.divider()
            st.markdown("##### Better Arguments to Introduce")
            for item in evaluation.get("better_arguments", []):
                st.markdown(f"- {item}")
    with sw2:
        with st.container(border=True):
            st.markdown("##### Weaknesses")
            for item in evaluation.get("weaknesses", []):
                st.markdown(f"- :orange[:material/warning:] {item}")
            st.divider()
            st.markdown("##### Missed Opportunities")
            for item in evaluation.get("missed_opportunities", []):
                st.markdown(f"- {item}")

    # Coaching Tips & 3 Practical Exercises
    tip1, tip2 = st.columns(2)
    with tip1:
        with st.container(border=True):
            st.markdown("##### Participation & Leadership Tips")
            for item in evaluation.get("participation_suggestions", []):
                st.markdown(f"- {item}")
            for item in evaluation.get("leadership_collaboration_tips", []):
                st.markdown(f"- {item}")
    with tip2:
        with st.container(border=True):
            st.markdown("##### 3 Practical Exercises for Improvement")
            for idx, ex in enumerate(evaluation.get("practical_exercises", [])[:3], start=1):
                st.markdown(f"**{idx}.** {ex}")


def _finish_and_evaluate_gd(gd_state: dict[str, Any]) -> None:
    """Evaluate the active GD session and persist it to SQLite."""
    student_turns = [t for t in gd_state["transcript"] if t.get("role") == "student"]
    if not student_turns:
        st.warning("Please submit at least one contribution before finishing the Group Discussion.")
        return

    with st.status("AI GD Moderator & Evaluator are reviewing your contributions...", expanded=True) as status_box:
        def _on_retry(msg: str) -> None:
            status_box.write(msg)

        try:
            evaluation = evaluate_gd_session(
                topic_title=gd_state["topic"]["topic_title"],
                category=gd_state["category"],
                difficulty=gd_state["difficulty"],
                transcript=gd_state["transcript"],
                status_callback=_on_retry,
            )
            if not isinstance(evaluation, dict) or "overall_gd_score" not in evaluation:
                raise RuntimeError("AI evaluation was incomplete. Please try again.")

            sid = save_gd_session(
                topic=gd_state["topic"]["topic_title"],
                category=gd_state["category"],
                difficulty=gd_state["difficulty"],
                duration_rounds=gd_state["total_rounds"],
                transcript=gd_state["transcript"],
                evaluation=evaluation,
            )
            gd_state["evaluation"] = evaluation
            gd_state["session_id"] = sid
            gd_state["active"] = False
            status_box.update(
                label=f"GD evaluation complete and saved (Session #{sid})!",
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
            st.error("Something went wrong while evaluating the GD. Please try again.", icon=":material/error:")


# ---- Page Header ----
render_page_header(
    subtitle="Generate MBA Group Discussion topics, practice with 4 distinct AI participants and an AI Moderator, and get structured feedback.",
    badge_text="Agent 5 • AI Group Discussion Coach",
    badge_icon=":material/groups:",
)

api_status = get_api_key_status()
if not api_status["configured"]:
    st.warning(
        str(api_status["message"]),
        icon=":material/key_off:",
        title="Gemini API Key Required",
    )

if "gd_topic_pack" not in st.session_state:
    st.session_state["gd_topic_pack"] = None
if "gd_session_state" not in st.session_state:
    st.session_state["gd_session_state"] = None

gd_state = st.session_state["gd_session_state"]

# ---- 1. Topic Generator & Discussion Setup ----
if gd_state is None:
    with st.container(border=True):
        st.markdown("#### 1. GD Topic Generator & Setup")
        c1, c2, c3 = st.columns(3)
        with c1:
            selected_category = st.selectbox("GD Category", options=GD_CATEGORIES)
        with c2:
            selected_difficulty = st.selectbox("Difficulty Level", options=GD_DIFFICULTIES, index=1)
        with c3:
            duration_label = st.selectbox("Discussion Duration", options=list(DURATION_OPTIONS.keys()), index=1)
            total_rounds = DURATION_OPTIONS[duration_label]

        gen_clicked = st.button(
            "Generate GD Topic",
            icon=":material/auto_awesome:",
            type="primary",
            width="stretch",
        )

    if gen_clicked:
        with st.status("Generating MBA Group Discussion topic...", expanded=True) as status_box:
            def _on_retry(msg: str) -> None:
                status_box.write(msg)

            try:
                topic_pack = generate_gd_topic(
                    category=selected_category,
                    difficulty=selected_difficulty,
                    status_callback=_on_retry,
                )
                st.session_state["gd_topic_pack"] = {
                    "category": selected_category,
                    "difficulty": selected_difficulty,
                    "total_rounds": total_rounds,
                    "pack": topic_pack,
                }
                status_box.update(label="GD topic generated!", state="complete", expanded=False)
            except GeminiConfigError as exc:
                status_box.update(label="API key configuration needed", state="error", expanded=False)
                st.error(str(exc), icon=":material/key_off:")
            except RuntimeError as exc:
                status_box.update(label="Gemini is temporarily unavailable", state="error", expanded=False)
                st.error(str(exc), icon=":material/cloud_off:")
            except Exception:
                status_box.update(label="Topic generation failed", state="error", expanded=False)
                st.error("Unable to generate a GD topic right now. Please try again.", icon=":material/error:")

    # Display generated topic & AI Participant Cards
    topic_bundle = st.session_state.get("gd_topic_pack")
    if topic_bundle:
        pack = topic_bundle["pack"]
        with st.container(border=True):
            st.caption(f"{topic_bundle['category']} • {topic_bundle['difficulty']}")
            st.markdown(f"### {pack.get('topic_title', '')}")
            st.write(pack.get("introduction", ""))
            with st.expander("Background & Verified Facts vs Discussion Points", expanded=True):
                st.markdown("**Background Context**")
                st.write(pack.get("background_context", ""))
                st.markdown("**Facts vs Open Discussion Points**")
                st.info(pack.get("verified_facts_vs_discussion_note", ""), icon=":material/fact_check:")

            st.markdown("#### Meet Your AI GD Panel (4 Participants)")
            p_cols = st.columns(4)
            for col, participant in zip(p_cols, AI_PARTICIPANTS):
                with col:
                    with st.container(border=True):
                        st.markdown(f"**{participant['name']}**")
                        st.caption(participant["persona"])
                        st.write(participant["style"])

            if st.button(
                "Start Group Discussion",
                icon=":material/play_arrow:",
                type="primary",
                width="stretch",
            ):
                rules_text = "\n".join(f"- {r}" for r in pack.get("discussion_rules", []))
                opening_msg = (
                    f"{pack.get('moderator_opening', '')}\n\n"
                    f"**Ground Rules:**\n{rules_text}"
                )
                st.session_state["gd_session_state"] = {
                    "active": True,
                    "topic": pack,
                    "category": topic_bundle["category"],
                    "difficulty": topic_bundle["difficulty"],
                    "total_rounds": topic_bundle["total_rounds"],
                    "current_round": 1,
                    "transcript": [
                        {
                            "role": "moderator",
                            "speaker": "AI Moderator",
                            "persona": "Session Moderator",
                            "message": opening_msg,
                        }
                    ],
                    "evaluation": None,
                    "session_id": None,
                }
                st.rerun()

# ---- 2. Active GD Simulator ----
elif gd_state.get("active"):
    curr_round = gd_state["current_round"]
    total_rounds = gd_state["total_rounds"]
    topic_pack = gd_state["topic"]

    with st.container(border=True):
        h1, h2 = st.columns([3, 1], vertical_alignment="center")
        with h1:
            st.caption(f"{gd_state['category']} • {gd_state['difficulty']}")
            st.markdown(f"#### {topic_pack.get('topic_title', '')}")
            st.progress(min(curr_round - 1, total_rounds) / total_rounds)
        with h2:
            student_count = len([t for t in gd_state["transcript"] if t.get("role") == "student"])
            st.metric("Round", f"{min(curr_round, total_rounds)} of {total_rounds}", delta=f"{student_count} entries")

    # Discussion Transcript
    st.markdown("#### Live Discussion Transcript")
    for entry in gd_state["transcript"]:
        role = entry.get("role")
        speaker = entry.get("speaker", "Speaker")
        persona = entry.get("persona", "")
        msg = entry.get("message", "")
        with st.container(border=True):
            if role == "moderator":
                st.markdown(f":violet[:material/gavel:] **{speaker}** *({persona})*")
            elif role == "student":
                st.markdown(f":green[:material/person:] **You (Candidate)**")
            else:
                st.markdown(f":blue[:material/smart_toy:] **{speaker}** *({persona})*")
            st.write(msg)

    # Contribution Input (if rounds remain) or Finish Prompt
    if curr_round <= total_rounds:
        with st.container(border=True):
            st.markdown(f"#### Your Contribution (Round {curr_round} of {total_rounds})")
            contribution = st.text_area(
                "Share your point, framework, example, or polite rebuttal",
                key=f"gd_input_r{curr_round}",
                placeholder="Example: Building on what the panel noted, I think we should look at three dimensions...",
                height=130,
            )
            b1, b2 = st.columns([2, 1])
            with b1:
                submit_gd = st.button(
                    "Submit Contribution",
                    icon=":material/send:",
                    type="primary",
                    width="stretch",
                )
            with b2:
                finish_gd = st.button(
                    "Finish GD",
                    icon=":material/stop_circle:",
                    width="stretch",
                    disabled=len([t for t in gd_state["transcript"] if t.get("role") == "student"]) == 0,
                )

        if submit_gd:
            if len(contribution.strip()) < 12:
                st.error("Please write a meaningful contribution (at least 12 characters).", icon=":material/error:")
            else:
                gd_state["transcript"].append(
                    {
                        "role": "student",
                        "speaker": "You (Candidate)",
                        "persona": "MBA Candidate",
                        "message": contribution.strip(),
                    }
                )
                with st.status("AI Panel & Moderator are responding...", expanded=True) as status_box:
                    def _on_retry(msg: str) -> None:
                        status_box.write(msg)

                    try:
                        round_out = run_gd_round(
                            topic_title=topic_pack["topic_title"],
                            category=gd_state["category"],
                            difficulty=gd_state["difficulty"],
                            transcript=gd_state["transcript"],
                            student_contribution=contribution.strip(),
                            round_num=curr_round,
                            total_rounds=total_rounds,
                            status_callback=_on_retry,
                        )
                        for turn in round_out.get("participant_turns", []):
                            gd_state["transcript"].append(
                                {
                                    "role": "participant",
                                    "speaker": turn.get("speaker_name", "Participant"),
                                    "persona": f"{turn.get('persona', '')} • {turn.get('stance', '')}".strip(" •"),
                                    "message": turn.get("message", ""),
                                }
                            )
                        gd_state["transcript"].append(
                            {
                                "role": "moderator",
                                "speaker": "AI Moderator",
                                "persona": "Session Moderator",
                                "message": round_out.get("moderator_note", ""),
                            }
                        )
                        gd_state["current_round"] = curr_round + 1
                        status_box.update(label="Round complete!", state="complete", expanded=False)
                        st.rerun()
                    except GeminiConfigError as exc:
                        gd_state["transcript"].pop()
                        status_box.update(label="API key configuration needed", state="error", expanded=False)
                        st.error(str(exc), icon=":material/key_off:")
                    except RuntimeError as exc:
                        gd_state["transcript"].pop()
                        status_box.update(label="Gemini is temporarily unavailable", state="error", expanded=False)
                        st.error(str(exc), icon=":material/cloud_off:")
                    except Exception:
                        gd_state["transcript"].pop()
                        status_box.update(label="Round failed", state="error", expanded=False)
                        st.error("Unable to get AI panel responses. Please try again.", icon=":material/error:")

        if finish_gd:
            _finish_and_evaluate_gd(gd_state)
            if not gd_state.get("active"):
                st.rerun()
    else:
        st.success(
            "All discussion rounds are complete! Click **Finish GD & View Evaluation** below to score your performance.",
            icon=":material/flag:",
        )
        if st.button(
            "Finish GD & View Evaluation",
            icon=":material/fact_check:",
            type="primary",
            width="stretch",
        ):
            _finish_and_evaluate_gd(gd_state)
            if not gd_state.get("active"):
                st.rerun()

# ---- 3. Post-GD Evaluation ----
else:
    if gd_state.get("evaluation"):
        _render_gd_evaluation(
            topic=gd_state["topic"]["topic_title"],
            category=gd_state["category"],
            difficulty=gd_state["difficulty"],
            evaluation=gd_state["evaluation"],
            transcript=gd_state["transcript"],
            session_id=gd_state.get("session_id"),
        )
        with st.expander("View Full GD Transcript"):
            for item in gd_state["transcript"]:
                st.markdown(f"**{item.get('speaker', 'Speaker')}:** {item.get('message', '')}")

    if st.button("Start New GD Session", icon=":material/refresh:", type="primary"):
        st.session_state["gd_session_state"] = None
        st.rerun()

# ---- 4. Saved GD History ----
st.divider()
st.markdown("#### Saved Group Discussion History")
history = get_gd_sessions(limit=5)
if not history:
    st.caption("No completed Group Discussion sessions saved yet.")
else:
    for item in history:
        with st.expander(
            f"GD #{item['id']} — {item['topic']} ({item['category']} | {item['difficulty']}) | Score: {item['overall_score']}/100 ({item['created_at']})"
        ):
            try:
                parsed_eval = json.loads(item["raw_evaluation"])
                parsed_transcript = json.loads(item["transcript_json"])
                _render_gd_evaluation(
                    topic=item["topic"],
                    category=item["category"],
                    difficulty=item["difficulty"],
                    evaluation=parsed_eval,
                    transcript=parsed_transcript,
                    session_id=item["id"],
                )
            except Exception:
                st.write(f"Overall Score: {item['overall_score']}/100")
