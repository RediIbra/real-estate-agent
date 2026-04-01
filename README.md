# Mailbotics

An intelligent email management system for real estate professionals that leverages AI to automatically generate email replies and integrates with Smartsheet for CRM functionality.

## Features

- **AI-Powered Replies** — Automatically generate professional email replies using OpenAI or Ollama
- **Microsoft 365 Integration** — Sync and manage emails via Microsoft 365 / Outlook
- **Smartsheet CRM Sync** — Log interactions and update contact records automatically
- **Analytics Dashboard** — Track emails, replies, and activity with infinite scroll history
- **Profile-Linked Signature** — AI replies include your configured professional signature
- **Secure Auth** — JWT authentication with Microsoft OAuth 2.0
- **Responsive UI** — Modern interface built with React and Tailwind CSS, mobile-friendly

## 📚 New to This Project?

**👉 Start here:** [**Beginner's Guide**](docs/BEGINNER_GUIDE.md)

If you're new to this project or setting it up for the first time, check out our comprehensive beginner's guide that covers:
- ✅ How to install Python, Node.js, and other prerequisites
- ✅ Step-by-step instructions to get OpenAI API keys
- ✅ How to set up Microsoft Azure App Registration
- ✅ Complete project configuration and setup
- ✅ How to run the application
- ✅ Common troubleshooting tips

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Docker Desktop (optional)

### Option A: Run Locally

1. **Backend**
   ```bash
   cd backend
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS/Linux
   source venv/bin/activate

   pip install -r requirements.txt
   python run.py
   ```

2. **Frontend**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

3. **Open app**
   - Frontend: `http://localhost:5173`
   - Backend health: `http://localhost:8000/health`

### Option B: Run With Docker

```bash
# Start backend
docker compose -f docker-compose.backend.yml up -d
# Start frontend
docker compose -f docker-compose.frontend.yml up -d
```

```bash
# Stop containers
docker compose -f docker-compose.backend.yml down
docker compose -f docker-compose.frontend.yml down
```

## Project Structure

```
real-estate-agent/
├── backend/                 # Python FastAPI backend
│   ├── app/
│   │   ├── routes/          # API endpoints (auth, emails, llm, dashboard, smartsheet)
│   │   ├── services/        # Business logic & integrations
│   │   ├── models.py        # Database models
│   │   └── main.py          # FastAPI app entry point
│   ├── requirements.txt
│   └── run.py
├── frontend/                # React + Tailwind frontend
│   ├── src/
│   │   ├── components/      # Reusable UI components
│   │   ├── pages/           # Dashboard, Inbox, Settings, Login
│   │   └── services/        # Axios API integration
│   ├── package.json
│   └── vite.config.js
└── docs/                    # Documentation
    ├── SETUP.md
    ├── API.md
    └── DEPLOYMENT.md
```

## Technology Stack

### Backend
- **Framework**: FastAPI (async)
- **Database**: SQLite (dev) / PostgreSQL (prod) via SQLAlchemy
- **Authentication**: JWT + Microsoft OAuth 2.0
- **Integrations**: Microsoft 365 API, Smartsheet API
- **LLM**: OpenAI GPT or Ollama (local)

### Frontend
- **Framework**: React 18
- **Styling**: Tailwind CSS
- **Build**: Vite
- **HTTP Client**: Axios

## API Endpoints

### Authentication (`/auth`)
- `POST /auth/register` — Register new user
- `POST /auth/login` — Login
- `GET /auth/microsoft/auth-url` — Get Microsoft OAuth URL
- `GET /auth/microsoft/callback` — OAuth callback
- `GET /auth/me` — Get current user profile
- `POST /auth/sync-email-now` — Trigger manual email sync

### Emails (`/emails`)
- `GET /emails/` — List emails (paginated)
- `GET /emails/{id}` — Get email details
- `POST /emails/sync` — Sync Microsoft 365 emails
- `POST /emails/{id}/send-reply` — Send reply

### LLM (`/llm`)
- `POST /llm/generate-reply` — Generate AI reply
- `GET /llm/status` — Check LLM health

### Dashboard (`/dashboard`)
- `GET /dashboard/stats` — Get email/reply statistics
- `GET /dashboard/activity` — Get recent activity (paginated, keeps last 400 records)

### Smartsheet (`/smartsheet`)
- `GET /smartsheet/contacts` — Get contacts
- `POST /smartsheet/sync-contact` — Sync contact
- `POST /smartsheet/update-workflow` — Update workflow status

See [API Documentation](docs/API.md) for full endpoint specs.

## Configuration

### Backend (`backend/.env`)
```
DATABASE_URL=sqlite:///./email_management.db

# Microsoft 365 OAuth
MICROSOFT_CLIENT_ID=your_client_id
MICROSOFT_CLIENT_SECRET=your_client_secret
MICROSOFT_REDIRECT_URI=http://localhost:8000/auth/microsoft/callback

# JWT
JWT_SECRET=your_secret_key
JWT_EXPIRATION_HOURS=24

# LLM
LLM_API_URL=https://api.openai.com
LLM_MODEL=gpt-3.5-turbo
OPENAI_API_KEY=your_openai_api_key

# Smartsheet
SMARTSHEET_API_TOKEN=your_token

# CORS
FRONTEND_URL=http://localhost:5173
ALLOWED_ORIGINS_CSV=http://localhost:5173

DEBUG=True
```

### Frontend (`frontend/.env.local`)
```
VITE_API_URL=http://localhost:8000
VITE_API_TIMEOUT_MS=30000
```

## Deployment

### Recommended Free Tier
| Service | Cost | Purpose |
|---------|------|---------|
| Vercel | Free | Frontend hosting |
| Render.com | Free tier | Backend hosting |
| PostgreSQL | Free addon | Database |
| OpenAI | Paid | LLM (or use Ollama locally) |
| Ollama | Free | Local LLM alternative |

See [Deployment Guide](docs/DEPLOYMENT.md) for detailed instructions.
See [First-Run Admin Checklist](docs/FIRST_RUN_ADMIN_CHECKLIST.md) for one-time deployment setup.

## Development Status

### Completed
- User authentication (JWT + Microsoft OAuth)
- Microsoft 365 email sync and inbox management
- AI reply generation (OpenAI / Ollama)
- Reply draft editing and sending
- Smartsheet contact sync and workflow tracking
- Analytics dashboard with activity feed
- Agent profile & signature configuration
- Mobile-responsive UI

### In Progress / Planned
- Email scheduling
- Production deployment hardening
- Testing and optimization

## Known Limitations

- Only Microsoft 365 / Outlook is supported for email (Gmail is not currently active)
- OpenAI API requires a paid plan after the free tier
- Ollama requires a local machine or dedicated server
- Smartsheet API has rate limits

## Documentation

- **[Beginner's Guide](docs/BEGINNER_GUIDE.md)** — Complete setup guide for first-time users
- **[Quick Start](QUICK_START.md)** — Quick reference for running the project
- **[Setup Guide](docs/SETUP.md)** — Technical setup details
- **[API Documentation](docs/API.md)** — API endpoint specifications
- **[Deployment Guide](docs/DEPLOYMENT.md)** — Production deployment instructions
- **[First-Run Admin Checklist](docs/FIRST_RUN_ADMIN_CHECKLIST.md)** — One-time admin configuration

## Support

For issues or questions:
1. **New users:** Start with the [Beginner's Guide](docs/BEGINNER_GUIDE.md)
2. Check the [docs/](docs/) folder for detailed documentation
3. Review [SETUP.md](docs/SETUP.md) troubleshooting section
4. Open a GitHub issue

## License

MIT License — Copyright (c) 2026 Mailbotics. See [LICENSE](LICENSE) for details.

---

**Mailbotics — Built for real estate professionals who need smart email automation.**
