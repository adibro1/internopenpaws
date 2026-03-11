# Donor Retention Predictor (Prototype)

This repository is a working prototype for **DONOR-RETENTION-PREDICTOR**: a tool for nonprofit fundraising teams to **detect early churn risk** in recurring donors and **generate personalized re‑engagement messages** for review and sending.

## What you get

- **Churn risk scoring** from donor signals:
  - Donation history (recency/frequency/value, missed renewals)
  - Email engagement (opens/clicks trend)
  - Event participation
- **Dashboard** to prioritize outreach:
  - Lists donors ranked by risk
  - Donor detail + “Generate message” button
- **LLM integration (optional)**:
  - Uses Anthropic if `ANTHROPIC_API_KEY` is set
  - Falls back to a safe template if not set

## Repo structure

- `backend/`: FastAPI + Postgres + scoring + message generation
- `frontend/`: React (Vite) dashboard

## Quickstart (Docker)

Prereqs: Docker Desktop.

1. Start Postgres + API + UI:

```bash
docker compose up --build
```

2. Seed sample data + train a baseline model (one-time):

```bash
docker compose exec api python -m app.scripts.seed
docker compose exec api python -m app.scripts.train
```

3. Open:
- **API docs**: `http://localhost:8000/docs`
- **Dashboard**: `http://localhost:5173`

## Quickstart (Local, without Docker)

### Backend

```bash
cd backend
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
set DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/donors
uvicorn app.main:app --reload --port 8000
python -m app.scripts.seed
python -m app.scripts.train
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Product thinking (short)

- **Primary user**: fundraising/donor relations staff managing recurring donors.
- **Core workflow**:
  - Daily/weekly check “At‑risk donors”
  - Click donor → see why they’re risky (signals)
  - Generate a message → review/edit → send via existing tools
- **Why this works in real orgs**:
  - Teams already have donor + email + event data, but it’s fragmented.
  - This prototype shows how to unify signals into a **single actionable score**.
  - Message generation is **human-in-the-loop** to reduce brand risk.

## Notes / assumptions

- This is a prototype with **synthetic seed data**.
- The baseline model is intentionally simple (logistic regression) to keep it explainable.
- In production, you’d:
  - Train on real labeled churn outcomes
  - Add monitoring, drift checks, and role-based access
  - Integrate with CRM/email provider APIs

