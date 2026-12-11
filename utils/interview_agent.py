"""Agent 3: AI Mock Interviewer Agent for PlaceMate AI.

Connects context from Agent 1 (Resume Analyzer) and Agent 2 (Job Matcher)
to conduct adaptive, one-question-at-a-time MBA placement interviews and
evaluate the completed session.
"""

from __future__ import annotations

import json
from typing import Any, Callable, Optional

from pydantic import BaseModel, Field

from utils.ai_helper import generate_structured_json
from utils.job_matcher_agent import build_candidate_summary_for_matching

INTERVIEW_TYPES = [
    "HR Interview",
    "Behavioral Interview",
    "Technical Interview",
    "Situational Interview",
    "Company-specific Interview",
]


class InterviewQuestion(BaseModel):
    question_text: str = Field(description="The single interview question to ask next")
    question_focus: str = Field(description="Short 1-line note on what skill, gap, or resume point this probes")
    is_follow_up: bool = Field(description="True if this follows up on the candidate's previous answer")


class InterviewEvaluation(BaseModel):
    communication_score: int = Field(ge=0, le=100, description="Written communication clarity and structure (0-100)")
    technical_knowledge_score: int = Field(ge=0, le=100, description="Domain and role-specific knowledge score (0-100)")
    relevance_score: int = Field(ge=0, le=100, description="Relevance of answers to the target role and questions (0-100)")
    overall_score: int = Field(ge=0, le=100, description="Overall interview performance score (0-100)")
    confidence_and_clarity_assessment: str = Field(
        description=(
            "Assessment of clarity, decisiveness, and structure based strictly on the written responses "
            "(explicitly do NOT claim to measure voice tone or speaking confidence)."
        )
    )
    star_framework_assessment: str = Field(
        description="Assessment of Situation-Task-Action-Result (STAR) structure in behavioral/situational answers"
    )
    strengths: list[str] = Field(description="Key strengths demonstrated in the interview answers")
    weaknesses: list[str] = Field(description="Key weaknesses or gaps observed in the answers")
    improvement_recommendations: list[str] = Field(description="Actionable next steps to improve before the real interview")


def _build_job_match_context(job_match_record: Optional[dict[str, Any]]) -> str:
    """Format Agent 2 job match details into a concise context block."""
    if not job_match_record:
        return "No prior Agent 2 Job Match selected."

    raw = job_match_record.get("raw_summary", "")
    parsed: dict[str, Any] = {}
    if raw:
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = {}

    if parsed:
        return (
            f"Company: {job_match_record.get('company_name', '')}\n"
            f"Role: {job_match_record.get('job_title', '')}\n"
            f"Overall Match Score: {job_match_record.get('match_score', 0)}%\n"
            f"Matching Skills: {', '.join(parsed.get('matching_skills', []))}\n"
            f"Missing Mandatory Skills: {', '.join(parsed.get('missing_mandatory_skills', []))}\n"
            f"Missing Preferred Skills: {', '.join(parsed.get('missing_preferred_skills', []))}\n"
            f"Experience Gaps: {', '.join(parsed.get('experience_gaps', []))}\n"
            f"Prep Topics: {', '.join(parsed.get('interview_prep_topics', []))}"
        )

    return (
        f"Company: {job_match_record.get('company_name', '')}\n"
        f"Role: {job_match_record.get('job_title', '')}\n"
        f"Matched Skills: {job_match_record.get('matched_skills', '')}\n"
        f"Missing Skills: {job_match_record.get('missing_skills', '')}"
    )


def generate_next_interview_question(
    resume_record: Optional[dict[str, Any]],
    job_match_record: Optional[dict[str, Any]],
    company_name: str,
    job_position: str,
    specialization: str,
    interview_type: str,
    qa_history: list[dict[str, str]],
    question_number: int,
    total_questions: int,
    status_callback: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """Generate the next personalized, adaptive MBA interview question."""
    resume_ctx = (
        build_candidate_summary_for_matching(resume_record)
        if resume_record
        else "No prior Agent 1 resume selected."
    )
    jd_ctx = _build_job_match_context(job_match_record)

    history_lines: list[str] = []
    for idx, item in enumerate(qa_history, start=1):
        history_lines.append(f"Q{idx}: {item['question']}\nA{idx}: {item['answer']}")
    history_block = "\n\n".join(history_lines) if history_lines else "None yet (this is the first question)."

    system_instruction = (
        "You are Agent 3 (MBA AI Mock Interviewer) for PlaceMate AI, conducting a realistic "
        "campus placement interview for an MBA student.\n"
        "STRICT RULES:\n"
        "1. Ask ONE clear, realistic interview question at a time.\n"
        "2. Personalize every question using the candidate's resume (Agent 1), target job requirements & skill gaps (Agent 2), "
        "company name, job position, specialization, and interview category. Do NOT ask generic filler questions when specific context exists.\n"
        "3. If previous Q&As exist, adapt the next question to probe deeper, ask a natural follow-up on what the candidate just said, "
        "or pivot to an untested skill gap.\n"
        "4. Never repeat a question already asked in this session."
    )

    prompt = f"""Interview Setup:
- Company: {company_name}
- Job Position: {job_position}
- MBA Specialization: {specialization}
- Interview Category: {interview_type}
- Question Progress: Question {question_number} of {total_questions}

=== CANDIDATE RESUME CONTEXT (AGENT 1) ===
{resume_ctx}

=== JOB MATCH & SKILL GAPS (AGENT 2) ===
{jd_ctx}

=== CONVERSATION HISTORY SO FAR ===
{history_block}

Generate Question {question_number} now.
"""

    return generate_structured_json(
        prompt=prompt,
        response_schema=InterviewQuestion,
        system_instruction=system_instruction,
        temperature=0.45,
        status_callback=status_callback,
    )


def evaluate_interview_session(
    resume_record: Optional[dict[str, Any]],
    job_match_record: Optional[dict[str, Any]],
    company_name: str,
    job_position: str,
    specialization: str,
    interview_type: str,
    qa_history: list[dict[str, str]],
    status_callback: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """Evaluate a completed mock interview transcript using Gemini."""
    resume_ctx = (
        build_candidate_summary_for_matching(resume_record)
        if resume_record
        else "No prior Agent 1 resume selected."
    )
    jd_ctx = _build_job_match_context(job_match_record)

    transcript = "\n\n".join(
        f"Q{idx}: {item['question']}\nCandidate Answer {idx}: {item['answer']}"
        for idx, item in enumerate(qa_history, start=1)
    )

    system_instruction = (
        "You are an experienced MBA campus placement panelist evaluating a written mock interview.\n"
        "STRICT RULES:\n"
        "1. Base every score and comment strictly on the candidate's written answers in the transcript.\n"
        "2. For `confidence_and_clarity_assessment`, evaluate ONLY written clarity, structure, and decisiveness. "
        "Explicitly state that this is a text-based assessment and does NOT measure voice tone, body language, or speaking confidence.\n"
        "3. Evaluate STAR framework usage (Situation, Task, Action, Result) honestly.\n"
        "4. Give constructive, actionable recommendations tailored to the target role."
    )

    prompt = f"""Interview Details:
- Company: {company_name}
- Job Position: {job_position}
- MBA Specialization: {specialization}
- Interview Type: {interview_type}

=== CANDIDATE RESUME CONTEXT (AGENT 1) ===
{resume_ctx}

=== JOB MATCH & SKILL GAPS (AGENT 2) ===
{jd_ctx}

=== INTERVIEW TRANSCRIPT ===
{transcript}
"""

    return generate_structured_json(
        prompt=prompt,
        response_schema=InterviewEvaluation,
        system_instruction=system_instruction,
        temperature=0.25,
        status_callback=status_callback,
    )
