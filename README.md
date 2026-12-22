# Dellivery AI Rescue

A FastAPI and React operations console for NDR recovery. Customer conversations are deterministic and support English, Hindi, and Tamil. The browser chat is a WhatsApp-style simulation; it is not a WhatsApp Business integration.

## Architecture

- `frontend/`: React 19, Vite, Recharts, Lucide.
- `backend/app/`: FastAPI API, deterministic conversation engine, SQLAlchemy data layer, and Dellivery TMS client.
- `backend/migrations/`: Alembic schema revisions.
- The TMS remains the source of shipment records. NDR reads are cached briefly. Conversations, messages, operational events, brand configuration, and confirmed TMS write responses are stored locally.

## Local setup

### Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Set TMS_API_KEY in backend/.env using the sandbox key
alembic upgrade head
uvicorn app.main:app --reload
```

API: `http://127.0.0.1:8000`; health: `/health`; OpenAPI: `/docs`.

### Frontend

```powershell
cd frontend
npm ci
Copy-Item .env.example .env.local
npm.cmd run dev
```

The default API base is `http://127.0.0.1:8000`. Set `VITE_API_BASE_URL` to override it. Vite must be restarted after environment changes.

## Environment variables

Backend `.env.example` lists TMS, database, CORS, operator key, session signing secret, and environment settings. Keep `.env` out of Git. Never place a secret in frontend variables. Operators sign in through the backend; the key is exchanged for an eight-hour signed HttpOnly cookie. Set `SESSION_SECRET` and `ADMIN_API_KEY` to different random values of at least 32 characters in production. HTTPS is required for secure production cookies.

Frontend only accepts public `VITE_` settings. Never store secrets there.

## Database and migrations

Local default: `sqlite:///./dellivery_rescue.db` (relative to backend working directory). Production should use managed PostgreSQL via `DATABASE_URL` and a PostgreSQL SQLAlchemy driver. Run `alembic upgrade head` before starting a deployment. Startup metadata initialization is retained for first-run local convenience.

## Tests

From `backend`:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

From `frontend`:

```powershell
npm.cmd run build
npm.cmd run lint
```

Automated TMS behavior is mocked. Live sandbox read and write behavior is not claimed as verified.

## Deployment outline

- Deploy FastAPI as a Render web service using `backend/` and `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- Attach managed PostgreSQL and configure `DATABASE_URL`, `TMS_BASE_URL`, `TMS_API_KEY`, `ADMIN_API_KEY`, and exact frontend origin(s) in `CORS_ORIGINS` as platform secrets/settings.
- Deploy `frontend/` as a Vercel Vite project. Set `VITE_API_BASE_URL` to the HTTPS backend URL, rebuild, and add that exact origin to backend `CORS_ORIGINS`.
- Verify `/health`, migrations, API CORS, frontend build, and one controlled read after deployment. Do not repeat TMS writes; use stable idempotency keys and inspect prior operation records first.

No deployment has been performed. Git remote/credentials are not connected in this workspace.

