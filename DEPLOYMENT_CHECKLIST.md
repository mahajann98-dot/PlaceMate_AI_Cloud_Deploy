# PlaceMate AI — Cloud Deployment Checklist

Use this checklist before pushing `PlaceMate_AI_Cloud_Deploy/` to GitHub and deploying on **Streamlit Community Cloud**.

---

## 1. Pre-Upload Privacy & File Exclusions
- [ ] Confirm `.env` (with your real `GEMINI_API_KEY`) is **NOT** in the folder.
- [ ] Confirm `placemate.db` (your personal database) is **NOT** in the folder.
- [ ] Confirm `.venv/`, `__pycache__/`, `*.pyc`, and `*.log` files are **NOT** in the folder.
- [ ] Confirm `.gitignore` includes `.env`, `*.db`, `.venv/`, `__pycache__/`, and `.streamlit/secrets.toml`.
- [ ] Confirm `.env.example` contains only a placeholder (`GEMINI_API_KEY=your_gemini_api_key_here`).

## 2. Application & Dependency Checks
- [ ] Entry point is `app.py` at the root of the repository.
- [ ] `requirements.txt` includes `streamlit`, `google-genai`, `python-dotenv`, `pypdf`, `fpdf2`, `plotly`, and `pydantic`.
- [ ] All 9 pages exist inside `app_pages/` and all 6 AI agent modules exist inside `utils/`.
- [ ] File paths use forward slashes (`/`) or `pathlib.Path` (Linux-compatible).

## 3. Streamlit Community Cloud Configuration
- [ ] Repository connected on [share.streamlit.io](https://share.streamlit.io/) with main file path `app.py`.
- [ ] Added `GEMINI_API_KEY = "your_actual_key"` in **App Settings → Secrets**.
- [ ] Confirmed **Settings** page in the deployed app shows `GEMINI_API_KEY is configured securely`.

## 4. Post-Deploy Functional Verification
- [ ] **Dashboard:** Loads with dummy student profile (`Aarav Sharma`) and Shared Public Demo notice.
- [ ] **PDF Upload & Resume Analysis (Agent 1):** Upload a sample text-based PDF, run analysis, and click **Download PDF Report**.
- [ ] **Job Matcher (Agent 2):** Match the analyzed resume against a sample JD.
- [ ] **AI Mock Interview (Agent 3) & Answer Evaluator (Agent 4):** Run a quick Q&A and download the PDF evaluation report.
- [ ] **GD Preparation (Agent 5):** Generate a topic, run 1 round, finish, and download the PDF report.
- [ ] **Placement Readiness & AI Career Coach (Agent 6):** Verify weighted readiness score, PDF download, coach chat, and 30-day roadmap.

## 5. Known Cloud Demo Limitations
- **No Multi-User Authentication:** Concurrent public visitors share the same single-user SQLite container.
- **Ephemeral Storage:** Streamlit Cloud resets `placemate.db` on app sleep, restart, or redeployment.
