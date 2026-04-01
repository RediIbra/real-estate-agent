# First-Run Admin Checklist

This checklist is for admins and developers setting up the app for the first time.

Goal: admins configure once, then end users only click `Login with Microsoft`.

## 1. Security First

1. Rotate any exposed secrets before shipping.
2. Keep secrets in deployment secret manager (not in source control).
3. Use separate app registrations/secrets for dev, test, and production.

## 2. Microsoft App Registration (One-Time)

1. Open Azure Portal -> Microsoft Entra ID -> App registrations.
2. Create or open your app registration.
3. Set `Supported account types` to:
   - `Accounts in any organizational directory and personal Microsoft accounts`
4. Add redirect URIs:
   - Local: `http://localhost:8000/api/auth/microsoft365/callback`
   - Test/Prod: `https://<your-domain>/api/auth/microsoft365/callback`
5. Create a client secret and copy it once.
6. API permissions (Microsoft Graph):
   - `openid`
   - `profile`
   - `email`
   - `offline_access`
   - `User.Read`
   - `Mail.Read`
   - `Mail.Send`
   - `Mail.ReadWrite`
7. Grant admin consent where required by tenant policy.

## 3. Backend Environment Variables

Set these in backend `.env` (dev) or platform secrets (test/prod):

```dotenv
MICROSOFT_CLIENT_ID=<app-registration-client-id>
MICROSOFT_CLIENT_SECRET=<app-registration-client-secret>
MICROSOFT_TENANT=<tenant-id-or-common>
MICROSOFT_REDIRECT_URI=http://localhost:8000/api/auth/microsoft365/callback

LLM_API_URL=http://localhost:11434
LLM_MODEL=mistral:latest
LLM_MODELS=mistral:latest,llama3.1:8b
LLM_DISCOVER_MODELS=true

# Optional hosted DB for test/prod
# DATABASE_URL=postgresql+psycopg2://username:password@host:5432/real_estate_agent
```

Notes:
- `MICROSOFT_CLIENT_ID/SECRET` are app-level, not per user.
- User tokens are dynamic and stored per user after sign-in.

## 4. LLM/Ollama Setup

1. Start Ollama service.
2. Pull model(s), for example:
   - `ollama pull mistral:latest`
   - `ollama pull llama3.1:8b`
3. Verify installed models:
   - `ollama list`
4. Keep `LLM_MODELS` aligned with installed model tags.

## 5. Smartsheet Setup (Optional)

1. In app settings, add Smartsheet API token and target Sheet ID.
2. Save settings and confirm status changes to connected.
3. Test contact sync from the app.

## 6. Start the App Locally

1. Backend:
   - `cd backend`
   - `python run.py`
2. Frontend:
   - `cd frontend`
   - `npm run dev`

## 7. First-End-User Smoke Test

1. Open app and click `Login with Microsoft`.
2. Sign in with a different Microsoft account.
3. Confirm dashboard loads with that user identity.
4. Open Inbox and sync emails.
5. Generate AI reply and confirm backend logs model being called.
6. Save profile and AI settings.

## 8. Before Shipping

1. Rotate secrets again if they were shared in chats/screenshots.
2. Move all secrets to host secret manager.
3. Use hosted PostgreSQL (`DATABASE_URL`) for test/prod.
4. Set production redirect URI in Azure and in environment.
5. Add HTTPS and CORS origin for production frontend URL.

## End-User Experience (What Users Should Do)

Users should only:
1. Open the app.
2. Click `Login with Microsoft`.
3. Approve consent.

Users should never edit `.env`, Azure settings, or client secrets.
