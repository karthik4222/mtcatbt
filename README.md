# MindCare – Mental Health Support Chatbot

MindCare is a production-ready prototype web platform for emotional support conversations, mood tracking, guided mental wellness exercises, and crisis escalation support.

## Evaluation

The mood classifier was evaluated on a 540-row balanced 6-class test split
built from `dair-ai/emotion`, `go_emotions`, and `tweet_eval/emotion`. Three
classifiers were scored end-to-end; full methodology, per-class F1, confusion
matrices, and limitations are in [`EVALUATION.md`](EVALUATION.md).

| classifier | macro-F1 | accuracy |
|---|---|---|
| keyword rules (current production) | 0.225 | 0.270 |
| zero-shot DistilBERT (`bhadresh-savani/distilbert-base-uncased-emotion`) | 0.460 | 0.563 |
| **fine-tuned DistilBERT** (this repo, 3 epochs on 2,520 train rows) | **0.709** | **0.711** |

Random-guess baseline for 6 balanced classes is 0.167. The fine-tuned model is
~4.3× random and ~1.5× the zero-shot baseline. Best checkpoint is in
`models/mood_classifier_finetuned/`. Reproducible from `notebooks/01_…` →
`notebooks/04_comparison.ipynb`.

## 1) Project Architecture

```text
mtcatbt/
├─ backend/
│  ├─ app/
│  │  ├─ api/
│  │  │  ├─ deps.py
│  │  │  ├─ routes_auth.py
│  │  │  ├─ routes_chat.py
│  │  │  ├─ routes_checkins.py
│  │  │  ├─ routes_dashboard.py
│  │  │  ├─ routes_exercises.py
│  │  │  └─ routes_health.py
│  │  ├─ core/
│  │  │  ├─ auth.py
│  │  │  ├─ config.py
│  │  │  └─ security.py
│  │  ├─ db/
│  │  │  ├─ base.py
│  │  │  ├─ models.py
│  │  │  └─ session.py
│  │  ├─ schemas/
│  │  │  ├─ auth.py
│  │  │  ├─ chat.py
│  │  │  ├─ checkin.py
│  │  │  ├─ dashboard.py
│  │  │  └─ exercise.py
│  │  ├─ services/
│  │  │  ├─ auth_service.py
│  │  │  ├─ chat_service.py
│  │  │  ├─ crisis.py
│  │  │  ├─ dashboard_service.py
│  │  │  ├─ exercises.py
│  │  │  ├─ gemini_client.py
│  │  │  └─ mood_classifier.py
│  │  ├─ flask_api.py
│  │  └─ main.py
│  ├─ scripts/
│  │  └─ init_db.py
│  ├─ .env.example
│  ├─ Dockerfile
│  └─ requirements.txt
├─ frontend/
│  ├─ src/
│  │  ├─ api/client.js
│  │  ├─ components/
│  │  │  ├─ AnonymousToggle.jsx
│  │  │  ├─ AuthCard.jsx
│  │  │  ├─ ChatWindow.jsx
│  │  │  ├─ DailyCheckInCard.jsx
│  │  │  ├─ Dashboard.jsx
│  │  │  ├─ DisclaimerBanner.jsx
│  │  │  ├─ ExercisesPanel.jsx
│  │  │  └─ VoiceInputButton.jsx
│  │  ├─ hooks/useSpeechToText.js
│  │  ├─ App.jsx
│  │  ├─ main.jsx
│  │  └─ styles.css
│  ├─ .env.example
│  ├─ Dockerfile
│  ├─ nginx.conf
│  ├─ package.json
│  ├─ tailwind.config.js
│  └─ vite.config.js
├─ docker-compose.yml
└─ README.md
```

## 2) Frontend (React + Tailwind + Chart.js)

- Chat UI with supportive responses, mood badge, and crisis resource display.
- Voice input via Web Speech API (`useSpeechToText`).
- Daily check-in form with required prompts.
- Guided exercises with text instructions + optional audio guidance via `speechSynthesis`.
- Dashboard with mood trend graph (Chart.js), check-in streak, completed exercises count.
- Login/signup card with token-based authentication and logout.
- Anonymous mode toggle and persistent local session ID.
- Safety disclaimer visible in UI at all times.

## 3) Backend (FastAPI + Flask + SQLite + REST)

- Primary API server: FastAPI (`backend/app/main.py`)
- Secondary compatible API server: Flask (`backend/app/flask_api.py`)
- Encrypted conversation/check-in storage using Fernet (`core/security.py`).
- Crisis phrase detection and emergency escalation (`services/crisis.py`).
- Context-aware chat orchestration (`services/chat_service.py`).
- Complete authentication service with bcrypt password hashing and JWT access/refresh tokens (`services/auth_service.py`).
- Check-ins/exercise completion/streak/dashboard services (`services/dashboard_service.py`).

### Main REST Endpoints (FastAPI)

- `POST /api/chat/message`
- `POST /api/auth/signup`
- `POST /api/auth/login`
- `POST /api/auth/refresh`
- `POST /api/auth/logout`
- `GET /api/auth/me`
- `GET /api/chat/history/{session_id}`
- `GET /api/chat/history/me`
- `POST /api/checkins`
- `GET /api/checkins/me?days=30`
- `GET /api/checkins/{session_id}?days=30`
- `GET /api/exercises`
- `POST /api/exercises/complete`
- `GET /api/exercises/completed/me`
- `GET /api/exercises/completed/{session_id}`
- `GET /api/dashboard/me?days=30`
- `GET /api/dashboard/{session_id}?days=30`
- `GET /api/health`

## 4) Sentiment Model Integration (BERT/LSTM requirement)

Implemented with transformer-based DistilBERT emotion classifier:

- Model: `bhadresh-savani/distilbert-base-uncased-emotion`
- Service: `backend/app/services/mood_classifier.py`
- Mapped to required mood classes:
  - Happy
  - Sad
  - Anxious
  - Angry
  - Stressed
  - Neutral

If model loading fails, the service falls back to deterministic keyword/rule-based scoring.
For low-latency mode, transformer inference is disabled by default (`ENABLE_TRANSFORMER_SENTIMENT=false`).

## 5) Gemini API Integration

Gemini integration is in `backend/app/services/gemini_client.py`.

- Uses `google-generativeai`
- Pulls API key from `GEMINI_API_KEY`
- Injects safety prompt:
  - empathetic support
  - no diagnosis/prescriptions
  - practical coping steps

Fallback responses are used automatically if Gemini is unavailable.

## 6) Database Schema (SQLite3)

Schema is defined via SQLAlchemy models in `backend/app/db/models.py`:

- `users`
  - `id` (PK, session ID)
  - `is_anonymous`
  - `created_at`
- `conversations`
  - `id` (PK)
  - `user_id` (FK -> users.id)
  - `created_at`
- `messages`
  - `id` (PK)
  - `conversation_id` (FK -> conversations.id)
  - `sender` (user/bot)
  - `encrypted_text`
  - `mood_label`
  - `mood_score`
  - `is_crisis`
  - `created_at`
- `daily_checkins`
  - `id` (PK)
  - `user_id` (FK -> users.id)
  - `checkin_date` (unique per user/day)
  - `feeling_encrypted`
  - `smile_encrypted`
  - `mood_label`
  - `mood_score`
  - `created_at`
- `exercise_completions`
  - `id` (PK)
  - `user_id` (FK -> users.id)
  - `exercise_slug`
  - `completed_date`
  - `created_at`
  - unique per user/exercise/day
- `auth_users`
  - `id` (PK)
  - `email` (unique)
  - `password_hash` (bcrypt)
  - `is_active`
  - `created_at`
  - `last_login_at`
- `refresh_tokens`
  - `id` (PK)
  - `user_id` (FK -> auth_users.id)
  - `token_id` (JWT jti, unique)
  - `expires_at`
  - `revoked_at`
  - `created_at`

## 7) Voice Input Implementation

- Browser speech recognition is implemented in `frontend/src/hooks/useSpeechToText.js`.
- Uses:
  - `window.SpeechRecognition` OR
  - `window.webkitSpeechRecognition`
- Transcript is inserted into the chat input and sent normally.

## 8) Crisis Detection & Escalation Logic

In `backend/app/services/crisis.py`:

- Detects high-risk phrases (for example: `I want to die`, `I want to hurt myself`, `I can’t handle life`).
- If detected:
  - normal AI generation is bypassed
  - crisis-support response is sent immediately
  - emergency resources are returned:
    - 988 Lifeline
    - 911
    - Crisis Text Line

## 9) Setup Instructions

### Prerequisites

- Python 3.11+
- Node.js 20+
- npm

### Backend setup

```bash
cd backend
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python scripts/init_db.py
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Alternative Flask server:

```bash
cd backend
python -m app.flask_api
```

### Frontend setup

```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```

Frontend default URL: `http://localhost:5173`  
Backend default URL: `http://localhost:8000`

## 10) Deployment Guide

### Docker Compose (recommended for prototype)

1. Copy `backend/.env.example` to `backend/.env` and configure keys.
2. Set strong values for `JWT_SECRET_KEY` and `ENCRYPTION_KEY` in production.
3. Run:

```bash
docker compose up --build
```

Services:
- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000`

### Cloud deployment split

- Backend:
  - Deploy `backend/` to Render, Railway, Fly.io, or ECS.
  - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
  - Provision persistent volume for SQLite or migrate to PostgreSQL for scale.
- Frontend:
  - Deploy `frontend/` to Vercel/Netlify/Cloudflare Pages.
  - Set `VITE_API_BASE_URL` to hosted backend API URL.

## 11) Safety & Privacy Notes

- Anonymous mode enabled by default.
- Stored messages/check-ins are encrypted at rest with Fernet.
- Crisis phrases trigger escalation resources, not normal chatbot flow.
- UI disclaimer states this is not a substitute for professional care.
