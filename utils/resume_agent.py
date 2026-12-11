"""Agent 1: AI Resume Analysis Agent for PlaceMate AI.

Uses Google Gemini via `utils/ai_helper.py` to extract candidate facts
(without inventing missing details) and evaluate MBA placement readiness.
"""

from __future__ import annotations

from typing import Any, Callable, Optional

from pydantic import BaseModel, Field

from utils.ai_helper import generate_structured_json


class CandidateInfo(BaseModel):
    candidate_name: str = Field(description="Candidate full name or 'Not Found'")
    education: str = Field(description="Degrees, institutions, and grades found, or 'Not Found'")
    mba_specialization: str = Field(description="MBA specialization found in resume or 'Not Found'")
    work_experience: str = Field(description="Summary of work/internship experience found or 'Not Found'")
    previous_companies: list[str] = Field(description="Companies worked at, or ['Not Found']")
    technical_skills: list[str] = Field(description="Technical/analytical tools and skills found, or ['Not Found']")
    management_skills: list[str] = Field(description="Management/business/soft skills found, or ['Not Found']")
    certifications: list[str] = Field(description="Certifications found, or ['Not Found']")
    projects: list[str] = Field(description="Academic or corporate projects found, or ['Not Found']")
    achievements: list[str] = Field(description="Awards, ranks, or quantified achievements found, or ['Not Found']")


class CategoryScore(BaseModel):
    category: str = Field(description="Name of the evaluation category")
    score: int = Field(ge=0, le=100, description="Score from 0 to 100")
    explanation: str = Field(description="Concise 1-2 sentence explanation grounded in the resume")


class BulletExample(BaseModel):
    original_bullet: str = Field(description="Actual bullet or line from the candidate's resume")
    improved_bullet: str = Field(description="Improved version using only facts present in the resume")


class ResumeAnalysisResult(BaseModel):
    candidate_info: CandidateInfo
    overall_score: int = Field(ge=0, le=100, description="Overall resume readiness score out of 100")
    role_suitability_summary: str = Field(description="Assessment of fit for the selected MBA target role")
    category_scores: list[CategoryScore] = Field(description="Exactly 10 category evaluations")
    strengths: list[str] = Field(description="Key resume strengths")
    weaknesses: list[str] = Field(description="Key resume weaknesses")
    missing_information: list[str] = Field(description="Important MBA resume elements missing")
    improvement_suggestions: list[str] = Field(description="Actionable improvement steps")
    better_action_verbs: list[str] = Field(description="Stronger MBA action verbs relevant to this resume")
    improved_bullet_examples: list[BulletExample] = Field(description="2-4 rewritten bullets based strictly on actual experience")


EVALUATION_CATEGORIES = [
    "Resume structure",
    "Professional summary",
    "Education",
    "Work experience",
    "Skills",
    "Projects",
    "Achievements",
    "Grammar and language",
    "Quantification of achievements",
    "Overall role readiness",
]


def analyze_resume_with_gemini(
    resume_text: str,
    target_role: str,
    status_callback: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """Run Agent 1 (Resume Analysis Agent) on extracted resume text."""
    # Trim extremely long text safely to stay within prompt limits while preserving full content for normal resumes
    trimmed_text = resume_text[:18000]

    system_instruction = (
        "You are Agent 1 (MBA Resume Analysis Agent) for PlaceMate AI, helping MBA students "
        "(especially from Tier 2 and Tier 3 business schools) prepare for campus placements.\n"
        "STRICT RULES:\n"
        "1. Extract candidate information ONLY from the provided resume text.\n"
        "2. NEVER invent, guess, or fabricate companies, degrees, metrics, skills, or achievements.\n"
        "3. If any field or list is not present in the resume, set it to 'Not Found' (or ['Not Found']).\n"
        "4. For improved bullet examples, rewrite ONLY actual bullets/experiences from the resume. "
        "Where a metric is missing, use a placeholder like '[X%]' or '[Y] clients' rather than inventing numbers.\n"
        "5. Evaluate all 10 required categories fairly and constructively."
    )

    categories_list = "\n".join(f"{i + 1}. {cat}" for i, cat in enumerate(EVALUATION_CATEGORIES))
    prompt = f"""Target MBA Placement Role: {target_role}

Evaluate the following resume text for suitability for a {target_role} campus placement role.
Provide scores (0-100) for all 10 categories below:
{categories_list}

Resume Text:
\"\"\"
{trimmed_text}
\"\"\"
"""
    return generate_structured_json(
        prompt=prompt,
        response_schema=ResumeAnalysisResult,
        system_instruction=system_instruction,
        temperature=0.2,
        status_callback=status_callback,
    )


def format_analysis_report_markdown(
    filename: str,
    target_role: str,
    analysis: dict[str, Any],
) -> str:
    """Create a downloadable Markdown report for a completed resume analysis."""
    info = analysis.get("candidate_info", {})
    lines = [
        f"# PlaceMate AI — Resume Analysis Report",
        f"- **File:** {filename}",
        f"- **Target MBA Role:** {target_role}",
        f"- **Overall Score:** {analysis.get('overall_score', 0)}/100",
        "",
        "## Role Suitability Summary",
        analysis.get("role_suitability_summary", ""),
        "",
        "## Extracted Candidate Information",
        f"- **Name:** {info.get('candidate_name', 'Not Found')}",
        f"- **Education:** {info.get('education', 'Not Found')}",
        f"- **MBA Specialization:** {info.get('mba_specialization', 'Not Found')}",
        f"- **Work Experience:** {info.get('work_experience', 'Not Found')}",
        f"- **Previous Companies:** {', '.join(info.get('previous_companies', ['Not Found']))}",
        f"- **Technical Skills:** {', '.join(info.get('technical_skills', ['Not Found']))}",
        f"- **Management Skills:** {', '.join(info.get('management_skills', ['Not Found']))}",
        f"- **Certifications:** {', '.join(info.get('certifications', ['Not Found']))}",
        f"- **Projects:** {', '.join(info.get('projects', ['Not Found']))}",
        f"- **Achievements:** {', '.join(info.get('achievements', ['Not Found']))}",
        "",
        "## Category-wise Scores",
    ]
    for cat in analysis.get("category_scores", []):
        lines.append(f"- **{cat.get('category')}**: {cat.get('score')}/100 — {cat.get('explanation')}")

    lines.extend(["", "## Strengths"])
    for item in analysis.get("strengths", []):
        lines.append(f"- {item}")

    lines.extend(["", "## Weaknesses"])
    for item in analysis.get("weaknesses", []):
        lines.append(f"- {item}")

    lines.extend(["", "## Missing Information"])
    for item in analysis.get("missing_information", []):
        lines.append(f"- {item}")

    lines.extend(["", "## Improvement Suggestions"])
    for item in analysis.get("improvement_suggestions", []):
        lines.append(f"- {item}")

    lines.extend([
        "",
        "## Recommended Action Verbs",
        ", ".join(analysis.get("better_action_verbs", [])),
        "",
        "## Improved Bullet Point Examples",
    ])
    for ex in analysis.get("improved_bullet_examples", []):
        lines.append(f"- **Original:** {ex.get('original_bullet', '')}")
        lines.append(f"  **Improved:** {ex.get('improved_bullet', '')}")

    return "\n".join(lines)
