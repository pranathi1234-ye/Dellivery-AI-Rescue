# 🚚 Dellivery AI Rescue

### AI-Powered Non-Delivery Report (NDR) Recovery Platform

🚀 **[OPEN LIVE PROJECT – Dellivery AI Rescue](https://dellivery-ai-rescue-ves1.vercel.app/)**

An intelligent delivery recovery platform designed to help logistics teams reduce failed deliveries through automated customer conversations, shipment monitoring, and operational analytics.

Dellivery AI Rescue transforms failed delivery attempts into recovery opportunities through customer-friendly conversations and intelligent delivery management workflows.

---

## Features

- Real-time NDR shipment monitoring
- AI-powered customer conversations
- Delivery reattempt scheduling
- Address correction workflow
- Operator takeover and management
- Analytics and visual dashboard
- Multilingual support (English, Hindi, Tamil)
- Dellivery TMS API integration


## 📊 Dashboard Overview

The dashboard provides:

- Total NDR shipments
- Open delivery exceptions
- Customer conversations
- Resolved cases
- NDR reason overview
- Quick operational actions
- Recent shipment records

## 🛠️ Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, JavaScript, Vite |
| UI & Charts | Recharts, Lucide React, CSS |
| Backend | Python, FastAPI |
| Database | SQLite, PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| API Integration | Dellivery TMS API |
| Frontend Deployment | Vercel |
| Backend Deployment | Render |
| Version Control | Git, GitHub |

## 📁 Project Structure

```text
Dellivery-AI-Rescue/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── conversation.py
│   │   ├── database.py
│   │   └── services/
│   ├── migrations/
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── NdrChart.jsx
│   ├── package.json
│   └── index.html
│
├── docs/
├── render.yaml
├── .gitignore
└── README.md
```

## ⚙️ Run Locally

### 1. Clone the Repository

```bash
git clone https://github.com/pranathi1234-ye/Dellivery-AI-Rescue.git

cd Dellivery-AI-Rescue
```

### 2. Backend Setup

Open a terminal:

```powershell
cd backend

python -m venv venv

.\venv\Scripts\Activate.ps1

pip install -r requirements.txt

Copy-Item .env.example .env
```

Configure the required environment variables in `backend/.env`.

Run database migrations:

```powershell
alembic upgrade head
```

Start the FastAPI server:

```powershell
uvicorn app.main:app --reload
```

Backend API:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 3. Frontend Setup

Open another terminal:

```powershell
cd frontend

npm install

Copy-Item .env.example .env.local
```

Configure the API URL in `.env.local`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Start the React application:

```powershell
npm run dev
```

Open the application:

`http://127.0.0.1:5173/`

## Environment Variables

Configure the following variables in the backend environment:

- `TMS_BASE_URL`
- `TMS_API_KEY`
- `DATABASE_URL`
- `CORS_ORIGINS`
- `ADMIN_API_KEY`
- `SESSION_SECRET`
- `ENVIRONMENT`

For production, configure these values securely through your hosting provider.

**Never commit `.env` files, API keys, passwords, database credentials, or private access tokens to GitHub.**

The frontend uses the public configuration variable:

`VITE_API_BASE_URL`

Never put private credentials in frontend environment variables.

##  Testing

### Backend Tests

From the backend directory:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

### Frontend Build

From the frontend directory:

```powershell
npm run build
```

### Frontend Lint

```powershell
npm run lint
```

## Deployment

The application uses:

- **Frontend:** Vercel
- **Backend:** Render
- **Database:** PostgreSQL

The frontend communicates with the backend through the configured API URL.

##  Important Notes

- The customer chat is a WhatsApp-style browser simulation, not a direct WhatsApp Business integration.
- Automated TMS behavior is mocked in tests.
- Live sandbox TMS write behavior is not claimed as verified.
- Production deployment requires secure environment variables and database configuration.

## Author

**Pranathi Yeruva**

B.Tech – Information Technology

GitHub: [@pranathi1234-ye](https://github.com/pranathi1234-ye)

---

###  Explore the Project

**[ Click Here to Open Dellivery AI Rescue](https://dellivery-ai-rescue-ves1.vercel.app/)**

