# Setup Guide

## Prerequisites
- Python 3.11+
- Node.js 18+ and npm
- Git
- Ollama (for local LLM)

## Backend Setup

### 1. Create Python Virtual Environment
```bash
cd backend
python -m venv venv

# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables
```bash
# Copy the example
cp .env.example .env

# Edit .env and add your API credentials
# - Gmail OAuth credentials
# - Smartsheet API token
# - JWT secret
```

### 4. Run Database Migrations
```bash
python run.py
# The database will be created automatically on first run
```

### 5. Start Development Server
```bash
python run.py
# Server will run at http://localhost:8000
```

## Frontend Setup

### 1. Install Dependencies
```bash
cd frontend
npm install
```

### 2. Create Environment File
```bash
# Create a .env.local file
cat > .env.local << EOF
VITE_API_URL=http://localhost:8000
EOF
```

### 3. Start Development Server
```bash
npm run dev
# Frontend will run at http://localhost:5173
```

## LLM Setup (Ollama for Local Testing)

### 1. Install Ollama
- Download from https://ollama.ai
- Install and run

### 2. Pull a Model
```bash
ollama pull mistral
# Or use: ollama pull llama2
```

### 3. Verify It's Running
```bash
curl http://localhost:11434/api/tags
```

## Gmail API Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable Gmail API
4. Create OAuth 2.0 credentials (Desktop application)
5. Download credentials JSON
6. Add to `.env`:
   ```
   GMAIL_CLIENT_ID=your_client_id
   GMAIL_CLIENT_SECRET=your_client_secret
   ```

## Smartsheet API Setup

1. Go to [Smartsheet](https://www.smartsheet.com/)
2. Generate API token in settings
3. Add to `.env`:
   ```
   SMARTSHEET_API_TOKEN=your_token
   ```

## Running the Full Stack

### Terminal 1 (Ollama)
```bash
ollama serve
```

### Terminal 2 (Backend)
```bash
cd backend
source venv/bin/activate  # On Windows: venv\Scripts\activate
python run.py
```

### Terminal 3 (Frontend)
```bash
cd frontend
npm run dev
```

Now visit http://localhost:5173 in your browser!

## Troubleshooting

### "Connection refused" on backend
- Make sure Python backend is running on port 8000
- Check `python run.py` output for errors

### "Cannot connect to LLM"
- Make sure Ollama is running: `ollama serve`
- Verify at http://localhost:11434

### Gmail authentication fails
- Ensure credentials are correctly set in .env
- Check Google OAuth consent screen is configured

### Database errors
- Delete `email_management.db` if corrupted
- Re-run `python run.py` to recreate
