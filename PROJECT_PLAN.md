# AI-Driven Email Management System - Project Plan

## Overview
An AI-powered email management system for real estate professionals using Smartsheet integration. Automatically generates email reply suggestions using LLM, allowing users to review and approve before sending.

---

## Tech Stack & Architecture

### **Frontend**
- **Framework**: React with Tailwind CSS (no TypeScript)
- **Hosting**: Vercel (free tier) or Netlify
- **Key Features**:
  - Email inbox view
  - AI-generated reply suggestions
  - Email compose/edit interface
  - Smartsheet integration dashboard

### **Backend**
- **Language**: Python 3.11+
- **Framework**: FastAPI (lightweight, async, great for API-driven apps)
- **Hosting**: Render.com / Railway.app / PythonAnywhere (free tier)
- **Key Features**:
  - Email API integration (Gmail/Outlook)
  - LLM orchestration
  - Smartsheet API wrapper
  - User authentication

### **Database**
- **Development**: SQLite (file-based, zero setup)
- **Production**: PostgreSQL (free tier on Railway/Render)
- **Schema**: Users, Emails, Drafts, Templates, Settings

### **LLM Options (Free/Testing)**
1. **Ollama** (🏆 RECOMMENDED for local testing - fully free)
   - Run locally: `ollama run mistral` or `ollama run llama2`
   - No API costs, no rate limits
   - Perfect for development
   
2. **Hugging Face Inference API** (free tier available)
   - Limited requests/month but free
   - Easy to migrate to paid later
   
3. **Google Generative AI** (Gemini API - free tier)
   - Google offers free tier with rate limits
   
4. **Local open models**:
   - Llama2, Mistral, Zephyr (via Hugging Face)

### **Email Integration**
- **Gmail API** (recommended for testing)
  - Free to use
  - OAuth2 flow
  - Read emails + send emails capability
- **Outlook/Microsoft Graph** (alternative)

### **Smartsheet Integration**
- **API**: Smartsheet REST API
- **Auth**: API token
- **Use Cases**:
  - Log email interactions
  - Update contact records
  - Track workflow status

---

## Project Structure

```
real-estate-agent/
├── backend/                      # Python FastAPI app
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI entry point
│   │   ├── config.py            # Environment variables
│   │   ├── models.py            # SQLAlchemy ORM models
│   │   ├── database.py          # Database setup
│   │   ├── routes/
│   │   │   ├── emails.py        # Email endpoints
│   │   │   ├── auth.py          # Authentication
│   │   │   ├── smartsheet.py    # Smartsheet integration
│   │   │   └── llm.py           # LLM inference endpoints
│   │   └── services/
│   │       ├── email_service.py # Gmail API wrapper
│   │       ├── llm_service.py   # LLM orchestration
│   │       └── smartsheet_service.py
│   ├── requirements.txt
│   ├── .env.example
│   └── run.py                   # Start development server
│
├── frontend/                     # React + Tailwind app
│   ├── src/
│   │   ├── components/
│   │   │   ├── EmailList.jsx
│   │   │   ├── EmailViewer.jsx
│   │   │   ├── ReplyDraft.jsx
│   │   │   └── Dashboard.jsx
│   │   ├── pages/
│   │   │   ├── Home.jsx
│   │   │   ├── Login.jsx
│   │   │   └── Settings.jsx
│   │   ├── services/
│   │   │   └── api.js          # API calls to backend
│   │   ├── App.jsx
│   │   └── index.css
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
│
├── docs/
│   ├── API.md                   # Backend API documentation
│   ├── SETUP.md                 # Development environment setup
│   └── DEPLOYMENT.md            # Deployment guide
│
├── .gitignore
├── PROJECT_PLAN.md              # This file
└── README.md
```

---

## Development Workflow

### Phase 1: Setup & Authentication
1. ✅ Initialize Python backend (FastAPI)
2. ✅ Initialize React frontend (Vite)
3. ✅ Setup SQLite database
4. ✅ Implement user authentication (JWT tokens)
5. ✅ Setup Gmail OAuth2 flow

### Phase 2: Email Management
1. ✅ Gmail API integration (fetch emails)
2. ✅ Store emails in database
3. ✅ Email list/detail views
4. ✅ Email preview component

### Phase 3: LLM Integration
1. ✅ Setup Ollama locally for testing
2. ✅ Create LLM service endpoint
3. ✅ Generate reply suggestions
4. ✅ UI for reviewing/editing replies

### Phase 4: Smartsheet Integration
1. ✅ Smartsheet API authentication
2. ✅ Update contacts on email interaction
3. ✅ Dashboard view of activities

### Phase 5: Polish & Deployment
1. ✅ Transition to PostgreSQL
2. ✅ Deploy backend (Render/Railway)
3. ✅ Deploy frontend (Vercel)
4. ✅ Setup Ollama on server OR use cloud LLM API

---

## Environment Variables (.env)

### Backend
```
DATABASE_URL=sqlite:///./email_management.db
GMAIL_CLIENT_ID=your_client_id
GMAIL_CLIENT_SECRET=your_client_secret
GMAIL_REDIRECT_URI=http://localhost:3000/callback
SMARTSHEET_API_TOKEN=your_token
LLM_API_URL=http://localhost:11434          # For local Ollama
JWT_SECRET=your_secret_key
FRONTEND_URL=http://localhost:5173
```

### Frontend
```
VITE_API_URL=http://localhost:8000
```

---

## Free Tools & Services (No Payment Required)

| Component | Service | Free Tier |
|-----------|---------|-----------|
| **LLM (Dev)** | Ollama (local) | Unlimited local access |
| **LLM (Production)** | Hugging Face / Google Gemini | Limited requests/month |
| **Frontend Hosting** | Vercel | Unlimited deployments |
| **Backend Hosting** | Render.com / Railway.app | 750 compute hours/month |
| **Database** | PostgreSQL (Render/Railway) | Free tier available |
| **Code Hosting** | GitLab | Free private repos |
| **Email API** | Gmail API | Free tier |
| **Smartsheet API** | Smartsheet | Developer/trial account |

---

## Next Steps

1. **Create project folders** and initialize repositories
2. **Setup backend**: FastAPI + SQLAlchemy + SQLite
3. **Setup frontend**: Vite + React + Tailwind
4. **Install Ollama** for local LLM testing
5. **Setup Gmail OAuth** credentials
6. **Build email fetching** endpoint first (foundation)

---

## Key Decisions Made

✅ **Python + FastAPI**: Fast, async, great for real-time features  
✅ **React + Tailwind**: Quick UI development without TypeScript overhead  
✅ **Ollama**: Zero-cost LLM testing locally, easy migration to cloud later  
✅ **SQLite → PostgreSQL**: Start simple, scale when needed  
✅ **Vercel + Render**: Free tiers perfect for MVP  
✅ **GitLab**: Your choice, good for private repos  

---

**Ready to scaffold the project structure? Let me know!**
