<<<<<<< HEAD
# InterviewPro AI — AI-Powered Mock Interview & Candidate Assessment Platform

A full-stack AI mock interview and candidate practice assessment platform built with **React + TypeScript + Tailwind CSS + Recharts**, **Python + FastAPI**, **MySQL** (with SQLAlchemy ORM and SQLite local-dev fallback), and **Google Gemini API** for contextual interview questions, follow-ups, and rubric-based answer evaluation.

> **Important Note:** AI-generated scores and feedback are practice estimates based on a configured rubric (`35%` Technical Correctness, `25%` Conceptual Understanding, `15%` Relevance, `15%` Explanation Clarity, `10%` Completeness) — not formal hiring assessments.

---

## Implemented Features

- **Authentication & Profile**: Registration, login, logout, DB-backed password reset flow, bcrypt password hashing, JWT authentication, protected routes, and candidate profile management.
- **Dashboard & Analytics**: Total interviews, average/best score, Recharts topic performance bar chart, recommended practice topics, and recent attempts table.
- **Interview Setup & Tailoring**: Role selection (`Java Developer`, `Python Developer`, `Data Analyst`, `Full Stack Developer`, `SQL Developer`, `Software Engineer`), experience level, difficulty, interview type (`Technical`, `HR`, `Communication`, `Fresher Campus`, `Coding`, `SQL`, `Mixed`), duration (`15`, `30`, `45` mins), quick-start fresher presets, custom topics, validated PDF resume parsing (`POST /api/resumes` with skill-gap extraction), and job description tailoring.
- **Communication & Fresher Coaching**: Dedicated `Communication` and `Fresher Campus` interview tracks (self-introductions, simplifying tech concepts, STAR behavioral stories, academic project ownership, handling "I don't know", workplace clarity), in-room STAR/PREP framework tips, and automated Communication & Delivery Coach metrics (word count, pacing, filler-word detection, structural cues).
- **AI Interviewer & Rubric Evaluation**: One-question-at-a-time room with timer, contextual follow-ups, adaptive difficulty, versioned prompts (`backend/app/prompts/v1.py`), Pydantic JSON validation, per-user rate limiting, and an offline/fallback rubric engine when `GEMINI_API_KEY` is unset or unavailable.
- **Voice Mode**: Optional browser Web Speech Recognition (speech-to-text) with live transcript editing before submission, Text-to-Speech question playback, explicit consent toggle, and seamless typed-answer fallback.
- **Sandboxed Coding Workspace**: Python & Java problem editor with constraints, sample I/O, and isolated subprocess execution (`backend/app/sandbox/runner.py`) with scrubbed environment variables, blocked OS/network/file imports, and strict per-test-case timeouts.
- **Performance Reports & PDF Export**: Overall & rubric/topic charts, personalized improvement plan, question-by-question breakdown, attempt history & comparison, and ReportLab PDF export (`GET /api/reports/{id}/pdf`).

---

## Local Setup & Run Commands

### 1. Backend Setup
```powershell
cd c:\hari\OneDrive\Desktop\mockintern\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` as needed:
- Set a strong `SECRET_KEY`.
- **MySQL**: Run `database/schema.sql` on your MySQL 8+ server and set:
  `DATABASE_URL=mysql+pymysql://<user>:<password>@localhost:3306/interviewpro_ai`
- **Local Dev Zero-Setup Fallback**: Keep `DATABASE_URL=sqlite:///./interviewpro_dev.db`.
- **Gemini AI**: Set `GEMINI_API_KEY=<your-key>`. If left blank or unavailable, the backend automatically uses the built-in rubric & question-bank fallback.

Run the backend API server:
```powershell
cd c:\hari\OneDrive\Desktop\mockintern\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup & Run
```powershell
cd c:\hari\OneDrive\Desktop\mockintern\frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser (Vite proxies `/api/*` to `http://127.0.0.1:8000`).

### 3. Run Automated Tests & Production Build
```powershell
# Backend Pytest suite (from workspace root)
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -v

# Frontend TypeScript check + Vite production build
npm --prefix frontend run build
```
=======
# mockbyAI
>>>>>>> ebf486a13e0f6e15bfbcd7d4e9ff371763eed4b1
