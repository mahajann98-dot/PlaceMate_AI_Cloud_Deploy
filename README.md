# PlaceMate AI — AI-Powered MBA Career & Placement Coach

## Project Introduction
**PlaceMate AI** is a single-user, AI-powered MBA campus placement preparation platform built with **Python**, **Streamlit**, **Google Gemini (`google-genai`)**, and **SQLite**. It connects six specialized AI agents and a weighted Placement Readiness Engine into one cohesive SaaS-style workspace so MBA students can prepare systematically across resumes, job descriptions, interviews, group discussions, and career strategy.

## Problem Statement
MBA students—especially in Tier 2 and Tier 3 business schools—often lack structured, personalized placement mentoring. Generic chatbots do not remember a student's resume, target job description, or past interview performance, resulting in fragmented preparation and unmeasured readiness.

## Objectives
- Provide end-to-end, context-aware MBA placement preparation across all 7 major specializations (**Marketing, Finance, Human Resources, Operations, Business Analytics, Consulting, General Management**).
- Connect six specialized AI agents so outputs from earlier steps personalize later stages.
- Track real progress locally in SQLite without fabricating scores or exposing API secrets.
- Run cleanly on free-tier tools (`google-genai` free tier, local SQLite, open-source Python packages).

## Target Users
- MBA students preparing for campus placements (particularly at Tier 2 and Tier 3 business schools).

## Key Features
- **Six Connected AI Agents** (Resume Analyzer, Job Matcher, AI Mock Interviewer, AI Answer Evaluator, GD Preparation, AI Career Coach).
- **Weighted Placement Readiness Dashboard** consolidating real scores across all assessed modules without inventing missing scores.
- **30-Day Personalized Learning Roadmap** with persistent daily task tracking in SQLite.
- **Downloadable Markdown Reports** for Resume Analysis, Answer Evaluation, GD Preparation, and Placement Readiness.
- **SaaS Light Theme** with Navy Blue sidebar and Purple accents (`.streamlit/config.toml`).

## Six AI Agents & Responsibilities

| Agent | Module | Core Responsibility |
|---|---|---|
| **Agent 1** | Resume Analyzer | Extracts candidate facts from PDF resumes without inventing details, scores 10 dimensions, and rewrites bullets. |
| **Agent 2** | Job Description Matcher | Compares an Agent 1 resume against a target JD, scores 4 fit dimensions, identifies skill gaps, and generates 5 likely questions. |
| **Agent 3** | AI Mock Interviewer | Conducts adaptive, one-question-at-a-time interviews using Agent 1 & Agent 2 context and evaluates the transcript. |
| **Agent 4** | AI Answer Evaluator | Evaluates manual answers or Agent 3 Q&A pairs on 8 parameters + STAR framework and generates a fact-preserving sample answer. |
| **Agent 5** | GD Preparation | Generates MBA GD topics, simulates 4 distinct AI panelists + an AI Moderator, and evaluates written contributions. |
| **Agent 6** | AI Career Coach | Synthesizes Profile, Agents 1–5, and Readiness into mentoring chat, career paths, 6-area skill guidance, strategy, and a 30-day roadmap. |

## Technology Stack
- **Language:** Python 3.15
- **Web UI:** Streamlit (`>=1.57.0`, verified on `1.68.0`)
- **AI SDK:** Google GenAI (`google-genai>=1.0.0`, default `gemini-3.5-flash-lite` with fallbacks `gemini-3.5-flash` and `gemini-3.1-flash-lite`)
- **Database:** SQLite (`sqlite3`, local file `placemate.db`)
- **PDF Parsing:** `pypdf>=5.0.0`
- **Charts:** `plotly>=5.24.0`
- **Configuration:** `python-dotenv>=1.0.0`

## Project Folder Structure

```text
Placemate_AI/
├── .env                       # Local private GEMINI_API_KEY (git-ignored)
├── .env.example               # Safe template for .env
├── .gitignore                 # Excludes .env, .venv/, *.db, secrets.toml
├── .streamlit/
│   └── config.toml            # Navy & Purple SaaS light theme
├── app.py                     # Main entry point, DB init, 9-page sidebar navigation
├── placemate.db               # Local SQLite database (auto-created on startup)
├── requirements.txt           # Python dependencies
├── app_pages/
│   ├── dashboard.py           # Main Dashboard (overview, KPIs, quick access)
│   ├── resume_analyzer.py     # Agent 1 UI
│   ├── job_matcher.py         # Agent 2 UI
│   ├── mock_interview.py      # Agent 3 UI
│   ├── answer_evaluator.py    # Agent 4 UI
│   ├── gd_preparation.py      # Agent 5 UI
│   ├── placement_readiness.py # Step 8 Consolidated Readiness Dashboard
│   ├── career_coach.py        # Agent 6 UI (Chat, 30-Day Roadmap, Strategy)
│   └── settings.py            # Student Profile editor & API key status
├── utils/
│   ├── ai_helper.py           # Gemini client, retries, backoff, model fallback
│   ├── db_helper.py           # SQLite schema, migrations, CRUD helpers
│   ├── pdf_helper.py          # PDF validation & PyPDF text extraction
│   ├── resume_agent.py        # Agent 1 logic & report formatter
│   ├── job_matcher_agent.py   # Agent 2 logic
│   ├── interview_agent.py     # Agent 3 logic
│   ├── answer_evaluator_agent.py # Agent 4 logic & report formatter
│   ├── gd_agent.py            # Agent 5 logic & report formatter
│   ├── readiness_engine.py    # Weighted scoring engine & report formatter
│   ├── career_coach_agent.py  # Agent 6 logic
│   └── ui_helper.py           # Shared SaaS UI components & polish
└── Project_Documentation/     # Complete project documentation (7 files)
```

## Installation & Environment Setup
1. Open a terminal in `D:\TERM 5\BP\Placemate_AI`.
2. Create and activate a virtual environment (if not already created):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

## Gemini API Configuration
1. Create a free API key at [Google AI Studio](https://aistudio.google.com/).
2. Copy `.env.example` to `.env` (or open `.env`) and set:
   ```env
   GEMINI_API_KEY=your_actual_key_here
   ```
3. Never commit `.env` or share your key.

## Application Run Instructions
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

## Usage Overview (All 9 Pages)
1. **Dashboard:** View your profile, placement readiness snapshot, quick-access buttons, and next recommended action.
2. **Resume Analyzer:** Upload a text-based PDF resume (max 5 MB), select your target MBA role, and run Agent 1.
3. **Job Matcher:** Select a saved resume from Agent 1, paste a Job Description, and run Agent 2.
4. **AI Mock Interview:** Select a resume and/or job match, pick an interview type, and practice adaptive Q&As.
5. **Answer Evaluator:** Evaluate a manual answer or retrieve a saved Q&A pair from Agent 3 for STAR & clarity feedback.
6. **GD Preparation:** Generate a GD topic, discuss with 4 AI participants and an AI Moderator, and view your evaluation.
7. **Placement Readiness:** Review your weighted readiness score, 8-skill breakdown, historical progress, and AI action plan.
8. **AI Career Coach:** Chat with your mentor, generate and track a 30-day roadmap, and review career paths and placement strategy.
9. **Settings:** Update your Student Profile and verify your `GEMINI_API_KEY` status.

## Troubleshooting
- **`GEMINI_API_KEY is not set`:** Add your key to `.env` and refresh the page.
- **`503` / `429` Gemini errors:** PlaceMate AI automatically retries up to 3 times with exponential backoff (`1.5s`, `3.0s`, `6.0s`) and falls back across verified models (`gemini-3.5-flash-lite` → `gemini-3.5-flash` → `gemini-3.1-flash-lite`). If all fail, wait a moment and retry.
- **Scanned PDF warning:** PyPDF requires text-based PDFs. Re-export your resume as a PDF from Word, Google Docs, or Canva.
- **`ImportError` after code update:** Stop Streamlit (`Ctrl + C`) and restart it so Python reloads updated `utils/` modules.

## Limitations
- Written text evaluation only (does not measure spoken voice, tone, or body language).
- Single-user local application (`placemate.db` without user login).
- Free-tier Gemini rate limits apply during peak traffic.
