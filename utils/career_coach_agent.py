"""Agent 6: AI Career Coach for PlaceMate AI.

Synthesizes context across Student Profile, Agents 1–5, and the Placement
Readiness Dashboard to provide personalized mentoring, career path guidance,
a 30-day learning roadmap, skill improvement exercises, and placement strategy.
"""

from __future__ import annotations

import json
from typing import Any, Callable, Optional

from pydantic import BaseModel, Field

from utils.ai_helper import generate_ai_response, generate_structured_json

SUGGESTED_QUESTIONS = [
    "Which MBA job roles are suitable for me?",
    "How can I improve my placement readiness?",
    "What skills should I learn for an Operations Manager role?",
    "How should I prepare for an Amazon interview?",
    "How can I improve my communication skills?",
    "What should I focus on during the next 30 days?",
]


class RoadmapDay(BaseModel):
    day_number: int = Field(ge=1, le=30, description="Day number from 1 to 30")
    objective: str = Field(description="Clear learning objective for this day")
    activity: str = Field(description="Specific recommended practice or study activity")
    time_required: str = Field(description="Estimated time, e.g., '45 mins' or '1 hour'")
    expected_outcome: str = Field(description="Tangible outcome by the end of this day")
    priority_area: str = Field(description="Focus area, e.g., 'Resume', 'STAR Interview', 'GD', 'Domain Skills'")


class RoadmapPlan(BaseModel):
    title: str = Field(description="Short title for this 30-day MBA placement roadmap")
    focus_summary: str = Field(description="2-sentence summary of why these priorities were chosen")
    days: list[RoadmapDay] = Field(description="Exactly 30 daily tasks from Day 1 to Day 30")


class CareerPathItem(BaseModel):
    role_title: str = Field(description="Recommended MBA job role")
    specialization: str = Field(description="One of the 7 MBA specializations")
    fit_reason: str = Field(description="Why this role fits the student's actual education, skills, and scores")
    source_type: str = Field(
        description="Either 'Actual Job Match (Agent 2)' if directly from saved JD matches, or 'AI-Suggested Career Path'"
    )


class SkillGuidanceItem(BaseModel):
    area: str = Field(
        description=(
            "One of: Resume Improvement, Interview Preparation, Communication Skills, "
            "GD Participation, Technical Knowledge, Job-Specific Skills"
        )
    )
    current_status: str = Field(description="Brief status grounded in saved data or 'Not Assessed'")
    recommendation: str = Field(description="Actionable improvement guidance")
    practical_exercise: str = Field(description="Concrete practice exercise with a short example")


class PlacementStrategy(BaseModel):
    target_job_roles: list[str] = Field(description="3-5 prioritized target MBA roles")
    industries_to_explore: list[str] = Field(
        description="Industries/company types to explore (do NOT claim specific companies are currently hiring)"
    )
    skills_to_improve: list[str] = Field(description="Top priority skills to build")
    interview_prep_plan: str = Field(description="Focused interview preparation strategy")
    resume_prep_plan: str = Field(description="Focused resume refinement strategy")
    weekly_priorities: list[str] = Field(description="4 weekly milestone priorities (Week 1 to Week 4)")


class CareerStrategyPack(BaseModel):
    suitable_career_paths: list[CareerPathItem] = Field(description="3-5 suitable career paths")
    skill_guidance: list[SkillGuidanceItem] = Field(
        description="All 6 skill improvement areas with practical exercises and examples"
    )
    placement_strategy: PlacementStrategy


def _safe_json(raw: Any, default: Any) -> Any:
    if isinstance(raw, (dict, list)):
        return raw
    if not raw or not isinstance(raw, str):
        return default
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return default


def build_full_coach_context(
    profile: dict[str, Any],
    records: dict[str, list[dict[str, Any]]],
    snapshot: dict[str, Any],
) -> dict[str, Any]:
    """Build a unified, grounded context string across Profile, Agents 1–5, and Readiness."""
    resumes = records.get("resumes", [])
    job_matches = records.get("job_matches", [])
    interviews = records.get("interviews", [])
    answer_evals = records.get("answer_evals", [])
    gd_sessions = records.get("gd_sessions", [])

    used_sources: list[str] = ["Student Profile"]

    # Agent 1
    if resumes:
        used_sources.append(f"Agent 1 Resume ({len(resumes)})")
        r = resumes[-1]
        info = _safe_json(r.get("raw_summary"), {}).get("candidate_info", {})
        a1_text = (
            f"Latest Resume: {r['resume_name']} | Target: {r['target_role']} | Score: {r['ats_score']}/100\n"
            f"Education: {info.get('education', 'Not Found')}\n"
            f"Work Experience: {info.get('work_experience', 'Not Found')}\n"
            f"Technical Skills: {', '.join(info.get('technical_skills', ['Not Found']))}\n"
            f"Management Skills: {', '.join(info.get('management_skills', ['Not Found']))}\n"
            f"Strengths: {r.get('strengths', '')}\n"
            f"Gaps: {r.get('gaps', '')}"
        )
    else:
        a1_text = "Not Assessed (no real resume analysis saved yet)."

    # Agent 2
    if job_matches:
        used_sources.append(f"Agent 2 Job Matcher ({len(job_matches)})")
        a2_text = "\n".join(
            f"- {j['job_title']} at {j['company_name']} ({j['specialization']}): {j['match_score']}% match | "
            f"Matched: {j['matched_skills']} | Missing: {j['missing_skills']}"
            for j in job_matches[-3:]
        )
    else:
        a2_text = "Not Assessed (no real job match saved yet)."

    # Agent 3
    if interviews:
        used_sources.append(f"Agent 3 Mock Interview ({len(interviews)})")
        a3_text = "\n".join(
            f"- {i['role_title']} ({i['round_type']}): {i['overall_score']}/100 | {i['feedback_summary']}"
            for i in interviews[-3:]
        )
    else:
        a3_text = "Not Assessed (no real mock interview saved yet)."

    # Agent 4
    if answer_evals:
        used_sources.append(f"Agent 4 Answer Evaluator ({len(answer_evals)})")
        a4_text = "\n".join(
            f"- {a['category']} Q&A: {a['overall_score']}/100"
            for a in answer_evals[-3:]
        )
    else:
        a4_text = "Not Assessed (no answer evaluation saved yet)."

    # Agent 5
    if gd_sessions:
        used_sources.append(f"Agent 5 GD Prep ({len(gd_sessions)})")
        a5_text = "\n".join(
            f"- {g['topic']} ({g['category']}, {g['difficulty']}): {g['overall_score']}/100"
            for g in gd_sessions[-3:]
        )
    else:
        a5_text = "Not Assessed (no GD session saved yet)."

    overall = snapshot.get("overall_score")
    readiness_str = (
        f"{overall}/100 ({snapshot.get('readiness_category')}) — "
        f"{snapshot.get('assessed_count')}/5 modules assessed"
        if overall is not None
        else "Not Assessed (0/5 modules completed)"
    )

    context_text = f"""=== STUDENT PROFILE ===
Name: {profile.get('full_name', 'MBA Candidate')}
College: {profile.get('college_name', 'Not Provided')}
MBA Specialization: {profile.get('specialization', 'General Management')}
Target Role: {profile.get('target_role', 'Not Specified')}
Graduation Year: {profile.get('graduation_year', 'N/A')} | CGPA: {profile.get('cgpa', 'N/A')}
Bio: {profile.get('bio', '')}

=== PLACEMENT READINESS SUMMARY ===
Overall Readiness: {readiness_str}
Module Scores: {json.dumps(snapshot.get('module_scores', {}))}
Skill Scores: {json.dumps(snapshot.get('skills', {}))}

=== AGENT 1: RESUME ANALYZER ===
{a1_text}

=== AGENT 2: JOB MATCHER ===
{a2_text}

=== AGENT 3: AI MOCK INTERVIEW ===
{a3_text}

=== AGENT 4: ANSWER EVALUATOR ===
{a4_text}

=== AGENT 5: GD PREPARATION ===
{a5_text}
"""
    return {
        "context_text": context_text,
        "context_summary": " | ".join(used_sources),
        "used_sources": used_sources,
    }


def ask_career_coach(
    question: str,
    context_text: str,
    chat_history: list[dict[str, Any]],
    status_callback: Optional[Callable[[str], None]] = None,
) -> str:
    """Answer a student's placement question grounded strictly in their real PlaceMate AI data."""
    recent_turns = "\n".join(
        f"Student: {c['question']}\nCoach: {c['response'][:400]}"
        for c in chat_history[-4:]
    )

    system_instruction = (
        "You are Agent 6 (AI Career Coach) for PlaceMate AI, mentoring MBA students "
        "(especially from Tier 2 and Tier 3 business schools) for campus placements.\n"
        "STRICT RULES:\n"
        "1. Ground your advice in the student's actual profile and assessment records below.\n"
        "2. If a module or detail says 'Not Assessed' or 'Not Found', clearly state that it has not been assessed yet "
        "and recommend running that PlaceMate AI module—NEVER invent scores, companies, or experience.\n"
        "3. Never claim that a specific company is currently hiring.\n"
        "4. Give practical, structured, encouraging, MBA-specific advice."
    )

    prompt = f"""{context_text}

=== RECENT CONVERSATION ===
{recent_turns or 'None yet.'}

=== STUDENT QUESTION ===
{question.strip()}
"""
    return generate_ai_response(
        prompt=prompt,
        system_instruction=system_instruction,
        temperature=0.35,
        status_callback=status_callback,
    )


def generate_30_day_roadmap(
    profile: dict[str, Any],
    context_text: str,
    status_callback: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """Generate a personalized 30-day MBA placement preparation roadmap."""
    system_instruction = (
        "You are Agent 6 (AI Career Coach) designing a practical 30-day MBA placement preparation roadmap.\n"
        "STRICT RULES:\n"
        "1. Generate EXACTLY 30 daily items (`day_number` 1 through 30).\n"
        "2. Prioritize the student's weakest assessed areas and unassessed core modules first.\n"
        "3. Keep each daily activity realistic for an MBA student (30–90 mins/day).\n"
        "4. Never fabricate past achievements or scores."
    )
    prompt = f"""{context_text}

Create a personalized 30-day placement preparation roadmap for this {profile.get('specialization', 'MBA')} student.
"""
    return generate_structured_json(
        prompt=prompt,
        response_schema=RoadmapPlan,
        system_instruction=system_instruction,
        temperature=0.3,
        status_callback=status_callback,
    )


def generate_career_strategy_and_skills(
    profile: dict[str, Any],
    context_text: str,
    status_callback: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """Generate career path recommendations, 6-area skill guidance, and placement strategy."""
    system_instruction = (
        "You are Agent 6 (AI Career Coach) creating career path recommendations, "
        "a 6-area skill improvement guide, and a placement strategy for an MBA student.\n"
        "STRICT RULES:\n"
        "1. Base every recommendation on the student's real profile and assessment records.\n"
        "2. Clearly distinguish 'Actual Job Match (Agent 2)' from 'AI-Suggested Career Path'.\n"
        "3. Never claim a specific company is currently hiring unless verified info is in the context.\n"
        "4. Cover all 6 skill areas: Resume Improvement, Interview Preparation, Communication Skills, "
        "GD Participation, Technical Knowledge, Job-Specific Skills — each with a concrete exercise & example."
    )
    prompt = f"""{context_text}

Generate Career Path Recommendations, 6-Area Skill Improvement Guidance, and a Placement Strategy.
"""
    return generate_structured_json(
        prompt=prompt,
        response_schema=CareerStrategyPack,
        system_instruction=system_instruction,
        temperature=0.3,
        status_callback=status_callback,
    )
