"""Agent 2: AI Job Description Matching Agent for PlaceMate AI.

Receives structured candidate analysis from Agent 1 (Resume Analyzer),
compares it against a target company's Job Description using Google Gemini,
and produces skill gap analysis, personalized recommendations, and likely
interview questions for Agent 3.
"""

from __future__ import annotations

import json
from typing import Any, Callable, Optional

from pydantic import BaseModel, Field

from utils.ai_helper import generate_structured_json


class JobMatchResult(BaseModel):
    overall_match_score: int = Field(ge=0, le=100, description="Overall JD match score out of 100")
    overall_verdict: str = Field(description="Concise 2-sentence summary of candidate fit for this JD")

    education_match: int = Field(ge=0, le=100, description="Education alignment score (0-100)")
    education_match_reason: str = Field(description="Short explanation of education match")

    skills_match: int = Field(ge=0, le=100, description="Skills alignment score (0-100)")
    skills_match_reason: str = Field(description="Short explanation of skills match")

    experience_match: int = Field(ge=0, le=100, description="Experience & projects alignment score (0-100)")
    experience_match_reason: str = Field(description="Short explanation of experience match")

    role_alignment: int = Field(ge=0, le=100, description="MBA specialization & role alignment score (0-100)")
    role_alignment_reason: str = Field(description="Short explanation of role alignment")

    matching_skills: list[str] = Field(description="Skills from the candidate's resume that match the JD")
    missing_mandatory_skills: list[str] = Field(description="Must-have JD skills missing from the resume")
    missing_preferred_skills: list[str] = Field(description="Nice-to-have JD skills missing from the resume")
    experience_gaps: list[str] = Field(description="Key experience or domain gaps relative to the JD")
    relevant_strengths: list[str] = Field(description="Candidate's strongest selling points for this role")

    skills_to_improve: list[str] = Field(description="Priority skills the student should build before the interview")
    resume_improvement_suggestions: list[str] = Field(description="Specific ways to tailor the resume for this JD")
    recommended_certifications: list[str] = Field(description="Practical, accessible certifications relevant to this JD")
    interview_prep_topics: list[str] = Field(description="Key business/domain topics to prepare for this company")
    likely_interview_questions: list[str] = Field(
        description="Exactly 5 realistic interview questions tailored to this JD and candidate profile"
    )


def build_candidate_summary_for_matching(resume_record: dict[str, Any]) -> str:
    """Build a clean, grounded text summary from an Agent 1 SQLite record."""
    raw_summary = resume_record.get("raw_summary", "")
    parsed: dict[str, Any] = {}
    if raw_summary:
        try:
            parsed = json.loads(raw_summary)
        except json.JSONDecodeError:
            parsed = {}

    info = parsed.get("candidate_info", {})
    if info:
        return (
            f"Resume File: {resume_record.get('resume_name', 'Unknown')}\n"
            f"Target Track (Agent 1): {resume_record.get('target_role', 'Unknown')}\n"
            f"Candidate Name: {info.get('candidate_name', 'Not Found')}\n"
            f"Education: {info.get('education', 'Not Found')}\n"
            f"MBA Specialization: {info.get('mba_specialization', 'Not Found')}\n"
            f"Work Experience: {info.get('work_experience', 'Not Found')}\n"
            f"Previous Companies: {', '.join(info.get('previous_companies', ['Not Found']))}\n"
            f"Technical Skills: {', '.join(info.get('technical_skills', ['Not Found']))}\n"
            f"Management Skills: {', '.join(info.get('management_skills', ['Not Found']))}\n"
            f"Certifications: {', '.join(info.get('certifications', ['Not Found']))}\n"
            f"Projects: {', '.join(info.get('projects', ['Not Found']))}\n"
            f"Achievements: {', '.join(info.get('achievements', ['Not Found']))}\n"
            f"Agent 1 Strengths: {resume_record.get('strengths', '')}\n"
            f"Agent 1 Gaps: {resume_record.get('gaps', '')}"
        )

    return (
        f"Resume File: {resume_record.get('resume_name', 'Unknown')}\n"
        f"Specialization: {resume_record.get('specialization', 'Unknown')}\n"
        f"Strengths: {resume_record.get('strengths', '')}\n"
        f"Gaps: {resume_record.get('gaps', '')}"
    )


def match_resume_to_jd(
    resume_record: dict[str, Any],
    company_name: str,
    job_title: str,
    specialization: str,
    job_description: str,
    status_callback: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """Run Agent 2 (Job Matching Agent) comparing an Agent 1 resume to a JD."""
    candidate_summary = build_candidate_summary_for_matching(resume_record)
    trimmed_jd = job_description.strip()[:14000]

    system_instruction = (
        "You are Agent 2 (MBA Job Description Matching Agent) for PlaceMate AI, helping MBA students "
        "(especially from Tier 2 and Tier 3 business schools) evaluate their fit for campus placement roles.\n"
        "STRICT RULES:\n"
        "1. Base your comparison ONLY on the candidate's actual resume summary from Agent 1 and the provided Job Description.\n"
        "2. Do NOT fabricate skills, degrees, or experience that the candidate does not have.\n"
        "3. Be constructive, realistic, and specific to Indian/global MBA campus placements.\n"
        "4. Always provide exactly 5 realistic `likely_interview_questions` tailored to the gap between this candidate and this JD."
    )

    prompt = f"""Company Name: {company_name}
Job Title: {job_title}
MBA Specialization: {specialization}

=== CANDIDATE RESUME SUMMARY (FROM AGENT 1) ===
{candidate_summary}

=== TARGET JOB DESCRIPTION ===
{trimmed_jd}
"""

    return generate_structured_json(
        prompt=prompt,
        response_schema=JobMatchResult,
        system_instruction=system_instruction,
        temperature=0.25,
        status_callback=status_callback,
    )
