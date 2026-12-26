# Dellivery AI Rescue

**AI-Powered Non-Delivery Report (NDR) Recovery Platform**

Dellivery AI Rescue helps logistics teams recover failed delivery attempts through intelligent, customer-friendly conversations and an operations dashboard.

## Features

- NDR shipment monitoring dashboard
- Customer conversation management
- Delivery reattempt and address correction workflows
- Operator takeover and management
- Analytics and delivery failure insights
- Dellivery TMS API integration
- English, Hindi, and Tamil conversation support

## Technology Stack

**Frontend:** React, Vite, JavaScript, Recharts, Lucide

**Backend:** Python, FastAPI, SQLAlchemy

**Database:** SQLite for local development; PostgreSQL for production

**Deployment:** Vercel and Render

## Project Structure

- `frontend/` – React application
- `backend/app/` – FastAPI backend and conversation engine
- `backend/migrations/` – Database migrations
- `docs/` – Project documentation

## Run Locally

### Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

### Frontend

```powershell
cd frontend
npm ci
Copy-Item .env.example .env.local
npm run dev
```

## Environment Variables

Configure backend secrets in `backend/.env`. Never commit API keys, passwords, or secret configuration files.

Set the frontend API URL using `VITE_API_BASE_URL`.

## Important Note

The customer chat is a WhatsApp-style browser simulation, not a direct WhatsApp Business integration. Automated TMS behavior is mocked in tests; live TMS write behavior is not claimed as verified.

## Author

**Pranathi Yeruva**

GitHub: [pranathi1234-ye](https://github.com/pranathi1234-ye)
