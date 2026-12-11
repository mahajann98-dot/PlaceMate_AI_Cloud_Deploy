"""SQLite database helpers for PlaceMate AI.

Automatically creates the local SQLite database (`placemate.db`) and tables
when the application starts, and provides clean helper functions for all modules.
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


def init_db() -> None:
    """Create all required tables if they do not exist, and seed initial sample data."""
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS student_profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                full_name TEXT NOT NULL,
                college_name TEXT NOT NULL,
                specialization TEXT NOT NULL,
                target_role TEXT NOT NULL,
                graduation_year INTEGER NOT NULL,
                cgpa REAL DEFAULT 7.5,
                bio TEXT DEFAULT '',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS resume_analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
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

            CREATE TABLE IF NOT EXISTS performance_scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                score INTEGER NOT NULL,
                recorded_date TEXT NOT NULL,
                is_sample INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS answer_evaluations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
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
                question TEXT NOT NULL,
                response TEXT NOT NULL,
                context_summary TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS career_roadmaps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                specialization TEXT NOT NULL,
                focus_summary TEXT NOT NULL,
                strategy_json TEXT DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS roadmap_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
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
            """
        )
        conn.commit()
        _ensure_job_matches_columns(conn)
        _ensure_interview_sessions_columns(conn)
    seed_sample_data_if_empty()


def _ensure_job_matches_columns(conn: sqlite3.Connection) -> None:
    """Safely add new columns to existing `job_matches` tables without losing data."""
    existing_cols = {
        row[1] for row in conn.execute("PRAGMA table_info(job_matches)").fetchall()
    }
    if "resume_name" not in existing_cols:
        conn.execute("ALTER TABLE job_matches ADD COLUMN resume_name TEXT DEFAULT ''")
    if "raw_summary" not in existing_cols:
        conn.execute("ALTER TABLE job_matches ADD COLUMN raw_summary TEXT DEFAULT ''")
    conn.commit()


def _ensure_interview_sessions_columns(conn: sqlite3.Connection) -> None:
    """Safely add new columns to existing `interview_sessions` tables without losing data."""
    existing_cols = {
        row[1] for row in conn.execute("PRAGMA table_info(interview_sessions)").fetchall()
    }
    needed = {
        "company_name": "TEXT DEFAULT ''",
        "resume_name": "TEXT DEFAULT ''",
        "job_match_id": "INTEGER DEFAULT NULL",
        "questions_json": "TEXT DEFAULT '[]'",
        "answers_json": "TEXT DEFAULT '[]'",
        "scores_json": "TEXT DEFAULT '{}'",
        "raw_evaluation": "TEXT DEFAULT ''",
    }
    for col_name, col_def in needed.items():
        if col_name not in existing_cols:
            conn.execute(f"ALTER TABLE interview_sessions ADD COLUMN {col_name} {col_def}")
    conn.commit()


def seed_sample_data_if_empty() -> None:
    """Populate clearly labelled sample data on first run so the dashboard is meaningful."""
    with get_connection() as conn:
        profile_count = conn.execute("SELECT COUNT(*) FROM student_profile").fetchone()[0]
        if profile_count == 0:
            conn.execute(
                """
                INSERT INTO student_profile (
                    id, full_name, college_name, specialization,
                    target_role, graduation_year, cgpa, bio
                ) VALUES (1, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "Aarav Sharma",
                    "Sample MBA Institute (Tier 2)",
                    "Marketing",
                    "Product Marketing / Brand Management",
                    2027,
                    7.8,
                    "MBA candidate preparing for campus placements with a focus on B2C growth and GTM strategy.",
                ),
            )

        resume_count = conn.execute("SELECT COUNT(*) FROM resume_analyses").fetchone()[0]
        if resume_count == 0:
            conn.execute(
                """
                INSERT INTO resume_analyses (
                    resume_name, target_role, specialization,
                    ats_score, strengths, gaps, raw_summary, is_sample
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    "Aarav_MBA_Marketing_Resume.pdf",
                    "Management Trainee - Marketing",
                    "Marketing",
                    74,
                    "Strong academic projects; clear internship ownership",
                    "Quantify campaign ROI; add SQL/analytics keywords; tighten bullet length",
                    "Sample placeholder analysis for initial dashboard preview.",
                ),
            )

        job_count = conn.execute("SELECT COUNT(*) FROM job_matches").fetchone()[0]
        if job_count == 0:
            conn.executemany(
                """
                INSERT INTO job_matches (
                    job_title, company_name, specialization,
                    match_score, matched_skills, missing_skills, is_sample
                ) VALUES (?, ?, ?, ?, ?, ?, 1)
                """,
                [
                    (
                        "Management Trainee - Brand",
                        "Sample FMCG Corp",
                        "Marketing",
                        78,
                        "Market Research, GTM Strategy, Excel",
                        "Brand P&L Ownership, Nielsen IQ",
                    ),
                    (
                        "Business Analyst - Growth",
                        "Sample FinTech Ltd",
                        "Business Analytics",
                        68,
                        "Campaign Analytics, PowerPoint, A/B Testing",
                        "SQL Window Functions, Cohort Retention",
                    ),
                ],
            )

        interview_count = conn.execute("SELECT COUNT(*) FROM interview_sessions").fetchone()[0]
        if interview_count == 0:
            conn.executemany(
                """
                INSERT INTO interview_sessions (
                    role_title, round_type, specialization,
                    overall_score, feedback_summary, is_sample
                ) VALUES (?, ?, ?, ?, ?, 1)
                """,
                [
                    (
                        "Management Trainee - Marketing",
                        "HR & Behavioral",
                        "Marketing",
                        76,
                        "Good STAR structure; work on concise 90-second 'Tell me about yourself'.",
                    ),
                    (
                        "Product Marketing Intern",
                        "Domain & Guesstimate",
                        "Marketing",
                        71,
                        "Clear segmentation; state market-sizing assumptions upfront.",
                    ),
                ],
            )

        perf_count = conn.execute("SELECT COUNT(*) FROM performance_scores").fetchone()[0]
        if perf_count == 0:
            conn.executemany(
                """
                INSERT INTO performance_scores (category, score, recorded_date, is_sample)
                VALUES (?, ?, ?, 1)
                """,
                [
                    ("Week 1", 62, "2026-11-12"),
                    ("Week 2", 67, "2026-11-19"),
                    ("Week 3", 71, "2026-11-26"),
                    ("Week 4", 75, "2026-12-03"),
                    ("Current", 74, "2026-12-10"),
                ],
            )
        conn.commit()


def get_student_profile() -> dict[str, Any]:
    """Fetch the single student profile record."""
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM student_profile WHERE id = 1").fetchone()
    return dict(row) if row else {}


def update_student_profile(
    full_name: str,
    college_name: str,
    specialization: str,
    target_role: str,
    graduation_year: int,
    cgpa: float,
    bio: str,
) -> None:
    """Update the single student profile record."""
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE student_profile
            SET full_name = ?,
                college_name = ?,
                specialization = ?,
                target_role = ?,
                graduation_year = ?,
                cgpa = ?,
                bio = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = 1
            """,
            (full_name, college_name, specialization, target_role, graduation_year, cgpa, bio),
        )
        conn.commit()


def get_dashboard_metrics() -> dict[str, Any]:
    """Return latest resume, job match, interview, and overall readiness scores."""
    with get_connection() as conn:
        latest_resume = conn.execute(
            "SELECT ats_score, gaps, is_sample FROM resume_analyses ORDER BY id DESC LIMIT 1"
        ).fetchone()
        avg_interview = conn.execute(
            "SELECT ROUND(AVG(overall_score)) AS avg_score, MAX(is_sample) AS is_sample FROM interview_sessions"
        ).fetchone()
        latest_job = conn.execute(
            "SELECT ROUND(AVG(match_score)) AS avg_match, MAX(is_sample) AS is_sample FROM job_matches"
        ).fetchone()

    resume_score = int(latest_resume["ats_score"]) if latest_resume else 0
    interview_score = int(avg_interview["avg_score"] or 0) if avg_interview else 0
    job_match_score = int(latest_job["avg_match"] or 0) if latest_job else 0

    overall_readiness = round((resume_score * 0.35) + (interview_score * 0.40) + (job_match_score * 0.25))
    is_sample = bool(
        (latest_resume and latest_resume["is_sample"])
        or (avg_interview and avg_interview["is_sample"])
        or (latest_job and latest_job["is_sample"])
    )

    return {
        "overall_readiness": overall_readiness,
        "resume_score": resume_score,
        "interview_score": interview_score,
        "job_match_score": job_match_score,
        "is_sample": is_sample,
    }


def get_performance_trend() -> list[dict[str, Any]]:
    """Return weekly readiness trend points for dashboard charting."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT category, score, recorded_date, is_sample FROM performance_scores ORDER BY id ASC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_skill_gaps() -> list[dict[str, Any]]:
    """Return skill-area scores and improvement priorities."""
    with get_connection() as conn:
        latest_resume = conn.execute(
            "SELECT gaps, is_sample FROM resume_analyses ORDER BY id DESC LIMIT 1"
        ).fetchone()
        latest_job = conn.execute(
            "SELECT missing_skills, is_sample FROM job_matches ORDER BY id DESC LIMIT 1"
        ).fetchone()

    skills = [
        {"skill": "STAR Behavioral Storytelling", "current": 76, "target": 90, "priority": "Medium"},
        {"skill": "Quantified Resume Impact", "current": 64, "target": 85, "priority": "High"},
        {"skill": "Guesstimates & Case Structuring", "current": 68, "target": 85, "priority": "High"},
        {"skill": "Business Analytics / SQL Basics", "current": 58, "target": 80, "priority": "High"},
        {"skill": "GD Articulation & Summary", "current": 72, "target": 85, "priority": "Medium"},
    ]
    if latest_resume or latest_job:
        return skills
    return []


def get_recent_activities(limit: int = 5) -> list[dict[str, Any]]:
    """Combine recent resume, job match, and interview records for the activity feed."""
    activities: list[dict[str, Any]] = []
    with get_connection() as conn:
        for row in conn.execute(
            "SELECT resume_name, ats_score, is_sample, created_at FROM resume_analyses ORDER BY id DESC LIMIT 3"
        ).fetchall():
            activities.append(
                {
                    "module": "Resume Analyzer",
                    "detail": f"Analyzed {row['resume_name']} (Score: {row['ats_score']}/100)",
                    "status": "Sample" if row["is_sample"] else "Completed",
                    "timestamp": row["created_at"],
                }
            )
        for row in conn.execute(
            "SELECT job_title, company_name, match_score, is_sample, created_at FROM job_matches ORDER BY id DESC LIMIT 3"
        ).fetchall():
            activities.append(
                {
                    "module": "Job Matcher",
                    "detail": f"{row['job_title']} at {row['company_name']} ({row['match_score']}% match)",
                    "status": "Sample" if row["is_sample"] else "Completed",
                    "timestamp": row["created_at"],
                }
            )
        for row in conn.execute(
            "SELECT role_title, round_type, overall_score, is_sample, created_at FROM interview_sessions ORDER BY id DESC LIMIT 3"
        ).fetchall():
            activities.append(
                {
                    "module": "AI Mock Interview",
                    "detail": f"{row['round_type']} for {row['role_title']} ({row['overall_score']}/100)",
                    "status": "Sample" if row["is_sample"] else "Completed",
                    "timestamp": row["created_at"],
                }
            )

    activities.sort(key=lambda item: item["timestamp"], reverse=True)
    return activities[:limit]


def save_resume_analysis(
    resume_name: str,
    target_role: str,
    specialization: str,
    ats_score: int,
    strengths: list[str],
    gaps: list[str],
    full_analysis: dict[str, Any],
) -> int:
    """Save a real Agent 1 resume analysis into SQLite and return its row ID."""
    strengths_text = "; ".join(strengths[:5]) if strengths else "None listed"
    gaps_text = "; ".join(gaps[:5]) if gaps else "None listed"
    raw_json = json.dumps(full_analysis, ensure_ascii=False)

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO resume_analyses (
                resume_name, target_role, specialization,
                ats_score, strengths, gaps, raw_summary, is_sample
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                resume_name,
                target_role,
                specialization,
                int(ats_score),
                strengths_text,
                gaps_text,
                raw_json,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_resume_analyses(limit: int = 10, include_sample: bool = False) -> list[dict[str, Any]]:
    """Fetch saved resume analyses ordered from newest to oldest."""
    query = (
        "SELECT id, resume_name, target_role, specialization, ats_score, "
        "strengths, gaps, raw_summary, is_sample, created_at "
        "FROM resume_analyses "
    )
    if not include_sample:
        query += "WHERE is_sample = 0 "
    query += "ORDER BY id DESC LIMIT ?"

    with get_connection() as conn:
        rows = conn.execute(query, (limit,)).fetchall()
    return [dict(row) for row in rows]




def get_all_real_assessment_records() -> dict[str, list[dict[str, Any]]]:
    """Fetch all real (non-sample) assessment records across all 5 agents for readiness analytics."""
    with get_connection() as conn:
        resumes = [
            dict(r)
            for r in conn.execute(
                "SELECT id, resume_name, target_role, specialization, ats_score, "
                "strengths, gaps, raw_summary, created_at "
                "FROM resume_analyses WHERE is_sample = 0 ORDER BY id ASC"
            ).fetchall()
        ]
        job_matches = [
            dict(r)
            for r in conn.execute(
                "SELECT id, job_title, company_name, specialization, match_score, "
                "matched_skills, missing_skills, raw_summary, created_at "
                "FROM job_matches WHERE is_sample = 0 ORDER BY id ASC"
            ).fetchall()
        ]
        interviews = [
            dict(r)
            for r in conn.execute(
                "SELECT id, role_title, round_type, specialization, overall_score, "
                "feedback_summary, company_name, scores_json, raw_evaluation, created_at "
                "FROM interview_sessions WHERE is_sample = 0 ORDER BY id ASC"
            ).fetchall()
        ]
        answer_evals = [
            dict(r)
            for r in conn.execute(
                "SELECT id, interview_session_id, question, category, overall_score, "
                "scores_json, strengths_json, weaknesses_json, recommendations_json, created_at "
                "FROM answer_evaluations ORDER BY id ASC"
            ).fetchall()
        ]
        gd_sessions = [
            dict(r)
            for r in conn.execute(
                "SELECT id, topic, category, difficulty, overall_score, "
                "scores_json, strengths_json, weaknesses_json, recommendations_json, created_at "
                "FROM gd_sessions ORDER BY id ASC"
            ).fetchall()
        ]

    return {
        "resumes": resumes,
        "job_matches": job_matches,
        "interviews": interviews,
        "answer_evals": answer_evals,
        "gd_sessions": gd_sessions,
    }


def save_gd_session(
    topic: str,
    category: str,
    difficulty: str,
    duration_rounds: int,
    transcript: list[dict[str, Any]],
    evaluation: dict[str, Any],
) -> int:
    """Save a completed Agent 5 GD session and evaluation to SQLite and return its ID."""
    student_contributions = [
        item for item in transcript if item.get("role") == "student"
    ]
    ai_responses = [
        item for item in transcript if item.get("role") == "participant"
    ]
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
                topic, category, difficulty, duration_rounds,
                transcript_json, student_contributions_json, ai_responses_json,
                scores_json, overall_score, strengths_json, weaknesses_json,
                recommendations_json, raw_evaluation
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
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
        conn.commit()
        return int(cursor.lastrowid)


def get_gd_sessions(limit: int = 10) -> list[dict[str, Any]]:
    """Fetch saved Agent 5 GD sessions ordered from newest to oldest."""
    query = (
        "SELECT id, topic, category, difficulty, duration_rounds, "
        "transcript_json, student_contributions_json, ai_responses_json, "
        "scores_json, overall_score, strengths_json, weaknesses_json, "
        "recommendations_json, raw_evaluation, created_at "
        "FROM gd_sessions ORDER BY id DESC LIMIT ?"
    )
    with get_connection() as conn:
        rows = conn.execute(query, (limit,)).fetchall()
    return [dict(row) for row in rows]


def save_answer_evaluation(
    question: str,
    original_answer: str,
    category: str,
    evaluation: dict[str, Any],
    interview_session_id: int | None = None,
) -> int:
    """Save a completed Agent 4 answer evaluation to SQLite and return its evaluation ID."""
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
                interview_session_id, question, original_answer, category,
                overall_score, scores_json, star_json, strengths_json,
                weaknesses_json, recommendations_json, improved_answer, raw_evaluation
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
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
        conn.commit()
        return int(cursor.lastrowid)


def get_answer_evaluations(limit: int = 10) -> list[dict[str, Any]]:
    """Fetch saved Agent 4 answer evaluations ordered from newest to oldest."""
    query = (
        "SELECT id, interview_session_id, question, original_answer, category, "
        "overall_score, scores_json, star_json, strengths_json, weaknesses_json, "
        "recommendations_json, improved_answer, raw_evaluation, created_at "
        "FROM answer_evaluations ORDER BY id DESC LIMIT ?"
    )
    with get_connection() as conn:
        rows = conn.execute(query, (limit,)).fetchall()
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
) -> int:
    """Save a completed Agent 3 mock interview session to SQLite and return its session ID."""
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
                role_title, round_type, specialization, overall_score,
                feedback_summary, company_name, resume_name, job_match_id,
                questions_json, answers_json, scores_json, raw_evaluation, is_sample
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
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
        conn.commit()
        return int(cursor.lastrowid)


def get_interview_sessions(limit: int = 10, include_sample: bool = False) -> list[dict[str, Any]]:
    """Fetch saved mock interview sessions ordered from newest to oldest."""
    query = (
        "SELECT id, role_title, round_type, specialization, overall_score, "
        "feedback_summary, company_name, resume_name, job_match_id, "
        "questions_json, answers_json, scores_json, raw_evaluation, is_sample, created_at "
        "FROM interview_sessions "
    )
    if not include_sample:
        query += "WHERE is_sample = 0 "
    query += "ORDER BY id DESC LIMIT ?"

    with get_connection() as conn:
        rows = conn.execute(query, (limit,)).fetchall()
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
) -> int:
    """Save a real Agent 2 job match analysis into SQLite and return its row ID."""
    matched_text = "; ".join(matched_skills[:8]) if matched_skills else "None listed"
    missing_text = "; ".join(missing_skills[:8]) if missing_skills else "None listed"
    raw_json = json.dumps(full_match, ensure_ascii=False)

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO job_matches (
                job_title, company_name, specialization,
                match_score, matched_skills, missing_skills,
                resume_name, raw_summary, is_sample
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                job_title,
                company_name,
                specialization,
                int(match_score),
                matched_text,
                missing_text,
                resume_name,
                raw_json,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_job_matches(limit: int = 10, include_sample: bool = False) -> list[dict[str, Any]]:
    """Fetch saved job match analyses ordered from newest to oldest."""
    query = (
        "SELECT id, job_title, company_name, specialization, match_score, "
        "matched_skills, missing_skills, resume_name, raw_summary, is_sample, created_at "
        "FROM job_matches "
    )
    if not include_sample:
        query += "WHERE is_sample = 0 "
    query += "ORDER BY id DESC LIMIT ?"

    with get_connection() as conn:
        rows = conn.execute(query, (limit,)).fetchall()
    return [dict(row) for row in rows]


def save_coach_chat(question: str, response: str, context_summary: str) -> int:
    """Save an Agent 6 Career Coach conversation turn to SQLite."""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO career_coach_chats (question, response, context_summary)
            VALUES (?, ?, ?)
            """,
            (question, response, context_summary),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_coach_chats(limit: int = 20) -> list[dict[str, Any]]:
    """Fetch saved Career Coach chats ordered from oldest to newest within the latest N."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, question, response, context_summary, created_at "
            "FROM career_coach_chats ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(row) for row in reversed(rows)]


def save_career_roadmap(
    title: str,
    specialization: str,
    focus_summary: str,
    tasks: list[dict[str, Any]],
    strategy_json: str = "{}",
) -> int:
    """Save a personalized 30-day roadmap and its 30 tasks into SQLite."""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO career_roadmaps (title, specialization, focus_summary, strategy_json)
            VALUES (?, ?, ?, ?)
            """,
            (title, specialization, focus_summary, strategy_json),
        )
        roadmap_id = int(cursor.lastrowid)
        conn.executemany(
            """
            INSERT INTO roadmap_tasks (
                roadmap_id, day_number, objective, activity,
                time_required, expected_outcome, priority_area, is_completed
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 0)
            """,
            [
                (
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
        conn.commit()
        return roadmap_id


def get_latest_career_roadmap() -> dict[str, Any] | None:
    """Fetch the most recent 30-day roadmap along with all its tasks."""
    with get_connection() as conn:
        roadmap_row = conn.execute(
            "SELECT id, title, specialization, focus_summary, strategy_json, created_at "
            "FROM career_roadmaps ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if not roadmap_row:
            return None
        roadmap = dict(roadmap_row)
        task_rows = conn.execute(
            "SELECT id, roadmap_id, day_number, objective, activity, time_required, "
            "expected_outcome, priority_area, is_completed, completed_at "
            "FROM roadmap_tasks WHERE roadmap_id = ? ORDER BY day_number ASC",
            (roadmap["id"],),
        ).fetchall()
        roadmap["tasks"] = [dict(t) for t in task_rows]
    return roadmap


def toggle_roadmap_task(task_id: int, is_completed: bool) -> None:
    """Persist completion status for a single 30-day roadmap task."""
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE roadmap_tasks
            SET is_completed = ?,
                completed_at = CASE WHEN ? = 1 THEN CURRENT_TIMESTAMP ELSE NULL END
            WHERE id = ?
            """,
            (1 if is_completed else 0, 1 if is_completed else 0, int(task_id)),
        )
        conn.commit()
