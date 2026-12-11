"""SQLite database helpers for PlaceMate AI (Multi-User Isolated Cloud Edition).

Automatically creates `placemate.db` tables on startup and enforces strict
per-user `user_id` isolation across all profiles, assessments, chats, and roadmaps.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

DB_PATH = Path(__file__).resolve().parent.parent / "placemate.db"

MBA_SPECIALIZATIONS = [
    "Marketing",
    "Finance",
    "Human Resources",
    "Operations",
    "Business Analytics",
    "Consulting",
    "General Management",
]


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Context manager yielding a SQLite connection that commits/rolls back and always closes."""
    conn = sqlite3.connect(DB_PATH, timeout=10.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _resolve_user_id(user_id: int | None = None) -> int:
    """Resolve explicit user_id or read the currently authenticated user from Streamlit session."""
    if user_id is not None:
        return int(user_id)
    try:
        import streamlit as st

        auth_user = st.session_state.get("auth_user")
        if isinstance(auth_user, dict) and auth_user.get("id"):
            return int(auth_user["id"])
    except Exception:
        pass
    return 0


def init_db() -> None:
    """Create all required multi-user tables if they do not exist."""
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                theme_mode TEXT NOT NULL DEFAULT 'Light',
                profile_completed INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS student_profile (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL UNIQUE,
                full_name TEXT NOT NULL DEFAULT '',
                college_name TEXT NOT NULL DEFAULT '',
                specialization TEXT NOT NULL DEFAULT 'Marketing',
                target_role TEXT NOT NULL DEFAULT '',
                graduation_year INTEGER NOT NULL DEFAULT 2027,
                cgpa REAL DEFAULT 7.5,
                bio TEXT DEFAULT '',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS resume_analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 0,
                resume_name TEXT NOT NULL,
                target_role TEXT NOT NULL,
                specialization TEXT NOT NULL,
                ats_score INTEGER NOT NULL,
                strengths TEXT NOT NULL,
                gaps TEXT NOT NULL,
                raw_summary TEXT DEFAULT '',
                is_sample INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS job_matches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 0,
                job_title TEXT NOT NULL,
                company_name TEXT NOT NULL,
                specialization TEXT NOT NULL,
                match_score INTEGER NOT NULL,
                matched_skills TEXT NOT NULL,
                missing_skills TEXT NOT NULL,
                resume_name TEXT DEFAULT '',
                raw_summary TEXT DEFAULT '',
                is_sample INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS interview_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 0,
                role_title TEXT NOT NULL,
                round_type TEXT NOT NULL,
                specialization TEXT NOT NULL,
                overall_score INTEGER NOT NULL,
                feedback_summary TEXT NOT NULL,
                company_name TEXT DEFAULT '',
                resume_name TEXT DEFAULT '',
                job_match_id INTEGER DEFAULT NULL,
                questions_json TEXT DEFAULT '[]',
                answers_json TEXT DEFAULT '[]',
                scores_json TEXT DEFAULT '{}',
                raw_evaluation TEXT DEFAULT '',
                is_sample INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS answer_evaluations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 0,
                interview_session_id INTEGER DEFAULT NULL,
                question TEXT NOT NULL,
                original_answer TEXT NOT NULL,
                category TEXT NOT NULL,
                overall_score INTEGER NOT NULL,
                scores_json TEXT NOT NULL,
                star_json TEXT NOT NULL,
                strengths_json TEXT NOT NULL,
                weaknesses_json TEXT NOT NULL,
                recommendations_json TEXT NOT NULL,
                improved_answer TEXT NOT NULL,
                raw_evaluation TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS gd_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 0,
                topic TEXT NOT NULL,
                category TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                duration_rounds INTEGER NOT NULL,
                transcript_json TEXT NOT NULL,
                student_contributions_json TEXT NOT NULL,
                ai_responses_json TEXT NOT NULL,
                scores_json TEXT NOT NULL,
                overall_score INTEGER NOT NULL,
                strengths_json TEXT NOT NULL,
                weaknesses_json TEXT NOT NULL,
                recommendations_json TEXT NOT NULL,
                raw_evaluation TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS career_coach_chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 0,
                question TEXT NOT NULL,
                response TEXT NOT NULL,
                context_summary TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS career_roadmaps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 0,
                title TEXT NOT NULL,
                specialization TEXT NOT NULL,
                focus_summary TEXT NOT NULL,
                strategy_json TEXT DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS roadmap_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 0,
                roadmap_id INTEGER NOT NULL,
                day_number INTEGER NOT NULL,
                objective TEXT NOT NULL,
                activity TEXT NOT NULL,
                time_required TEXT NOT NULL,
                expected_outcome TEXT NOT NULL,
                priority_area TEXT NOT NULL,
                is_completed INTEGER DEFAULT 0,
                completed_at TIMESTAMP DEFAULT NULL
            );

            CREATE TABLE IF NOT EXISTS performance_scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                score INTEGER NOT NULL,
                recorded_date TEXT NOT NULL,
                is_sample INTEGER DEFAULT 1
            );
            """
        )


# ---- User Authentication Helpers ----

def create_user_record(email: str, password_hash: str, password_salt: str) -> int:
    """Create a new user account and return its user_id."""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO users (email, password_hash, password_salt, theme_mode, profile_completed)
            VALUES (?, ?, ?, 'Light', 0)
            """,
            (email.lower().strip(), password_hash, password_salt),
        )
        return int(cursor.lastrowid)


def get_user_by_email(email: str) -> dict[str, Any] | None:
    """Fetch a user account by email."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, email, password_hash, password_salt, theme_mode, profile_completed, created_at "
            "FROM users WHERE email = ?",
            (email.lower().strip(),),
        ).fetchone()
    return dict(row) if row else None


def ensure_anonymous_visitor(visitor_token: str) -> dict[str, Any]:
    """Retrieve or create an isolated anonymous visitor record in the `users` table."""
    clean_token = "".join(c for c in str(visitor_token) if c.isalnum() or c in "-_")[:64]
    if len(clean_token) < 8:
        raise ValueError("Invalid visitor token.")
    synthetic_email = f"visitor_{clean_token}@placemate.local"
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, email, theme_mode, profile_completed, created_at FROM users WHERE email = ?",
            (synthetic_email,),
        ).fetchone()
        if row:
            rec = dict(row)
            return {
                "id": int(rec["id"]),
                "email": rec["email"],
                "visitor_token": clean_token,
                "theme_mode": rec.get("theme_mode", "Light"),
                "profile_completed": bool(rec.get("profile_completed", 0)),
            }
        cursor = conn.execute(
            """
            INSERT INTO users (email, password_hash, password_salt, theme_mode, profile_completed)
            VALUES (?, 'anonymous', 'anonymous', 'Light', 0)
            """,
            (synthetic_email,),
        )
        return {
            "id": int(cursor.lastrowid),
            "email": synthetic_email,
            "visitor_token": clean_token,
            "theme_mode": "Light",
            "profile_completed": False,
        }


def get_user_by_id(user_id: int) -> dict[str, Any] | None:
    """Fetch a user account by ID."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, email, theme_mode, profile_completed, created_at "
            "FROM users WHERE id = ?",
            (int(user_id),),
        ).fetchone()
    return dict(row) if row else None


def update_user_theme(user_id: int, theme_mode: str) -> None:
    """Persist the user's Light/Dark theme preference."""
    mode = "Dark" if theme_mode == "Dark" else "Light"
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET theme_mode = ? WHERE id = ?",
            (mode, int(user_id)),
        )


# ---- Student Profile Helpers (User-Isolated) ----

def get_student_profile(user_id: int | None = None) -> dict[str, Any]:
    """Fetch the student profile for the authenticated user."""
    uid = _resolve_user_id(user_id)
    if uid <= 0:
        return {}
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM student_profile WHERE user_id = ?",
            (uid,),
        ).fetchone()
    return dict(row) if row else {}


def update_student_profile(
    full_name: str,
    college_name: str,
    specialization: str,
    target_role: str,
    graduation_year: int,
    cgpa: float,
    bio: str,
    user_id: int | None = None,
) -> None:
    """Insert or update the student profile for the authenticated user and mark profile completed."""
    uid = _resolve_user_id(user_id)
    if uid <= 0:
        raise ValueError("Authenticated user required to save profile.")

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO student_profile (
                user_id, full_name, college_name, specialization,
                target_role, graduation_year, cgpa, bio, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                full_name = excluded.full_name,
                college_name = excluded.college_name,
                specialization = excluded.specialization,
                target_role = excluded.target_role,
                graduation_year = excluded.graduation_year,
                cgpa = excluded.cgpa,
                bio = excluded.bio,
                updated_at = CURRENT_TIMESTAMP
            """,
            (uid, full_name, college_name, specialization, target_role, graduation_year, cgpa, bio),
        )
        conn.execute("UPDATE users SET profile_completed = 1 WHERE id = ?", (uid,))


# ---- Dashboard & Activity Helpers (User-Isolated) ----

def get_dashboard_metrics(user_id: int | None = None) -> dict[str, Any]:
    """Return latest resume, job match, interview, and overall readiness scores for the user."""
    uid = _resolve_user_id(user_id)
    if uid <= 0:
        return {
            "overall_readiness": 0,
            "resume_score": 0,
            "interview_score": 0,
            "job_match_score": 0,
            "is_sample": False,
        }
    with get_connection() as conn:
        latest_resume = conn.execute(
            "SELECT ats_score FROM resume_analyses WHERE user_id = ? AND is_sample = 0 ORDER BY id DESC LIMIT 1",
            (uid,),
        ).fetchone()
        avg_interview = conn.execute(
            "SELECT ROUND(AVG(overall_score)) AS avg_score FROM interview_sessions WHERE user_id = ? AND is_sample = 0",
            (uid,),
        ).fetchone()
        latest_job = conn.execute(
            "SELECT ROUND(AVG(match_score)) AS avg_match FROM job_matches WHERE user_id = ? AND is_sample = 0",
            (uid,),
        ).fetchone()

    resume_score = int(latest_resume["ats_score"]) if latest_resume else 0
    interview_score = int(avg_interview["avg_score"] or 0) if avg_interview else 0
    job_match_score = int(latest_job["avg_match"] or 0) if latest_job else 0
    overall_readiness = round((resume_score * 0.35) + (interview_score * 0.40) + (job_match_score * 0.25))

    return {
        "overall_readiness": overall_readiness,
        "resume_score": resume_score,
        "interview_score": interview_score,
        "job_match_score": job_match_score,
        "is_sample": False,
    }


def get_performance_trend() -> list[dict[str, Any]]:
    """Return empty list when user has no historical assessments yet."""
    return []


def get_recent_activities(limit: int = 5, user_id: int | None = None) -> list[dict[str, Any]]:
    """Combine recent resume, job match, interview, eval, and GD records for the user."""
    uid = _resolve_user_id(user_id)
    if uid <= 0:
        return []
    activities: list[dict[str, Any]] = []
    with get_connection() as conn:
        for row in conn.execute(
            "SELECT resume_name, ats_score, created_at FROM resume_analyses WHERE user_id = ? AND is_sample = 0 ORDER BY id DESC LIMIT 3",
            (uid,),
        ).fetchall():
            activities.append(
                {
                    "module": "Resume Analyzer",
                    "detail": f"Analyzed {row['resume_name']} (Score: {row['ats_score']}/100)",
                    "status": "Completed",
                    "timestamp": row["created_at"],
                }
            )
        for row in conn.execute(
            "SELECT job_title, company_name, match_score, created_at FROM job_matches WHERE user_id = ? AND is_sample = 0 ORDER BY id DESC LIMIT 3",
            (uid,),
        ).fetchall():
            activities.append(
                {
                    "module": "Job Matcher",
                    "detail": f"{row['job_title']} at {row['company_name']} ({row['match_score']}% match)",
                    "status": "Completed",
                    "timestamp": row["created_at"],
                }
            )
        for row in conn.execute(
            "SELECT role_title, round_type, overall_score, created_at FROM interview_sessions WHERE user_id = ? AND is_sample = 0 ORDER BY id DESC LIMIT 3",
            (uid,),
        ).fetchall():
            activities.append(
                {
                    "module": "AI Mock Interview",
                    "detail": f"{row['round_type']} for {row['role_title']} ({row['overall_score']}/100)",
                    "status": "Completed",
                    "timestamp": row["created_at"],
                }
            )
        for row in conn.execute(
            "SELECT category, overall_score, created_at FROM answer_evaluations WHERE user_id = ? ORDER BY id DESC LIMIT 3",
            (uid,),
        ).fetchall():
            activities.append(
                {
                    "module": "Answer Evaluator",
                    "detail": f"{row['category']} Q&A ({row['overall_score']}/100)",
                    "status": "Completed",
                    "timestamp": row["created_at"],
                }
            )
        for row in conn.execute(
            "SELECT topic, overall_score, created_at FROM gd_sessions WHERE user_id = ? ORDER BY id DESC LIMIT 3",
            (uid,),
        ).fetchall():
            activities.append(
                {
                    "module": "GD Preparation",
                    "detail": f"{row['topic'][:45]} ({row['overall_score']}/100)",
                    "status": "Completed",
                    "timestamp": row["created_at"],
                }
            )

    activities.sort(key=lambda item: item["timestamp"], reverse=True)
    return activities[:limit]


# ---- Agent 1–6 User-Isolated CRUD ----

def save_resume_analysis(
    resume_name: str,
    target_role: str,
    specialization: str,
    ats_score: int,
    strengths: list[str],
    gaps: list[str],
    full_analysis: dict[str, Any],
    user_id: int | None = None,
) -> int:
    uid = _resolve_user_id(user_id)
    strengths_text = "; ".join(strengths[:5]) if strengths else "None listed"
    gaps_text = "; ".join(gaps[:5]) if gaps else "None listed"
    raw_json = json.dumps(full_analysis, ensure_ascii=False)

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO resume_analyses (
                user_id, resume_name, target_role, specialization,
                ats_score, strengths, gaps, raw_summary, is_sample
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (uid, resume_name, target_role, specialization, int(ats_score), strengths_text, gaps_text, raw_json),
        )
        return int(cursor.lastrowid)


def get_resume_analyses(
    limit: int = 10,
    include_sample: bool = False,
    user_id: int | None = None,
) -> list[dict[str, Any]]:
    uid = _resolve_user_id(user_id)
    query = (
        "SELECT id, user_id, resume_name, target_role, specialization, ats_score, "
        "strengths, gaps, raw_summary, is_sample, created_at "
        "FROM resume_analyses WHERE user_id = ? AND is_sample = 0 "
        "ORDER BY id DESC LIMIT ?"
    )
    with get_connection() as conn:
        rows = conn.execute(query, (uid, limit)).fetchall()
    return [dict(row) for row in rows]


def save_job_match(
    job_title: str,
    company_name: str,
    specialization: str,
    match_score: int,
    matched_skills: list[str],
    missing_skills: list[str],
    resume_name: str,
    full_match: dict[str, Any],
    user_id: int | None = None,
) -> int:
    uid = _resolve_user_id(user_id)
    matched_text = "; ".join(matched_skills[:8]) if matched_skills else "None listed"
    missing_text = "; ".join(missing_skills[:8]) if missing_skills else "None listed"
    raw_json = json.dumps(full_match, ensure_ascii=False)

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO job_matches (
                user_id, job_title, company_name, specialization,
                match_score, matched_skills, missing_skills,
                resume_name, raw_summary, is_sample
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (uid, job_title, company_name, specialization, int(match_score), matched_text, missing_text, resume_name, raw_json),
        )
        return int(cursor.lastrowid)


def get_job_matches(
    limit: int = 10,
    include_sample: bool = False,
    user_id: int | None = None,
) -> list[dict[str, Any]]:
    uid = _resolve_user_id(user_id)
    query = (
        "SELECT id, user_id, job_title, company_name, specialization, match_score, "
        "matched_skills, missing_skills, resume_name, raw_summary, is_sample, created_at "
        "FROM job_matches WHERE user_id = ? AND is_sample = 0 "
        "ORDER BY id DESC LIMIT ?"
    )
    with get_connection() as conn:
        rows = conn.execute(query, (uid, limit)).fetchall()
    return [dict(row) for row in rows]


def save_interview_session(
    role_title: str,
    round_type: str,
    specialization: str,
    company_name: str,
    resume_name: str,
    job_match_id: int | None,
    questions: list[str],
    answers: list[str],
    evaluation: dict[str, Any],
    user_id: int | None = None,
) -> int:
    uid = _resolve_user_id(user_id)
    overall_score = int(evaluation.get("overall_score", 0))
    strengths = evaluation.get("strengths", [])
    recs = evaluation.get("improvement_recommendations", [])
    feedback_summary = "; ".join((strengths[:2] + recs[:2])) or "Interview evaluation completed."
    scores_payload = {
        "communication_score": int(evaluation.get("communication_score", 0)),
        "technical_knowledge_score": int(evaluation.get("technical_knowledge_score", 0)),
        "relevance_score": int(evaluation.get("relevance_score", 0)),
        "overall_score": overall_score,
    }

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO interview_sessions (
                user_id, role_title, round_type, specialization, overall_score,
                feedback_summary, company_name, resume_name, job_match_id,
                questions_json, answers_json, scores_json, raw_evaluation, is_sample
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                uid,
                role_title,
                round_type,
                specialization,
                overall_score,
                feedback_summary,
                company_name,
                resume_name,
                job_match_id,
                json.dumps(questions, ensure_ascii=False),
                json.dumps(answers, ensure_ascii=False),
                json.dumps(scores_payload, ensure_ascii=False),
                json.dumps(evaluation, ensure_ascii=False),
            ),
        )
        return int(cursor.lastrowid)


def get_interview_sessions(
    limit: int = 10,
    include_sample: bool = False,
    user_id: int | None = None,
) -> list[dict[str, Any]]:
    uid = _resolve_user_id(user_id)
    query = (
        "SELECT id, user_id, role_title, round_type, specialization, overall_score, "
        "feedback_summary, company_name, resume_name, job_match_id, "
        "questions_json, answers_json, scores_json, raw_evaluation, is_sample, created_at "
        "FROM interview_sessions WHERE user_id = ? AND is_sample = 0 "
        "ORDER BY id DESC LIMIT ?"
    )
    with get_connection() as conn:
        rows = conn.execute(query, (uid, limit)).fetchall()
    return [dict(row) for row in rows]


def save_answer_evaluation(
    question: str,
    original_answer: str,
    category: str,
    evaluation: dict[str, Any],
    interview_session_id: int | None = None,
    user_id: int | None = None,
) -> int:
    uid = _resolve_user_id(user_id)
    overall_score = int(evaluation.get("overall_score", 0))
    scores_payload = {
        "overall_score": overall_score,
        "relevance_score": int(evaluation.get("relevance_score", 0)),
        "structure_score": int(evaluation.get("structure_score", 0)),
        "clarity_score": int(evaluation.get("clarity_score", 0)),
        "practical_knowledge_score": int(evaluation.get("practical_knowledge_score", 0)),
        "star_applicable": bool(evaluation.get("star_applicable", False)),
        "star_overall_score": int(evaluation.get("star_overall_score", 0)),
    }
    star_payload = evaluation.get("star_analysis", {})
    strengths_payload = evaluation.get("what_did_well", [])
    weaknesses_payload = {
        "weak_points": evaluation.get("weak_points", []),
        "what_was_missing": evaluation.get("what_was_missing", []),
    }
    recommendations_payload = {
        "how_to_improve": evaluation.get("how_to_improve", []),
        "better_opening_sentence": evaluation.get("better_opening_sentence", ""),
        "suggested_answer_structure": evaluation.get("suggested_answer_structure", ""),
        "stronger_action_verbs": evaluation.get("stronger_action_verbs", []),
        "points_to_consider_adding": evaluation.get("points_to_consider_adding", []),
    }
    improved_answer = evaluation.get("improved_sample_answer", "")

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO answer_evaluations (
                user_id, interview_session_id, question, original_answer, category,
                overall_score, scores_json, star_json, strengths_json,
                weaknesses_json, recommendations_json, improved_answer, raw_evaluation
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid,
                interview_session_id,
                question,
                original_answer,
                category,
                overall_score,
                json.dumps(scores_payload, ensure_ascii=False),
                json.dumps(star_payload, ensure_ascii=False),
                json.dumps(strengths_payload, ensure_ascii=False),
                json.dumps(weaknesses_payload, ensure_ascii=False),
                json.dumps(recommendations_payload, ensure_ascii=False),
                improved_answer,
                json.dumps(evaluation, ensure_ascii=False),
            ),
        )
        return int(cursor.lastrowid)


def get_answer_evaluations(limit: int = 10, user_id: int | None = None) -> list[dict[str, Any]]:
    uid = _resolve_user_id(user_id)
    query = (
        "SELECT id, user_id, interview_session_id, question, original_answer, category, "
        "overall_score, scores_json, star_json, strengths_json, weaknesses_json, "
        "recommendations_json, improved_answer, raw_evaluation, created_at "
        "FROM answer_evaluations WHERE user_id = ? ORDER BY id DESC LIMIT ?"
    )
    with get_connection() as conn:
        rows = conn.execute(query, (uid, limit)).fetchall()
    return [dict(row) for row in rows]


def save_gd_session(
    topic: str,
    category: str,
    difficulty: str,
    duration_rounds: int,
    transcript: list[dict[str, Any]],
    evaluation: dict[str, Any],
    user_id: int | None = None,
) -> int:
    uid = _resolve_user_id(user_id)
    student_contributions = [item for item in transcript if item.get("role") == "student"]
    ai_responses = [item for item in transcript if item.get("role") == "participant"]
    overall_score = int(evaluation.get("overall_gd_score", 0))
    scores_payload = {
        "communication_clarity_score": int(evaluation.get("communication_clarity_score", 0)),
        "content_quality_score": int(evaluation.get("content_quality_score", 0)),
        "logical_thinking_score": int(evaluation.get("logical_thinking_score", 0)),
        "leadership_initiative_score": int(evaluation.get("leadership_initiative_score", 0)),
        "team_collaboration_score": int(evaluation.get("team_collaboration_score", 0)),
        "relevance_to_topic_score": int(evaluation.get("relevance_to_topic_score", 0)),
        "overall_gd_score": overall_score,
    }
    strengths_payload = evaluation.get("top_strengths", [])
    weaknesses_payload = evaluation.get("weaknesses", [])
    recommendations_payload = {
        "missed_opportunities": evaluation.get("missed_opportunities", []),
        "better_arguments": evaluation.get("better_arguments", []),
        "participation_suggestions": evaluation.get("participation_suggestions", []),
        "leadership_collaboration_tips": evaluation.get("leadership_collaboration_tips", []),
        "practical_exercises": evaluation.get("practical_exercises", []),
    }

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO gd_sessions (
                user_id, topic, category, difficulty, duration_rounds,
                transcript_json, student_contributions_json, ai_responses_json,
                scores_json, overall_score, strengths_json, weaknesses_json,
                recommendations_json, raw_evaluation
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid,
                topic,
                category,
                difficulty,
                int(duration_rounds),
                json.dumps(transcript, ensure_ascii=False),
                json.dumps(student_contributions, ensure_ascii=False),
                json.dumps(ai_responses, ensure_ascii=False),
                json.dumps(scores_payload, ensure_ascii=False),
                overall_score,
                json.dumps(strengths_payload, ensure_ascii=False),
                json.dumps(weaknesses_payload, ensure_ascii=False),
                json.dumps(recommendations_payload, ensure_ascii=False),
                json.dumps(evaluation, ensure_ascii=False),
            ),
        )
        return int(cursor.lastrowid)


def get_gd_sessions(limit: int = 10, user_id: int | None = None) -> list[dict[str, Any]]:
    uid = _resolve_user_id(user_id)
    query = (
        "SELECT id, user_id, topic, category, difficulty, duration_rounds, "
        "transcript_json, student_contributions_json, ai_responses_json, "
        "scores_json, overall_score, strengths_json, weaknesses_json, "
        "recommendations_json, raw_evaluation, created_at "
        "FROM gd_sessions WHERE user_id = ? ORDER BY id DESC LIMIT ?"
    )
    with get_connection() as conn:
        rows = conn.execute(query, (uid, limit)).fetchall()
    return [dict(row) for row in rows]


def get_all_real_assessment_records(user_id: int | None = None) -> dict[str, list[dict[str, Any]]]:
    """Fetch all real assessment records across all 5 agents for the authenticated user only."""
    uid = _resolve_user_id(user_id)
    if uid <= 0:
        return {"resumes": [], "job_matches": [], "interviews": [], "answer_evals": [], "gd_sessions": []}

    with get_connection() as conn:
        resumes = [
            dict(r)
            for r in conn.execute(
                "SELECT id, resume_name, target_role, specialization, ats_score, "
                "strengths, gaps, raw_summary, created_at "
                "FROM resume_analyses WHERE user_id = ? AND is_sample = 0 ORDER BY id ASC",
                (uid,),
            ).fetchall()
        ]
        job_matches = [
            dict(r)
            for r in conn.execute(
                "SELECT id, job_title, company_name, specialization, match_score, "
                "matched_skills, missing_skills, raw_summary, created_at "
                "FROM job_matches WHERE user_id = ? AND is_sample = 0 ORDER BY id ASC",
                (uid,),
            ).fetchall()
        ]
        interviews = [
            dict(r)
            for r in conn.execute(
                "SELECT id, role_title, round_type, specialization, overall_score, "
                "feedback_summary, company_name, scores_json, raw_evaluation, created_at "
                "FROM interview_sessions WHERE user_id = ? AND is_sample = 0 ORDER BY id ASC",
                (uid,),
            ).fetchall()
        ]
        answer_evals = [
            dict(r)
            for r in conn.execute(
                "SELECT id, interview_session_id, question, category, overall_score, "
                "scores_json, strengths_json, weaknesses_json, recommendations_json, created_at "
                "FROM answer_evaluations WHERE user_id = ? ORDER BY id ASC",
                (uid,),
            ).fetchall()
        ]
        gd_sessions = [
            dict(r)
            for r in conn.execute(
                "SELECT id, topic, category, difficulty, overall_score, "
                "scores_json, strengths_json, weaknesses_json, recommendations_json, created_at "
                "FROM gd_sessions WHERE user_id = ? ORDER BY id ASC",
                (uid,),
            ).fetchall()
        ]

    return {
        "resumes": resumes,
        "job_matches": job_matches,
        "interviews": interviews,
        "answer_evals": answer_evals,
        "gd_sessions": gd_sessions,
    }


def save_coach_chat(
    question: str,
    response: str,
    context_summary: str,
    user_id: int | None = None,
) -> int:
    uid = _resolve_user_id(user_id)
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO career_coach_chats (user_id, question, response, context_summary) VALUES (?, ?, ?, ?)",
            (uid, question, response, context_summary),
        )
        return int(cursor.lastrowid)


def get_coach_chats(limit: int = 20, user_id: int | None = None) -> list[dict[str, Any]]:
    uid = _resolve_user_id(user_id)
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, user_id, question, response, context_summary, created_at "
            "FROM career_coach_chats WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (uid, limit),
        ).fetchall()
    return [dict(row) for row in reversed(rows)]


def save_career_roadmap(
    title: str,
    specialization: str,
    focus_summary: str,
    tasks: list[dict[str, Any]],
    strategy_json: str = "{}",
    user_id: int | None = None,
) -> int:
    uid = _resolve_user_id(user_id)
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO career_roadmaps (user_id, title, specialization, focus_summary, strategy_json) VALUES (?, ?, ?, ?, ?)",
            (uid, title, specialization, focus_summary, strategy_json),
        )
        roadmap_id = int(cursor.lastrowid)
        conn.executemany(
            """
            INSERT INTO roadmap_tasks (
                user_id, roadmap_id, day_number, objective, activity,
                time_required, expected_outcome, priority_area, is_completed
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            [
                (
                    uid,
                    roadmap_id,
                    int(t.get("day_number", idx + 1)),
                    t.get("objective", ""),
                    t.get("activity", ""),
                    t.get("time_required", "45 mins"),
                    t.get("expected_outcome", ""),
                    t.get("priority_area", "General"),
                )
                for idx, t in enumerate(tasks)
            ],
        )
        return roadmap_id


def get_latest_career_roadmap(user_id: int | None = None) -> dict[str, Any] | None:
    uid = _resolve_user_id(user_id)
    with get_connection() as conn:
        roadmap_row = conn.execute(
            "SELECT id, user_id, title, specialization, focus_summary, strategy_json, created_at "
            "FROM career_roadmaps WHERE user_id = ? ORDER BY id DESC LIMIT 1",
            (uid,),
        ).fetchone()
        if not roadmap_row:
            return None
        roadmap = dict(roadmap_row)
        task_rows = conn.execute(
            "SELECT id, user_id, roadmap_id, day_number, objective, activity, time_required, "
            "expected_outcome, priority_area, is_completed, completed_at "
            "FROM roadmap_tasks WHERE roadmap_id = ? AND user_id = ? ORDER BY day_number ASC",
            (roadmap["id"], uid),
        ).fetchall()
        roadmap["tasks"] = [dict(t) for t in task_rows]
    return roadmap


def toggle_roadmap_task(task_id: int, is_completed: bool, user_id: int | None = None) -> None:
    uid = _resolve_user_id(user_id)
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE roadmap_tasks
            SET is_completed = ?,
                completed_at = CASE WHEN ? = 1 THEN CURRENT_TIMESTAMP ELSE NULL END
            WHERE id = ? AND user_id = ?
            """,
            (1 if is_completed else 0, 1 if is_completed else 0, int(task_id), uid),
        )
