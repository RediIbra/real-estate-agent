# Docker Run Guide

## What this starts

- `backend` (FastAPI) on `http://localhost:8000`
- `frontend` (Nginx serving Vite build) on `http://localhost:5173`

Frontend proxies API routes (`/api`, `/emails`, `/llm`, `/smartsheet`, `/dashboard`, `/health`) to the backend container.

## Start

```bash
docker compose -f docker-compose.yml up --build
```

## Start (Development with Hot Reload)

```bash
docker compose -f docker-compose.dev.yml up --build
```

This mode runs:
- FastAPI with `--reload`
- Vite dev server with HMR on port `5173`
- Polling file watchers for reliable save detection on Windows

After first run, use this for normal day-to-day development:

```bash
docker compose -f docker-compose.dev.yml up
```

In dev mode, code changes are picked up automatically when you save. You do not need to rebuild containers for normal `.py`, `.jsx`, `.js`, or `.css` edits.

Rebuild only when dependencies/config change (for example `requirements.txt`, `frontend/package.json`, or Dockerfiles):

```bash
docker compose -f docker-compose.dev.yml up --build
```

Stop dev mode with:

```bash
docker compose -f docker-compose.dev.yml down
```

## Stop

```bash
docker compose -f docker-compose.yml down
```

## Run Frontend and Backend Separately

Your setup already uses two separate containers:
- `backend` container (FastAPI)
- `frontend` container (Vite or Nginx depending on compose file)

Start only backend (dev):

```bash
docker compose -f docker-compose.dev.yml up -d backend
```

Start only frontend (dev) without auto-starting dependencies:

```bash
docker compose -f docker-compose.dev.yml up -d frontend --no-deps
```

Stop one service at a time (dev):

```bash
docker compose -f docker-compose.dev.yml stop backend
docker compose -f docker-compose.dev.yml stop frontend
```

Check status:

```bash
docker compose -f docker-compose.dev.yml ps
```

## Fully Separate Docker Desktop Apps

If you want frontend and backend to appear as completely separate top-level entries in Docker Desktop, use:

- `docker-compose.backend.yml` (project name: `real-estate-backend`)
- `docker-compose.frontend.yml` (project name: `real-estate-frontend`)

Start split apps:

```bash
docker compose -f docker-compose.backend.yml up -d
docker compose -f docker-compose.frontend.yml up -d
```

Stop split apps:

```bash
docker compose -f docker-compose.frontend.yml down
docker compose -f docker-compose.backend.yml down
```

Notes:
- Frontend routes API traffic to backend through `http://host.docker.internal:8000`.
- Start backend first, then frontend.

## Reset containers and volumes

```bash
docker compose -f docker-compose.yml down -v
```

## Notes

- Backend environment values are loaded from `backend/.env`.
- Database is persisted in the named volume `backend_data`.
- The backend container forces SQLite path to `/app/data/email_management.db`.
- In Docker, backend uses `LLM_API_URL=http://host.docker.internal:11434` so it can reach Ollama running on your host machine.
- If UI feels slower in Docker Desktop on Windows, this is expected vs native run. The biggest latency source is usually LLM calls; ensure Ollama is running locally before testing reply generation.

## Troubleshooting: 504 on AI Reply Generation

If you see `Request failed with status code 504`, rebuild and restart the Docker stack so updated Nginx proxy timeouts are applied:

```bash
docker compose -f docker-compose.yml down
docker compose -f docker-compose.yml up --build
```

Also verify Ollama is healthy on host:

```bash
curl http://127.0.0.1:11434/api/tags
```
