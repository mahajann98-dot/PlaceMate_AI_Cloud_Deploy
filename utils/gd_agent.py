"""Agent 5: AI Group Discussion (GD) Preparation Agent for PlaceMate AI.

Generates MBA GD topics across 9 categories and 3 difficulty levels,
simulates an interactive multi-participant Group Discussion with an AI Moderator
and 4 distinct AI personalities, and evaluates the student's written contributions.
"""

from __future__ import annotations

from typing import Any, Callable, Optional

from pydantic import BaseModel, Field

from utils.ai_helper import generate_structured_json

GD_CATEGORIES = [
    "Business and Management",
    "Marketing",
    "Finance and Economy",
    "Human Resources",
    "Operations",
    "Technology and Artificial Intelligence",
    "Current Affairs",
    "Social Issues",
    "Abstract Topics",
]

GD_DIFFICULTIES = ["Beginner", "Intermediate", "Advanced"]

AI_PARTICIPANTS = [
    {
        "name": "Ananya",
        "persona": "Analytical & Data-Oriented",
        "style": "Uses structured frameworks (PESTEL/3C), metrics, and cause-effect logic.",
    },
    {
        "name": "Rohan",
        "persona": "Practical & Business-Oriented",
        "style": "Focuses on execution, P&L impact, customer reality, and feasibility.",
    },
    {
        "name": "Vikram",
        "persona": "Critical Thinker",
        "style": "Politely challenges weak assumptions, highlights risks, and offers counterarguments.",
    },
    {
        "name": "Meera",
        "persona": "Collaborative & Balanced",
        "style": "Connects viewpoints, acknowledges others, and builds consensus.",
    },
]


class GDTopicPack(BaseModel):
    topic_title: str = Field(description="Clear, debate-worthy MBA Group Discussion topic")
    introduction: str = Field(description="Short 2-3 sentence introduction to the topic")
    background_context: str = Field(description="Relevant business/industry background for discussion")
    verified_facts_vs_discussion_note: str = Field(
        description=(
            "Clearly distinguish general/verified background facts from open discussion viewpoints. "
            "Never present invented current events as facts."
        )
    )
    moderator_opening: str = Field(description="Opening statement from the AI Moderator welcoming the panel")
    discussion_rules: list[str] = Field(description="3-4 concise Group Discussion ground rules")


class GDParticipantTurn(BaseModel):
    speaker_name: str = Field(description="One of: Ananya, Rohan, Vikram, Meera")
    persona: str = Field(description="Speaker's discussion personality")
    stance: str = Field(description="Brief 2-4 word stance, e.g., 'Supports with caution'")
    message: str = Field(
        description="2-4 sentence contribution responding to the student/group without repeating earlier points"
    )


class GDRoundResponse(BaseModel):
    participant_turns: list[GDParticipantTurn] = Field(
        description="3 to 4 distinct AI participant contributions responding to the latest discussion"
    )
    moderator_note: str = Field(
        description="AI Moderator guidance: keeps flow focused, prevents repetition, and prompts the student or concludes"
    )


class GDEvaluationResult(BaseModel):
    communication_clarity_score: int = Field(ge=0, le=100, description="Written communication and clarity (0-100)")
    content_quality_score: int = Field(ge=0, le=100, description="Depth and relevance of arguments (0-100)")
    logical_thinking_score: int = Field(ge=0, le=100, description="Logical reasoning and structure (0-100)")
    leadership_initiative_score: int = Field(ge=0, le=100, description="Initiative and direction-setting in text (0-100)")
    team_collaboration_score: int = Field(ge=0, le=100, description="Acknowledging and building on others' points (0-100)")
    relevance_to_topic_score: int = Field(ge=0, le=100, description="Staying on-topic and addressing core issues (0-100)")
    overall_gd_score: int = Field(ge=0, le=100, description="Overall GD performance score (0-100)")

    introduced_useful_points: bool = Field(description="Did the student introduce useful points?")
    supported_with_examples: bool = Field(description="Were arguments supported with examples?")
    acknowledged_other_viewpoints: bool = Field(description="Did the student acknowledge other participants' viewpoints?")
    repeated_points: bool = Field(description="Did the student repeat points unnecessarily?")
    contributed_meaningfully: bool = Field(description="Did the student contribute meaningfully?")
    demonstrated_balanced_thinking: bool = Field(description="Did the student demonstrate balanced thinking?")
    qualitative_summary: str = Field(
        description=(
            "Short summary grounded strictly in the student's written contributions. "
            "Explicitly state this evaluates written text only and does NOT measure voice, body language, or spoken confidence."
        )
    )

    top_strengths: list[str] = Field(description="Top strengths from the student's written GD entries")
    weaknesses: list[str] = Field(description="Key weaknesses observed")
    missed_opportunities: list[str] = Field(description="Angles or counterpoints the student could have addressed")
    better_arguments: list[str] = Field(description="Stronger arguments the student could have introduced")
    participation_suggestions: list[str] = Field(description="How to improve participation quality and timing")
    leadership_collaboration_tips: list[str] = Field(description="How to improve leadership and collaboration")
    practical_exercises: list[str] = Field(description="Exactly 3 practical exercises for GD improvement")


def generate_gd_topic(
    category: str,
    difficulty: str,
    status_callback: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """Generate a structured MBA GD topic, background, and moderator opening."""
    system_instruction = (
        "You are the AI GD Moderator for PlaceMate AI, preparing MBA students for campus Group Discussions.\n"
        "STRICT RULES:\n"
        "1. Create a realistic, balanced MBA GD topic matching the requested category and difficulty.\n"
        "2. Do NOT invent fake statistics, fake news events, or fabricated recent headlines.\n"
        "3. In `verified_facts_vs_discussion_note`, clearly separate established general facts from open-ended discussion points.\n"
        "4. Keep the moderator opening encouraging and clear with 3-4 practical GD ground rules."
    )
    prompt = f"""Category: {category}
Difficulty Level: {difficulty}

Generate an MBA campus Group Discussion topic pack.
"""
    return generate_structured_json(
        prompt=prompt,
        response_schema=GDTopicPack,
        system_instruction=system_instruction,
        temperature=0.5,
        status_callback=status_callback,
    )


def run_gd_round(
    topic_title: str,
    category: str,
    difficulty: str,
    transcript: list[dict[str, Any]],
    student_contribution: str,
    round_num: int,
    total_rounds: int,
    status_callback: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """Generate 3-4 distinct AI participant responses + AI Moderator guidance for one GD round."""
    personas_desc = "\n".join(
        f"- {p['name']} ({p['persona']}): {p['style']}" for p in AI_PARTICIPANTS
    )
    recent_history = "\n".join(
        f"[{item.get('speaker', 'Speaker')}]: {item.get('message', '')}"
        for item in transcript[-12:]
    )
    is_final_round = round_num >= total_rounds

    system_instruction = (
        "You are simulating a realistic MBA campus Group Discussion with 4 AI participants and an AI Moderator.\n"
        "PARTICIPANTS:\n"
        f"{personas_desc}\n\n"
        "STRICT RULES:\n"
        "1. Return 3 to 4 participant turns from Ananya, Rohan, Vikram, and Meera.\n"
        "2. Participants MUST directly engage with the student's latest contribution (acknowledge, build on it, or politely challenge weak logic) "
        "while offering distinct viewpoints.\n"
        "3. Do NOT repeat points already made in the transcript.\n"
        "4. Keep each participant turn concise (2-4 sentences) and natural.\n"
        "5. The AI Moderator must maintain flow, prevent repetition, and either invite the student's next point "
        "or deliver a crisp concluding remark if this is the final round."
    )

    prompt = f"""Topic: {topic_title}
Category: {category} | Difficulty: {difficulty}
Round: {round_num} of {total_rounds} ({'FINAL ROUND - Moderator should conclude' if is_final_round else 'Discussion ongoing'})

Recent Transcript:
{recent_history}

Student's Latest Contribution:
\"\"\"
{student_contribution.strip()}
\"\"\"

Generate the AI participants' responses and the Moderator's note for this round.
"""
    return generate_structured_json(
        prompt=prompt,
        response_schema=GDRoundResponse,
        system_instruction=system_instruction,
        temperature=0.55,
        status_callback=status_callback,
    )


def evaluate_gd_session(
    topic_title: str,
    category: str,
    difficulty: str,
    transcript: list[dict[str, Any]],
    status_callback: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """Evaluate the student's written GD contributions strictly from the transcript."""
    student_entries = [
        f"Contribution {idx}: {item['message']}"
        for idx, item in enumerate(
            [t for t in transcript if t.get("role") == "student"], start=1
        )
    ]
    full_log = "\n".join(
        f"[{item.get('speaker', 'Speaker')}]: {item.get('message', '')}"
        for item in transcript
    )

    system_instruction = (
        "You are an MBA Group Discussion Evaluator for PlaceMate AI.\n"
        "STRICT RULES:\n"
        "1. Evaluate ONLY what can reasonably be inferred from the student's written contributions in the transcript.\n"
        "2. NEVER claim to measure actual voice quality, body language, eye contact, facial expressions, or spoken confidence.\n"
        "3. Be fair, constructive, and specific about missed opportunities, better arguments, and leadership/collaboration.\n"
        "4. Always provide exactly 3 practical exercises in `practical_exercises`."
    )

    prompt = f"""GD Topic: {topic_title}
Category: {category} | Difficulty: {difficulty}

Student's Contributions:
{chr(10).join(student_entries)}

Full Group Discussion Transcript:
{full_log}

Evaluate the student's GD performance now.
"""
    return generate_structured_json(
        prompt=prompt,
        response_schema=GDEvaluationResult,
        system_instruction=system_instruction,
        temperature=0.25,
        status_callback=status_callback,
    )


def format_gd_report_markdown(
    topic: str,
    category: str,
    difficulty: str,
    evaluation: dict[str, Any],
    transcript: list[dict[str, Any]],
    session_id: int | None = None,
) -> str:
    """Create a downloadable Markdown report for a completed GD session."""
    lines = [
        "# PlaceMate AI — Group Discussion Evaluation Report",
        f"- **Session ID:** #{session_id}" if session_id else "- **Session:** Current",
        f"- **Topic:** {topic}",
        f"- **Category:** {category} | **Difficulty:** {difficulty}",
        f"- **Overall GD Performance:** {evaluation.get('overall_gd_score', 0)}/100",
        "",
        "## Parameter Scores",
        f"- **Communication & Clarity:** {evaluation.get('communication_clarity_score', 0)}/100",
        f"- **Content Quality:** {evaluation.get('content_quality_score', 0)}/100",
        f"- **Logical Thinking:** {evaluation.get('logical_thinking_score', 0)}/100",
        f"- **Leadership & Initiative:** {evaluation.get('leadership_initiative_score', 0)}/100",
        f"- **Team Collaboration:** {evaluation.get('team_collaboration_score', 0)}/100",
        f"- **Relevance to Topic:** {evaluation.get('relevance_to_topic_score', 0)}/100",
        "",
        "## Qualitative Assessment",
        evaluation.get("qualitative_summary", ""),
        "",
        "## Top Strengths",
    ]
    for item in evaluation.get("top_strengths", []):
        lines.append(f"- {item}")

    lines.extend(["", "## Weaknesses"])
    for item in evaluation.get("weaknesses", []):
        lines.append(f"- {item}")

    lines.extend(["", "## Missed Opportunities"])
    for item in evaluation.get("missed_opportunities", []):
        lines.append(f"- {item}")

    lines.extend(["", "## Better Arguments You Could Have Introduced"])
    for item in evaluation.get("better_arguments", []):
        lines.append(f"- {item}")

    lines.extend(["", "## Participation & Leadership Suggestions"])
    for item in evaluation.get("participation_suggestions", []):
        lines.append(f"- {item}")
    for item in evaluation.get("leadership_collaboration_tips", []):
        lines.append(f"- {item}")

    lines.extend(["", "## 3 Practical Exercises"])
    for idx, ex in enumerate(evaluation.get("practical_exercises", [])[:3], start=1):
        lines.append(f"{idx}. {ex}")

    lines.extend(["", "## Discussion Transcript"])
    for item in transcript:
        lines.append(f"- **{item.get('speaker', 'Speaker')}:** {item.get('message', '')}")

    return "\n".join(lines)
