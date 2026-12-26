# Dellivery AI Rescue

### AI-Powered Non-Delivery Report (NDR) Recovery Platform

\<p align="center">   \<strong>Transforming failed deliveries into successful delivery opportunities.\</strong> \</p>

\<p align="center">    \<a href="[https://dellivery-ai-rescue-ves1.vercel.app/](https://dellivery-ai-rescue-ves1.vercel.app/)">\<strong>LIVE DEMO – OPEN PROJECT\</strong>\</a>   \&nbsp; | \&nbsp;    \<a href="[https://github.com/pranathi1234-ye/Dellivery-AI-Rescue](https://github.com/pranathi1234-ye/Dellivery-AI-Rescue)">GitHub Repository\</a> \</p>

---

## Overview

**Dellivery AI Rescue** is a delivery recovery and operations management platform designed to help logistics teams handle failed delivery attempts efficiently.

The platform provides a centralized dashboard to monitor Non-Delivery Reports (NDRs), manage customer conversations, coordinate delivery reattempts, and analyze delivery failure patterns.

It combines a React frontend with a FastAPI backend and integrates with the Dellivery Transportation Management System (TMS).

## Key Features

- **NDR Monitoring:** Track failed deliveries and shipment exceptions.
- **Customer Conversations:** Manage customer interactions through a WhatsApp-style chat interface.
- **Delivery Reattempts:** Collect customer preferences for another delivery attempt.
- **Address Correction:** Support delivery address correction workflows.
- **Operator Management:** Allow operators to monitor and take over conversations.
- **Analytics Dashboard:** Visualize delivery failures and recovery insights.
- **Multilingual Support:** Support English, Hindi, and Tamil conversations.
- **TMS Integration:** Retrieve shipment information through the Dellivery TMS API.

## Technology Stack

| Layer               | Technologies                |
| ------------------- | --------------------------- |
| Frontend            | React, JavaScript, Vite     |
| UI and Charts       | CSS, Recharts, Lucide React |
| Backend             | Python, FastAPI             |
| Database            | SQLite, PostgreSQL          |
| ORM                 | SQLAlchemy                  |
| Database Migrations | Alembic                     |
| API Integration     | Dellivery TMS API           |
| Frontend Hosting    | Vercel                      |
| Backend Hosting     | Render                      |
| Version Control     | Git, GitHub                 |

## Project Structure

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

## Getting Started

Follow these instructions to run the project locally.

### Prerequisites

- Python 3.12 or later
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/pranathi1234-ye/Dellivery-AI-Rescue.git

cd Dellivery-AI-Rescue
```

### 2. Backend Setup

Open a terminal and run:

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

Start the backend server:

```powershell
uvicorn app.main:app --reload
```

Backend URL: `http://127.0.0.1:8000`

API documentation: `http://127.0.0.1:8000/docs`

### 3. Frontend Setup

Open a second terminal:

```powershell
cd frontend

npm install

Copy-Item .env.example .env.local
```

Configure the backend URL in `.env.local`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Start the frontend:

```powershell
npm run dev
```

Open the application:

`http://127.0.0.1:5173/`

## Environment Variables

The backend requires the following configuration:

| Variable         | Purpose                  |
| ---------------- | ------------------------ |
| `TMS_BASE_URL`   | TMS API base URL         |
| `TMS_API_KEY`    | TMS authentication       |
| `DATABASE_URL`   | Database connection      |
| `CORS_ORIGINS`   | Allowed frontend origins |
| `ADMIN_API_KEY`  | Operator authentication  |
| `SESSION_SECRET` | Session security         |
| `ENVIRONMENT`    | Application environment  |

The frontend uses:

`VITE_API_BASE_URL`

**Security:** Keep API keys, database credentials, passwords, and secret configuration files private. Never commit `.env` files to GitHub.

## Testing

### Backend Tests

Run from the `backend` directory:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

### Frontend Build

Run from the `frontend` directory:

```powershell
npm run build
```

## Deployment

The application uses the following deployment architecture:

- **Frontend:** Vercel
- **Backend:** Render
- **Database:** PostgreSQL

The frontend communicates with the FastAPI backend through `VITE_API_BASE_URL`.

## Important Notes

- The customer chat is a WhatsApp-style browser simulation, not a direct WhatsApp Business integration.
- Automated TMS behavior is mocked in tests.
- Live sandbox TMS write behavior is not claimed as verified.

## Author

**Pranathi Yeruva**

GitHub: [@pranathi1234-ye](https://github.com/pranathi1234-ye)

---

## Live Project

\<p align="center">
&#x20;  \<strong>Explore Dellivery AI Rescue\</strong>
&#x20; \<br/>\<br/>
&#x20; \<a href="[https://dellivery-ai-rescue-ves1.vercel.app/](https://dellivery-ai-rescue-ves1.vercel.app/)">\<strong>OPEN LIVE DEMO →\</strong>\</a>
\</p>
