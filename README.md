# Smart Inbox: Support & Lead Triage Hub

A small full-stack app. A user submits a customer inquiry; the backend asks an LLM (Google Gemini) to triage it into a **category**, **urgency**, **one-line summary** and **suggested reply**, saves everything to PostgreSQL, and a dashboard lets you review and update the status of each inquiry.

- **Live app:** _add your Vercel URL here_
- **API:** _add your Render URL here_

## Tech stack

| Layer | Choice |
|---|---|
| Frontend | React 18 + Vite + plain CSS (hosted on Vercel) |
| Backend | Python + Flask, gunicorn (hosted on Render) |
| Database | PostgreSQL on Supabase |
| LLM | Google Gemini API (free tier) via `google-genai` |

## Architecture

```
 Browser (React)                Flask API                       External
┌──────────────┐  POST /api/inquiries  ┌────────────────┐  ┌──────────────┐
│ Form         │ ────────────────────► │ 1. validate    │  │ Gemini API   │
│ Dashboard    │                       │ 2. triage ─────┼─►│ JSON schema  │
│ (filter,     │ ◄──────────────────── │ 3. validate    │◄─┤ response     │
│  status)     │   saved inquiry       │    LLM output  │  └──────────────┘
└──────────────┘                       │ 4. save ───────┼─► Supabase Postgres
        ▲   GET /api/inquiries         └────────────────┘
        └──── PATCH /api/inquiries/:id (status)
```

### API

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/inquiries` | Body `{name, contact, message}`. Triages with the LLM and saves. |
| `GET` | `/api/inquiries?status=New` | List inquiries (newest first), optional status filter. |
| `PATCH` | `/api/inquiries/:id` | Body `{status}` where status is `New`, `Reviewed` or `Resolved`. |
| `GET` | `/health` | Health check. |

### LLM output and fallback handling

1. Gemini is called with `response_mime_type="application/json"` and a Pydantic schema, so it returns `category`, `urgency`, `summary`, `suggested_reply`.
2. The response is **validated again in Python** (markdown code fences stripped; `category` must be one of Sales/Support/Appointment/Billing/Spam; `urgency` must be Low/Medium/High).
3. If the call times out (12 s), is rate limited (429), returns malformed JSON, or returns invalid values, **the app does not crash**. The inquiry is saved with `category = "Needs Manual Review"` and `urgency = "Medium"`, the error text is stored in the `error` column, and the error is logged.
4. The customer message is passed to the model as untrusted data (basic prompt-injection hardening), and input length is capped.

Run the tests (no API key or database needed): `cd backend && pytest -q`

## Project structure

```
backend/    Flask API (app.py), LLM logic (triage.py), DB access (db.py), tests
frontend/   React + Vite app (form, dashboard, API client)
schema.sql  Database table definition
```

## Local setup

**Prerequisites:** Python 3.10+, Node 18+, a Supabase project, a Gemini API key.

1. **Database:** in the Supabase SQL Editor, run `schema.sql`.
2. **Backend:**
   ```bash
   cd backend
   python -m venv .venv
   .venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
   pip install -r requirements.txt
   copy .env.example .env          # macOS/Linux: cp .env.example .env
   # edit .env: set DATABASE_URL and GEMINI_API_KEY
   python app.py                   # http://localhost:5000
   ```
3. **Frontend:**
   ```bash
   cd frontend
   npm install
   copy .env.example .env          # macOS/Linux: cp .env.example .env
   npm run dev                     # http://localhost:5173
   ```

## Environment variables

See `backend/.env.example` and `frontend/.env.example`. **Never commit a real `.env`.**

| Variable | Where | Purpose |
|---|---|---|
| `DATABASE_URL` | backend | Supabase Postgres connection string (transaction pooler) |
| `GEMINI_API_KEY` | backend | Google AI Studio key |
| `GEMINI_MODEL` | backend | Optional, default `gemini-3.5-flash-lite` |
| `FRONTEND_ORIGIN` | backend | Allowed CORS origin(s), comma-separated |
| `VITE_API_URL` | frontend | Base URL of the deployed backend |

## Deployment

**Backend (Render, Web Service)**
- Root directory: `backend`
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`
- Environment: `DATABASE_URL`, `GEMINI_API_KEY`, `FRONTEND_ORIGIN` (your Vercel URL), `PYTHON_VERSION=3.12.8`
- Note: on the free plan the service sleeps when idle, so the first request can take about 30 seconds.

**Frontend (Vercel)**
- Root directory: `frontend`, framework preset: Vite
- Environment: `VITE_API_URL` = your Render URL

## Edge cases handled

- LLM timeout, rate limit, network/auth error, malformed JSON, invalid enum values, JSON wrapped in markdown fences, missing API key: saved with the manual-review fallback.
- Invalid input (empty fields, bad email/phone, over-long message): rejected with a clear 400 error.
- Database errors return a clean JSON error instead of a stack trace.
