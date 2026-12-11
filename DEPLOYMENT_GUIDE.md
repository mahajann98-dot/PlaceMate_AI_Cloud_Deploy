# PlaceMate AI — GitHub & Streamlit Community Cloud Deployment Guide

This deployment folder (`PlaceMate_AI_Cloud_Deploy`) is a clean, privacy-safe copy of **PlaceMate AI** ready for **GitHub** and **Streamlit Community Cloud**. Your personal `placemate.db` and `.env` file have been excluded so no private data or API keys are ever published.

---

## 1. Required Secrets
You only need **one** required secret:
- `GEMINI_API_KEY` — Your free Google Gemini API key from [Google AI Studio](https://aistudio.google.com/).

Optional model overrides (defaults already work):
- `GEMINI_MODEL = "gemini-3.5-flash-lite"`
- `GEMINI_FALLBACK_MODELS = "gemini-3.5-flash,gemini-3.1-flash-lite"`

---

## 2. Step-by-Step: Upload to GitHub
1. Create a free account at [GitHub](https://github.com/) and create a **New Repository** (e.g., `placemate-ai`).
2. Upload **only the contents of `PlaceMate_AI_Cloud_Deploy/`** to that repository (or push it via Git):
   ```powershell
   cd PlaceMate_AI_Cloud_Deploy
   git init
   git add .
   git commit -m "Initial PlaceMate AI cloud deployment"
   git branch -M main
   git remote add origin https://github.com/<your-username>/placemate-ai.git
   git push -u origin main
   ```
3. Confirm `.env`, `.venv/`, and `placemate.db` are **NOT** in your GitHub repository.

---

## 3. Step-by-Step: Deploy on Streamlit Community Cloud
1. Go to [share.streamlit.io](https://share.streamlit.io/) and sign in with your GitHub account.
2. Click **Create app** → **Yup, I have an app**.
3. Fill in:
   - **Repository:** `<your-username>/placemate-ai`
   - **Branch:** `main`
   - **Main file path:** `app.py`
4. Click **Advanced settings...** → **Secrets** and paste:
   ```toml
   GEMINI_API_KEY = "paste_your_actual_gemini_api_key_here"
   ```
5. Click **Deploy!** Streamlit Cloud will install `requirements.txt` and launch PlaceMate AI on a public `https://*.streamlit.app` URL.

---

## 4. Important Cloud Persistence & Architecture Notes
- **Multi-User Authentication & Data Isolation:** Every student registers with their own email and PBKDF2-SHA256 hashed password. All profiles, resumes, job matches, mock interviews, evaluations, GD sessions, chats, roadmaps, and Light/Dark theme preferences are strictly isolated by `user_id`.
- **Ephemeral SQLite on Streamlit Community Cloud:** Local SQLite (`placemate.db`) persists across restarts on a local machine or persistent volume, **but Streamlit Community Cloud uses an ephemeral container filesystem**. On Streamlit Cloud, accounts and assessment records reset when the container sleeps, restarts, or redeploys.
- **Permanent Cloud Persistence Option:** For permanent multi-user persistence across Streamlit Cloud restarts, configure a managed external database (such as PostgreSQL / Supabase) instead of local SQLite.
- **API Quota:** Public visitors share your `GEMINI_API_KEY` free-tier rate limit.
