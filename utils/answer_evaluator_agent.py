"""Agent 4: AI Answer Evaluation Agent for PlaceMate AI.

Evaluates individual MBA interview answers (either entered manually or
retrieved from Agent 3's saved interview sessions), performs STAR framework
analysis when applicable, scores 6 core dimensions, and generates a
fact-preserving AI-improved sample answer.
"""

from __future__ import annotations

from typing import Any, Callable, Optional

from pydantic import BaseModel, Field

from utils.ai_helper import generate_structured_json

EVALUATION_CATEGORIES = [
    "HR",
    "Behavioral",
    "Technical",
    "Situational",
    "Company-specific",
]


class StarAnalysis(BaseModel):
    situation_score: int = Field(ge=0, le=100, description="Situation score (0-100, or 0 if STAR not applicable)")
    situation_feedback: str = Field(description="Did the student explain the background?")
    task_score: int = Field(ge=0, le=100, description="Task score (0-100, or 0 if STAR not applicable)")
    task_feedback: str = Field(description="Did the student explain their responsibility?")
    action_score: int = Field(ge=0, le=100, description="Action score (0-100, or 0 if STAR not applicable)")
    action_feedback: str = Field(description="Did the student explain what they personally did?")
    result_score: int = Field(ge=0, le=100, description="Result score (0-100, or 0 if STAR not applicable)")
    result_feedback: str = Field(description="Did the student explain the outcome?")
    missing_star_components: list[str] = Field(description="List of missing STAR components, or ['None']")
    alternative_structure_note: str = Field(
        description="If STAR is not appropriate for this question, explain the recommended answer structure instead."
    )


class AnswerEvaluationResult(BaseModel):
    overall_score: int = Field(ge=0, le=100, description="Overall answer score out of 100")
    relevance_score: int = Field(ge=0, le=100, description="Relevance score out of 100")
    structure_score: int = Field(ge=0, le=100, description="Answer structure score out of 100")
    clarity_score: int = Field(ge=0, le=100, description="Clarity and communication score out of 100")
    practical_knowledge_score: int = Field(ge=0, le=100, description="Practical/technical knowledge score out of 100")
    star_applicable: bool = Field(description="True if STAR framework is appropriate for this question")
    star_overall_score: int = Field(ge=0, le=100, description="Overall STAR score (0-100) when star_applicable is True, else 0")

    relevance_feedback: str = Field(description="Assessment of relevance to the question")
    structure_feedback: str = Field(description="Assessment of answer structure")
    clarity_communication_feedback: str = Field(description="Assessment of clarity and communication")
    logical_thinking_feedback: str = Field(description="Assessment of logical thinking")
    practical_understanding_feedback: str = Field(description="Assessment of practical/domain understanding")
    professional_language_feedback: str = Field(description="Assessment of professional language")
    examples_usage_feedback: str = Field(description="Assessment of use of concrete examples")
    written_confidence_feedback: str = Field(
        description="Assessment of confidence conveyed through written response ONLY (do not claim to measure voice/speaking confidence)"
    )

    star_analysis: StarAnalysis

    what_did_well: list[str] = Field(description="Strengths: what the student did well")
    what_was_missing: list[str] = Field(description="Important elements missing from the answer")
    weak_points: list[str] = Field(description="Weak points in the answer")
    how_to_improve: list[str] = Field(description="Actionable steps to improve this answer")
    better_opening_sentence: str = Field(description="A stronger opening sentence preserving the student's facts")
    suggested_answer_structure: str = Field(description="Recommended step-by-step structure for this question")
    stronger_action_verbs: list[str] = Field(description="Stronger MBA action verbs relevant to this answer")
    points_to_consider_adding: list[str] = Field(description="Important points the student should consider adding")

    improved_sample_answer: str = Field(
        description=(
            "AI-improved sample answer based strictly on the student's original facts. "
            "Never invent companies, numbers, or results; mark any missing metrics as [Add your specific metric/outcome]."
        )
    )


def evaluate_single_answer(
    question: str,
    answer: str,
    category: str,
    context_note: str = "",
    status_callback: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """Run Agent 4 (Answer Evaluation Agent) on a single interview Q&A pair."""
    system_instruction = (
        "You are Agent 4 (MBA AI Answer Evaluator) for PlaceMate AI, coaching MBA students "
        "for campus placements.\n"
        "STRICT RULES:\n"
        "1. Evaluate ONLY the text provided. For `written_confidence_feedback`, assess clarity, "
        "decisiveness, and ownership in the written words—explicitly state that this is a text-based "
        "evaluation and does NOT measure actual voice confidence or speaking delivery.\n"
        "2. For Behavioral or Situational questions (or experience-based HR questions), set `star_applicable = True` "
        "and score Situation, Task, Action, and Result honestly. For purely conceptual/technical/opinion questions "
        "where STAR is not appropriate, set `star_applicable = False`, `star_overall_score = 0`, and explain a suitable "
        "structure in `alternative_structure_note`.\n"
        "3. For `improved_sample_answer`, preserve ONLY the student's original facts. NEVER invent work experience, "
        "companies, achievements, numbers, or project results. If a metric or detail is missing, insert a clear "
        "placeholder like '[Add your specific metric or outcome here]' so the student knows what to supply."
    )

    ctx_block = f"\nAdditional Context: {context_note}\n" if context_note else ""
    prompt = f"""Interview Category: {category}{ctx_block}
Interview Question:
\"\"\"
{question.strip()}
\"\"\"

Student's Answer:
\"\"\"
{answer.strip()}
\"\"\"
"""

    return generate_structured_json(
        prompt=prompt,
        response_schema=AnswerEvaluationResult,
        system_instruction=system_instruction,
        temperature=0.25,
        status_callback=status_callback,
    )


def format_answer_evaluation_markdown(
    question: str,
    original_answer: str,
    category: str,
    evaluation: dict[str, Any],
    evaluation_id: int | None = None,
) -> str:
    """Format an Agent 4 answer evaluation into a downloadable Markdown report."""
    star = evaluation.get("star_analysis", {})
    lines = [
        "# PlaceMate AI — Answer Evaluation Report",
        f"- **Evaluation ID:** #{evaluation_id}" if evaluation_id else "- **Evaluation:** Current Session",
        f"- **Category:** {category}",
        f"- **Overall Answer Score:** {evaluation.get('overall_score', 0)}/100",
        "",
        "## Question",
        question,
        "",
        "## Your Original Answer",
        original_answer,
        "",
        "## Score Breakdown",
        f"- **Relevance:** {evaluation.get('relevance_score', 0)}/100",
        f"- **Structure:** {evaluation.get('structure_score', 0)}/100",
        f"- **Clarity:** {evaluation.get('clarity_score', 0)}/100",
        f"- **Practical / Technical Knowledge:** {evaluation.get('practical_knowledge_score', 0)}/100",
    ]
    if evaluation.get("star_applicable"):
        lines.extend([
            f"- **STAR Framework Overall:** {evaluation.get('star_overall_score', 0)}/100",
            "",
            "## STAR Framework Analysis",
            f"- **Situation ({star.get('situation_score', 0)}/100):** {star.get('situation_feedback', '')}",
            f"- **Task ({star.get('task_score', 0)}/100):** {star.get('task_feedback', '')}",
            f"- **Action ({star.get('action_score', 0)}/100):** {star.get('action_feedback', '')}",
            f"- **Result ({star.get('result_score', 0)}/100):** {star.get('result_feedback', '')}",
            f"- **Missing STAR Components:** {', '.join(star.get('missing_star_components', ['None']))}",
        ])
    else:
        lines.extend([
            "",
            "## Recommended Answer Structure",
            star.get("alternative_structure_note", evaluation.get("suggested_answer_structure", "")),
        ])

    lines.extend(["", "## What You Did Well"])
    for item in evaluation.get("what_did_well", []):
        lines.append(f"- {item}")

    lines.extend(["", "## Weak Points"])
    for item in evaluation.get("weak_points", []):
        lines.append(f"- {item}")

    lines.extend(["", "## What Was Missing"])
    for item in evaluation.get("what_was_missing", []):
        lines.append(f"- {item}")

    lines.extend(["", "## How to Improve"])
    for item in evaluation.get("how_to_improve", []):
        lines.append(f"- {item}")

    lines.extend([
        "",
        f"## Better Opening Sentence",
        evaluation.get("better_opening_sentence", ""),
        "",
        "## Stronger Action Verbs",
        ", ".join(evaluation.get("stronger_action_verbs", [])),
        "",
        "## AI-Improved Sample Answer (Preserving Your Original Facts)",
        evaluation.get("improved_sample_answer", ""),
    ])
    return "\n".join(lines)
