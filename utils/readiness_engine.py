"""Placement Readiness Engine (Step 8) for PlaceMate AI.

Calculates transparent, weighted placement readiness scores from actual
saved SQLite records across Agents 1–5, derives skill-wise analytics and
historical trends without inventing missing data, and uses Gemini to generate
personalized action plans and job role recommendations.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Callable, Optional

from pydantic import BaseModel, Field

from utils.ai_helper import generate_structured_json

MODULE_WEIGHTS = {
    "Resume Analysis": 0.20,
    "Job Matching": 0.15,
    "Mock Interview": 0.20,
    "Answer Evaluation": 0.20,
    "GD Preparation": 0.25,
}


class ActionPlanItem(BaseModel):
    problem_identified: str = Field(description="Specific weak area grounded in actual scores/records")
    why_it_matters: str = Field(description="Why this matters for MBA campus placements")
    recommended_action: str = Field(description="Concrete, actionable step to fix it")
    priority: str = Field(description="One of: High, Medium, Low")
    suggested_practice_activity: str = Field(description="Which PlaceMate AI module or drill to practice")


class JobRoleSuggestion(BaseModel):
    role_title: str = Field(description="Target MBA job role title")
    fit_reason: str = Field(description="Why this fits the candidate's actual education, skills, and experience")
    source_type: str = Field(
        description="Either 'Actual Job Match (Agent 2)' if directly from a saved JD match, or 'AI-Suggested Role'"
    )


class ReadinessCoachInsights(BaseModel):
    executive_summary: str = Field(description="2-3 sentence realistic summary of current placement readiness")
    action_plan: list[ActionPlanItem] = Field(description="3 to 5 prioritized action plan items")
    suitable_job_roles: list[JobRoleSuggestion] = Field(
        description="3 to 5 suitable MBA roles, clearly distinguishing actual Agent 2 matches from AI suggestions"
    )


def get_readiness_category(score: int | None) -> str:
    """Map numeric readiness score (0-100) to the official readiness category."""
    if score is None:
        return "Not Assessed"
    if score <= 39:
        return "Needs Improvement"
    if score <= 59:
        return "Developing"
    if score <= 74:
        return "Almost Ready"
    return "Placement Ready"


def _safe_json_loads(raw: Any, default: Any) -> Any:
    if isinstance(raw, (dict, list)):
        return raw
    if not raw or not isinstance(raw, str):
        return default
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return default


def _avg(values: list[float | int]) -> int | None:
    valid = [float(v) for v in values if v is not None]
    if not valid:
        return None
    return round(sum(valid) / len(valid))


def _compute_weighted_score(module_scores: dict[str, int | None]) -> int | None:
    """Compute weighted readiness score using ONLY assessed modules."""
    numerator = 0.0
    denominator = 0.0
    for mod_name, weight in MODULE_WEIGHTS.items():
        score = module_scores.get(mod_name)
        if score is not None:
            numerator += float(score) * weight
            denominator += weight
    if denominator == 0.0:
        return None
    return round(numerator / denominator)


def compute_readiness_snapshot(
    profile: dict[str, Any],
    records: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    """Compute all deterministic readiness metrics, skills, strengths, weaknesses, and trends."""
    resumes = records.get("resumes", [])
    job_matches = records.get("job_matches", [])
    interviews = records.get("interviews", [])
    answer_evals = records.get("answer_evals", [])
    gd_sessions = records.get("gd_sessions", [])

    # 1. Module-wise averages (None if not assessed)
    module_scores: dict[str, int | None] = {
        "Resume Analysis": _avg([r["ats_score"] for r in resumes]),
        "Job Matching": _avg([j["match_score"] for j in job_matches]),
        "Mock Interview": _avg([i["overall_score"] for i in interviews]),
        "Answer Evaluation": _avg([a["overall_score"] for a in answer_evals]),
        "GD Preparation": _avg([g["overall_score"] for g in gd_sessions]),
    }
    module_counts: dict[str, int] = {
        "Resume Analysis": len(resumes),
        "Job Matching": len(job_matches),
        "Mock Interview": len(interviews),
        "Answer Evaluation": len(answer_evals),
        "GD Preparation": len(gd_sessions),
    }

    assessed_count = sum(1 for v in module_scores.values() if v is not None)
    pending_count = len(module_scores) - assessed_count
    overall_score = _compute_weighted_score(module_scores)
    readiness_category = get_readiness_category(overall_score)

    # 2. Skill-wise analysis (8 skills; None if no real underlying data)
    comm_vals: list[int] = []
    tech_vals: list[int] = []
    logic_vals: list[int] = []
    leader_vals: list[int] = []
    collab_vals: list[int] = []
    role_align_vals: list[int] = []

    for iv in interviews:
        sc = _safe_json_loads(iv.get("scores_json"), {})
        if "communication_score" in sc:
            comm_vals.append(int(sc["communication_score"]))
        if "technical_knowledge_score" in sc:
            tech_vals.append(int(sc["technical_knowledge_score"]))

    for ae in answer_evals:
        sc = _safe_json_loads(ae.get("scores_json"), {})
        if "clarity_score" in sc:
            comm_vals.append(int(sc["clarity_score"]))
        if "practical_knowledge_score" in sc:
            tech_vals.append(int(sc["practical_knowledge_score"]))

    for gd in gd_sessions:
        sc = _safe_json_loads(gd.get("scores_json"), {})
        if "communication_clarity_score" in sc:
            comm_vals.append(int(sc["communication_clarity_score"]))
        if "logical_thinking_score" in sc:
            logic_vals.append(int(sc["logical_thinking_score"]))
        if "leadership_initiative_score" in sc:
            leader_vals.append(int(sc["leadership_initiative_score"]))
        if "team_collaboration_score" in sc:
            collab_vals.append(int(sc["team_collaboration_score"]))

    for jm in job_matches:
        raw_jm = _safe_json_loads(jm.get("raw_summary"), {})
        if "role_alignment" in raw_jm:
            role_align_vals.append(int(raw_jm["role_alignment"]))
        elif jm.get("match_score") is not None:
            role_align_vals.append(int(jm["match_score"]))

    skills: dict[str, int | None] = {
        "Communication Skills": _avg(comm_vals),
        "Technical Knowledge": _avg(tech_vals),
        "Logical Thinking": _avg(logic_vals),
        "Leadership": _avg(leader_vals),
        "Team Collaboration": _avg(collab_vals),
        "Resume Quality": module_scores["Resume Analysis"],
        "Interview Performance": module_scores["Mock Interview"],
        "Job Role Alignment": _avg(role_align_vals),
    }

    # 3. Highest & Lowest Modules + Top 3 Strengths & Improvement Areas
    assessed_modules = {k: v for k, v in module_scores.items() if v is not None}
    highest_module = max(assessed_modules.items(), key=lambda x: x[1]) if assessed_modules else None
    lowest_module = min(assessed_modules.items(), key=lambda x: x[1]) if assessed_modules else None

    strengths: list[dict[str, str]] = []
    weaknesses: list[dict[str, str]] = []

    if resumes:
        latest_r = resumes[-1]
        for s in [x.strip() for x in (latest_r.get("strengths") or "").split(";") if x.strip()][:2]:
            strengths.append({"point": s, "basis": f"Resume Analyzer ({latest_r['resume_name']}, {latest_r['ats_score']}/100)"})
        for g in [x.strip() for x in (latest_r.get("gaps") or "").split(";") if x.strip()][:2]:
            weaknesses.append({"point": g, "basis": f"Resume Analyzer ({latest_r['resume_name']})"})

    if job_matches:
        latest_j = job_matches[-1]
        if latest_j.get("matched_skills"):
            strengths.append({"point": f"Matched JD skills: {latest_j['matched_skills']}", "basis": f"Job Matcher ({latest_j['company_name']}, {latest_j['match_score']}%)"})
        if latest_j.get("missing_skills"):
            weaknesses.append({"point": f"Missing JD skills: {latest_j['missing_skills']}", "basis": f"Job Matcher ({latest_j['company_name']})"})

    if interviews:
        latest_i = interviews[-1]
        raw_i = _safe_json_loads(latest_i.get("raw_evaluation"), {})
        for s in raw_i.get("strengths", [])[:1]:
            strengths.append({"point": s, "basis": f"Mock Interview ({latest_i['round_type']}, {latest_i['overall_score']}/100)"})
        for w in raw_i.get("weaknesses", [])[:1]:
            weaknesses.append({"point": w, "basis": f"Mock Interview ({latest_i['round_type']})"})

    if answer_evals:
        latest_a = answer_evals[-1]
        for s in _safe_json_loads(latest_a.get("strengths_json"), [])[:1]:
            strengths.append({"point": s, "basis": f"Answer Evaluator ({latest_a['category']}, {latest_a['overall_score']}/100)"})
        w_dict = _safe_json_loads(latest_a.get("weaknesses_json"), {})
        for w in w_dict.get("weak_points", [])[:1]:
            weaknesses.append({"point": w, "basis": f"Answer Evaluator ({latest_a['category']})"})

    if gd_sessions:
        latest_g = gd_sessions[-1]
        for s in _safe_json_loads(latest_g.get("strengths_json"), [])[:1]:
            strengths.append({"point": s, "basis": f"GD Preparation ({latest_g['category']}, {latest_g['overall_score']}/100)"})
        for w in _safe_json_loads(latest_g.get("weaknesses_json"), [])[:1]:
            weaknesses.append({"point": w, "basis": f"GD Preparation ({latest_g['category']})"})

    # 4. Chronological Historical Progress
    events: list[dict[str, Any]] = []
    for r in resumes:
        events.append({"created_at": r["created_at"], "module": "Resume Analysis", "label": r["resume_name"], "score": int(r["ats_score"])})
    for j in job_matches:
        events.append({"created_at": j["created_at"], "module": "Job Matching", "label": f"{j['job_title']} ({j['company_name']})", "score": int(j["match_score"])})
    for i in interviews:
        events.append({"created_at": i["created_at"], "module": "Mock Interview", "label": f"{i['role_title']} ({i['round_type']})", "score": int(i["overall_score"])})
    for a in answer_evals:
        events.append({"created_at": a["created_at"], "module": "Answer Evaluation", "label": f"{a['category']} Q&A", "score": int(a["overall_score"])})
    for g in gd_sessions:
        events.append({"created_at": g["created_at"], "module": "GD Preparation", "label": g["topic"][:40], "score": int(g["overall_score"])})

    events.sort(key=lambda e: str(e["created_at"]))

    running_buckets: dict[str, list[int]] = {k: [] for k in MODULE_WEIGHTS}
    timeline: list[dict[str, Any]] = []
    for idx, ev in enumerate(events, start=1):
        running_buckets[ev["module"]].append(ev["score"])
        running_avgs = {m: _avg(vals) for m, vals in running_buckets.items()}
        rolling_readiness = _compute_weighted_score(running_avgs)
        timeline.append(
            {
                "step": idx,
                "date": str(ev["created_at"]),
                "module": ev["module"],
                "label": ev["label"],
                "module_score": ev["score"],
                "readiness_score": rolling_readiness,
            }
        )

    previous_readiness = timeline[-2]["readiness_score"] if len(timeline) >= 2 else None
    current_readiness = timeline[-1]["readiness_score"] if timeline else None

    return {
        "overall_score": overall_score,
        "readiness_category": readiness_category,
        "assessed_count": assessed_count,
        "pending_count": pending_count,
        "module_scores": module_scores,
        "module_counts": module_counts,
        "skills": skills,
        "highest_module": highest_module,
        "lowest_module": lowest_module,
        "top_strengths": strengths[:3],
        "top_weaknesses": weaknesses[:3],
        "timeline": timeline,
        "previous_readiness": previous_readiness,
        "current_readiness": current_readiness,
        "profile": profile,
    }


def compute_data_fingerprint(
    profile: dict[str, Any],
    snapshot: dict[str, Any],
) -> str:
    """Create a stable fingerprint so Gemini is only called when underlying data changes."""
    payload = {
        "specialization": profile.get("specialization", ""),
        "target_role": profile.get("target_role", ""),
        "module_scores": snapshot.get("module_scores", {}),
        "module_counts": snapshot.get("module_counts", {}),
        "skills": snapshot.get("skills", {}),
    }
    encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:16]


def generate_readiness_insights(
    profile: dict[str, Any],
    records: dict[str, list[dict[str, Any]]],
    snapshot: dict[str, Any],
    status_callback: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """Use Gemini to generate personalized action plan and suitable job roles from actual DB records."""
    resumes = records.get("resumes", [])
    job_matches = records.get("job_matches", [])

    resume_summary = "No resume analyzed yet."
    if resumes:
        latest_r = resumes[-1]
        raw_r = _safe_json_loads(latest_r.get("raw_summary"), {})
        info = raw_r.get("candidate_info", {})
        resume_summary = (
            f"Resume: {latest_r['resume_name']} (Score: {latest_r['ats_score']}/100)\n"
            f"Education: {info.get('education', 'Not Found')}\n"
            f"Experience: {info.get('work_experience', 'Not Found')}\n"
            f"Technical Skills: {', '.join(info.get('technical_skills', ['Not Found']))}\n"
            f"Management Skills: {', '.join(info.get('management_skills', ['Not Found']))}\n"
            f"Gaps: {latest_r.get('gaps', '')}"
        )

    jm_summary = "No job matches saved yet."
    if job_matches:
        jm_lines = [
            f"- {j['job_title']} at {j['company_name']} ({j['specialization']}): {j['match_score']}% match | Missing: {j['missing_skills']}"
            for j in job_matches[-3:]
        ]
        jm_summary = "\n".join(jm_lines)

    system_instruction = (
        "You are the PlaceMate AI Placement Readiness Coach for MBA students.\n"
        "STRICT RULES:\n"
        "1. Base every recommendation ONLY on the student's actual scores, gaps, and records provided below.\n"
        "2. Do NOT fabricate scores, past companies, or achievements.\n"
        "3. In `suitable_job_roles`, clearly mark roles that came directly from saved Agent 2 Job Matches as "
        "'Actual Job Match (Agent 2)' and additional recommendations as 'AI-Suggested Role'.\n"
        "4. Assign realistic priorities ('High', 'Medium', or 'Low') in `action_plan`."
    )

    prompt = f"""Student Profile:
- Name: {profile.get('full_name', 'MBA Candidate')}
- Specialization: {profile.get('specialization', 'General Management')}
- Target Role: {profile.get('target_role', 'Management Trainee')}
- CGPA: {profile.get('cgpa', 'N/A')}

Current Placement Readiness Snapshot:
- Overall Score: {snapshot['overall_score']} ({snapshot['readiness_category']})
- Modules Assessed: {snapshot['assessed_count']}/5
- Module Scores: {json.dumps(snapshot['module_scores'])}
- Skill Scores: {json.dumps(snapshot['skills'])}
- Top Weaknesses: {json.dumps(snapshot['top_weaknesses'])}

Latest Resume Context (Agent 1):
{resume_summary}

Saved Job Matches (Agent 2):
{jm_summary}

Generate a personalized Action Plan and Suitable MBA Job Role Recommendations.
"""
    return generate_structured_json(
        prompt=prompt,
        response_schema=ReadinessCoachInsights,
        system_instruction=system_instruction,
        temperature=0.3,
        status_callback=status_callback,
    )


def format_readiness_report_markdown(
    profile: dict[str, Any],
    snapshot: dict[str, Any],
    ai_insights: Optional[dict[str, Any]] = None,
) -> str:
    """Create a downloadable Markdown Placement Readiness Report."""
    overall = snapshot["overall_score"]
    overall_str = f"{overall}/100 ({snapshot['readiness_category']})" if overall is not None else "Not Assessed"

    lines = [
        "# PlaceMate AI — Placement Readiness Report",
        f"- **Student:** {profile.get('full_name', 'MBA Candidate')}",
        f"- **College:** {profile.get('college_name', '-')}",
        f"- **Specialization:** {profile.get('specialization', '-')}",
        f"- **Overall Placement Readiness:** {overall_str}",
        f"- **Modules Assessed:** {snapshot['assessed_count']} of 5 ({snapshot['pending_count']} pending)",
        "",
        "## Module-wise Performance",
    ]
    for mod, weight in MODULE_WEIGHTS.items():
        sc = snapshot["module_scores"][mod]
        cnt = snapshot["module_counts"][mod]
        val = f"{sc}/100 ({cnt} assessment(s))" if sc is not None else "Not Assessed"
        lines.append(f"- **{mod} (Weight {int(weight * 100)}%):** {val}")

    lines.extend(["", "## Skill-wise Analysis"])
    for skill, sc in snapshot["skills"].items():
        val = f"{sc}/100" if sc is not None else "Not Assessed"
        lines.append(f"- **{skill}:** {val}")

    lines.extend(["", "## Top Strengths"])
    for item in snapshot["top_strengths"] or [{"point": "No strengths recorded yet.", "basis": "-"}]:
        lines.append(f"- {item['point']} *(Basis: {item['basis']})*")

    lines.extend(["", "## Top Improvement Areas"])
    for item in snapshot["top_weaknesses"] or [{"point": "No gaps recorded yet.", "basis": "-"}]:
        lines.append(f"- {item['point']} *(Basis: {item['basis']})*")

    if ai_insights:
        lines.extend(["", "## Personalized Action Plan", ai_insights.get("executive_summary", ""), ""])
        for item in ai_insights.get("action_plan", []):
            lines.append(
                f"- **[{item.get('priority', 'Medium')}] {item.get('problem_identified', '')}**: "
                f"{item.get('recommended_action', '')} *(Practice: {item.get('suggested_practice_activity', '')})*"
            )
        lines.extend(["", "## Suitable Job Role Recommendations"])
        for role in ai_insights.get("suitable_job_roles", []):
            lines.append(f"- **{role.get('role_title', '')}** [{role.get('source_type', '')}] — {role.get('fit_reason', '')}")

    return "\n".join(lines)
