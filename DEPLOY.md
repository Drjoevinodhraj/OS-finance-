# QuantWise Deployment Guide

## Quick Start (Local)

```bash
# Start all services
docker compose up -d

# Or run natively
source .venv/bin/activate
uvicorn app.backend.main:app --port 8000 &
uvicorn app.backend.europe_server:app --port 8001 &
cd app/frontend && npm run dev
```

## Option 1: Railway (Recommended)

```bash
# Install Railway CLI
brew install railway

# Login and deploy
railway login
railway init
railway up
```

Set environment variables:
- `PORT=8000`
- `OPENAI_API_KEY` (optional)
- `NEWS_API_KEY` (optional)

## Option 2: Fly.io

```bash
# Install flyctl
brew install flyctl

# Launch
fly launch
fly deploy
```

## Option 3: Vercel + Render

**Frontend (Vercel):**
- Import `app/frontend/` as a Vite project
- Add env: `VITE_API_URL=https://your-backend.railway.app`

**Backend (Render):**
- Deploy as Web Service from this repo
- Start command: `uvicorn app.backend.main:app --host 0.0.0.0 --port $PORT`
- Add a second service for Europe: `uvicorn app.backend.europe_server:app --host 0.0.0.0 --port $PORT`

## Architecture

```
Frontend (:5173) → proxy → Backend Main (:8000)  — 73 API routes
                   proxy → Backend Europe (:8001) — 9 EU routes
```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | No | GPT analysis (falls back to deterministic) |
| `NEWS_API_KEY` | No | News API (falls back to dummy data) |
| `PORT` | Yes | Server port (Railway/Fly set automatically) |
