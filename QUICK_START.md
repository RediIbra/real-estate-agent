# Quick Start

## Local Run

### 1. Start backend

```bash
cd backend
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
# source venv/bin/activate

pip install -r requirements.txt
python run.py
```

Backend runs at `http://localhost:8000`.

### 2. Start frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173`.

### 3. Start local LLM (Ollama)

```bash
ollama pull mistral:latest
ollama serve
```

## Docker Run

### 1. Production-style containers

```bash
docker compose -f docker-compose.yml up --build
```

Open:
- Frontend: `http://localhost:5173`
- Backend health: `http://localhost:8000/health`

Stop:

```bash
docker compose -f docker-compose.yml down
```

### 2. Development containers (hot reload)

```bash
docker compose -f docker-compose.dev.yml up
```

Stop:

```bash
docker compose -f docker-compose.dev.yml down
```

## Troubleshooting

- If Docker commands fail, open Docker Desktop and wait for engine startup.
- If port is busy, stop existing process using that port, then rerun command.
- If frontend loads but API fails, make sure backend container/process is running.
