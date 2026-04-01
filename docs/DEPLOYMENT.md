# Deployment Guide

## Frontend Deployment (Vercel)

### 1. Prepare for Deployment
```bash
cd frontend
npm run build
```

### 2. Deploy to Vercel
```bash
# Install Vercel CLI
npm install -g vercel

# Deploy
vercel
```

### 3. Configure Environment Variables
In Vercel dashboard:
- Add `VITE_API_URL` pointing to your backend production URL
- Optional: add `VITE_API_TIMEOUT_MS` (for slower test/prod backends)

Mode-based builds (if you use local CI/CD scripts):
```bash
# Test/staging bundle
npm run build -- --mode test

# Production bundle
npm run build -- --mode production
```

## Backend Deployment (Render.com or Railway.app)

### Option 1: Render.com

1. Push code to GitLab
2. Go to [render.com](https://render.com)
3. Create new Web Service
4. Connect your GitLab repository
5. Set environment variables in dashboard
6. Deploy

**render.yaml** example:
```yaml
services:
  - type: web
    name: email-assistant-backend
    env: python
    plan: free
    buildCommand: "pip install -r requirements.txt"
    startCommand: "python run.py"
    envVars:
      - key: DATABASE_URL
        scope: project
```

### Option 2: Railway.app

1. Go to [railway.app](https://railway.app)
2. Create new project from GitLab
3. Add PostgreSQL add-on
4. Set environment variables
5. Deploy

## Database Migration (SQLite → PostgreSQL)

### 1. Update Backend
```bash
pip install psycopg2-binary
```

### 2. Update .env
```
DATABASE_URL=postgresql://user:password@host:5432/emaildb
```

### 3. Run Migrations
```python
from app.database import Base, engine
Base.metadata.create_all(bind=engine)
```

## Setting Up Ollama on Production

### Option 1: Keep Local Ollama
If you have a dedicated machine, run Ollama locally and expose via API.

### Option 2: Use Cloud LLM
Switch to free tier of:
- Hugging Face Inference API
- Google Generative AI (Gemini)
- Together AI

Update `LLM_API_URL` in production environment.

Also set backend CORS origins for hosted frontends:
```dotenv
FRONTEND_URL=https://app.your-domain.com
ALLOWED_ORIGINS_CSV=https://test-app.your-domain.com,https://app.your-domain.com
```

## SSL/HTTPS Setup

1. Use Render/Railway built-in SSL
2. Or setup Cloudflare for free SSL

## GitLab CI/CD (Optional)

Create `.gitlab-ci.yml`:

```yaml
stages:
  - test
  - deploy

test_backend:
  stage: test
  image: python:3.11
  script:
    - cd backend
    - pip install -r requirements.txt
    - python -m pytest tests/

test_frontend:
  stage: test
  image: node:18
  script:
    - cd frontend
    - npm install
    - npm run build

deploy_backend:
  stage: deploy
  script:
    - echo "Deploying to Render..."
  only:
    - main

deploy_frontend:
  stage: deploy
  script:
    - echo "Deploying to Vercel..."
  only:
    - main
```

## Monitoring & Logs

### Render.com
- View logs in dashboard
- Setup error alerts

### Railway.app
- Monitor metrics in dashboard
- View real-time logs

## Cost Estimation

**Monthly Costs (Free Tier):**
- Vercel Frontend: $0
- Render.com Backend: $0 (750 hours free tier)
- PostgreSQL: $0 (Included with Render)
- Ollama: $0 (Local or free alternatives)
- **Total: $0 for MVP**

**When Scaling:**
- Vercel Pro: $20/month
- Render Starter: $7/month
- Database (PostgreSQL): $15-50/month
- Ollama Hosting or API: $5-20/month
- **Total: ~$50-100/month**

## Backup Strategy

1. Export database daily
2. Store backups in GitLab/cloud storage
3. Test restore procedures weekly

## Security Checklist

- [ ] Change all default secrets in production
- [ ] Enable HTTPS everywhere
- [ ] Setup rate limiting
- [ ] Add CORS restrictions
- [ ] Use environment variables for all secrets
- [ ] Enable security headers
- [ ] Setup API key authentication for integrations
- [ ] Regular security updates

## Post-Deployment

1. Test all features in production
2. Setup monitoring/alerts
3. Document runbook
4. Create backup procedures
5. Setup analytics
