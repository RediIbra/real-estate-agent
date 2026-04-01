# Beginner's Guide: Getting Started

This guide walks you through everything you need to get this Real Estate Agent application running on your computer.

## Table of Contents
1. [Prerequisites & Installation](#prerequisites--installation)
2. [Getting API Keys](#getting-api-keys)
3. [Project Setup](#project-setup)
4. [Running the Application](#running-the-application)
5. [Troubleshooting](#troubleshooting)

---

## Prerequisites & Installation

### 1. Install Python (Required)

Python is needed to run the backend application.

**Windows:**
1. Go to https://www.python.org/downloads/
2. Download Python 3.11 or 3.12 (recommended)
3. Run the installer
4. ⚠️ **IMPORTANT:** Check the box "Add Python to PATH" at the bottom
5. Click "Install Now"
6. After installation, open a new PowerShell/Command Prompt and verify:
   ```powershell
   python --version
   ```
   You should see something like `Python 3.11.x` or `Python 3.12.x`

**macOS:**
1. Install Homebrew if you don't have it: https://brew.sh
2. Run in Terminal:
   ```bash
   brew install python@3.11
   ```
3. Verify:
   ```bash
   python3 --version
   ```

**Linux:**
```bash
sudo apt update
sudo apt install python3.11 python3-pip python3-venv
```

### 2. Install Node.js (Required)

Node.js is needed to run the frontend application.

1. Go to https://nodejs.org/
2. Download the **LTS version** (18.x or higher)
3. Run the installer and follow the prompts
4. After installation, verify in a new terminal:
   ```bash
   node --version
   npm --version
   ```

---

## Getting API Keys

### Option 1: OpenAI API Key (Recommended for Beginners)

OpenAI provides cloud-based AI and is the easiest to set up.

**Steps:**

1. **Create an OpenAI Account**
   - Go to https://platform.openai.com/signup
   - Sign up with your email or Google account

2. **Add Payment Method**
   - Go to https://platform.openai.com/account/billing
   - Add a credit card (OpenAI is pay-as-you-go, usually very cheap for testing)

3. **Create API Key**
   - Go to https://platform.openai.com/api-keys
   - Click **"Create new secret key"**
   - Give it a name like "Real Estate Agent"
   - Click **"Create secret key"**
   - ⚠️ **IMPORTANT:** Copy the key immediately and save it somewhere safe
   - It will look like: `sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxx`

4. **Save Your Key**
   - You'll add this to your `.env` file later
   - Keep it secret - don't share it publicly!

**Cost:** Typically $0.01 - $0.10 per email processed (very affordable for testing)

---

### Option 2: Microsoft Azure App Registration (Required)

This allows users to log in with their Microsoft/Outlook accounts and access their emails.

**Steps:**

1. **Go to Azure Portal**
   - Visit: https://portal.azure.com
   - Sign in with any Microsoft account (free to create if you don't have one)
   - Don't worry, you don't need to pay anything for this setup

2. **Navigate to App Registrations**
   - In the search bar at the top, type: **"Microsoft Entra ID"**
   - Click on **Microsoft Entra ID** (formerly called Azure Active Directory)
   - In the left sidebar, click **App registrations**

3. **Create New App Registration**
   - Click **"+ New registration"** at the top
   - Fill in the form:
     - **Name:** `Real Estate Agent App` (or any name you like)
     - **Supported account types:** Select **"Accounts in any organizational directory and personal Microsoft accounts"**
     - **Redirect URI:** Select **Web** from dropdown, enter: `http://localhost:8000/api/auth/microsoft365/callback`
   - Click **"Register"**

4. **Get Your Client ID**
   - After registration, you'll see an **Overview** page
   - Find **"Application (client) ID"** - it looks like: `12345678-1234-1234-1234-123456789abc`
   - Copy this and save it - this is your `MICROSOFT_CLIENT_ID`

5. **Create Client Secret**
   - In the left sidebar, click **"Certificates & secrets"**
   - Click **"+ New client secret"**
   - Description: `Local Development Secret`
   - Expires: Choose **6 months** or **12 months**
   - Click **"Add"**
   - ⚠️ **CRITICAL:** Copy the **Value** immediately (NOT the "Secret ID")
   - You can only see this value once! Save it - this is your `MICROSOFT_CLIENT_SECRET`
   - It looks like: `abc123def456ghi789jkl012mno345pqr678stu901`

6. **Configure API Permissions**
   - In the left sidebar, click **"API permissions"**
   - Click **"+ Add a permission"**
   - Click **"Microsoft Graph"**
   - Click **"Delegated permissions"**
   - Search for and check these permissions:
     - `openid`
     - `profile`
     - `email`
     - `offline_access`
     - `User.Read`
     - `Mail.Read`
     - `Mail.Send`
     - `Mail.ReadWrite`
   - Click **"Add permissions"** at the bottom
   - (Optional) Click **"Grant admin consent for [Your Name]"** if you see it

7. **Save Your Credentials**
   - You now have:
     - `MICROSOFT_CLIENT_ID` (from step 4)
     - `MICROSOFT_CLIENT_SECRET` (from step 5)
   - Keep these secret!

**Screenshot Guide:**
- Overview page for Client ID: The big UUID under "Application (client) ID"
- Certificates & secrets: The "Value" column (not "Secret ID")

---

## Project Setup

### 1. Download the Project

1. Download the project ZIP file or clone it if you have Git
2. Extract the ZIP file to a location on your computer (e.g., Desktop, Documents)
3. Open a terminal/command prompt
4. Navigate to the project folder:
   ```bash
   cd path/to/real-estate-agent
   ```
   
   Example:
   ```bash
   cd C:\Users\YourName\Desktop\real-estate-agent
   ```

### 2. Configure Backend

**Step 1: Navigate to backend folder**
```bash
cd backend
```

**Step 2: Create Python virtual environment**

Windows:
```powershell
python -m venv venv
venv\Scripts\activate
```

macOS/Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` at the start of your terminal prompt.

**Step 3: Install Python dependencies**
```bash
pip install -r requirements.txt
```

This may take a few minutes. Don't worry if you see lots of text scrolling by.

**Step 4: Create environment file**

1. Copy the example file:
   
   Windows:
   ```powershell
   copy .env.example .env
   ```
   
   macOS/Linux:
   ```bash
   cp .env.example .env
   ```

2. Open the `.env` file in a text editor (Notepad, VS Code, etc.)

3. Fill in your API keys:

```env
# OpenAI API (if using cloud AI)
OPENAI_API_KEY=sk-proj-your-actual-openai-key-here

# Core app
DATABASE_URL=sqlite:///./email_management.db
JWT_SECRET=change-this-to-any-random-long-string-abc123xyz789
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24

# Microsoft 365 OAuth
MICROSOFT_CLIENT_ID=your-client-id-from-azure
MICROSOFT_CLIENT_SECRET=your-client-secret-from-azure
MICROSOFT_TENANT=common
MICROSOFT_REDIRECT_URI=http://localhost:8000/api/auth/microsoft365/callback

# LLM Configuration
# If using OpenAI (cloud):
LLM_API_URL=https://api.openai.com
LLM_MODEL=gpt-3.5-turbo
LLM_MODELS=gpt-3.5-turbo,gpt-4

# If using Ollama (local):
# LLM_API_URL=http://localhost:11434
# LLM_MODEL=mistral:latest
# LLM_MODELS=mistral:latest

LLM_DISCOVER_MODELS=true
LLM_REQUEST_TIMEOUT_SECONDS=120
LLM_TAGS_TIMEOUT_SECONDS=10
LLM_MAX_INPUT_CHARS=12000
LLM_NUM_PREDICT=220
LLM_NUM_CTX=4096
LLM_RETRY_ON_TIMEOUT=true

# CORS
FRONTEND_URL=http://localhost:5173
ALLOWED_ORIGINS=["http://localhost:5173", "http://localhost:3000"]

# Smartsheet (optional - leave empty for now)
SMARTSHEET_API_TOKEN=
```

4. **Important fields to fill in:**
   - `OPENAI_API_KEY`: Your OpenAI key (starts with `sk-proj-`)
   - `MICROSOFT_CLIENT_ID`: Your Azure app client ID
   - `MICROSOFT_CLIENT_SECRET`: Your Azure app secret
   - `JWT_SECRET`: Create a random string (e.g., `my-super-secret-key-12345`)

5. Save the file

### 3. Configure Frontend

**Step 1: Navigate to frontend folder**

From the project root:
```bash
cd frontend
```

Or if you're still in the backend folder:
```bash
cd ../frontend
```

**Step 2: Install Node dependencies**
```bash
npm install
```

This may take a few minutes.

**Step 3: Create frontend environment file**

1. Create a file named `.env.local` in the `frontend` folder

2. Add this content:
```env
VITE_API_URL=http://localhost:8000
```

3. Save the file

---

## Running the Application

You need to run both the backend and frontend at the same time, in separate terminal windows.

### Terminal 1: Run Backend

1. Open a terminal/command prompt
2. Navigate to project:
   ```bash
   cd path/to/real-estate-agent/backend
   ```
3. Activate virtual environment:
   
   Windows:
   ```powershell
   venv\Scripts\activate
   ```
   
   macOS/Linux:
   ```bash
   source venv/bin/activate
   ```

4. Run the backend:
   ```bash
   python run.py
   ```

5. You should see:
   ```
   INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
   ```

6. **Leave this terminal running!** Don't close it.

### Terminal 2: Run Frontend

1. Open a **NEW** terminal/command prompt (leave the first one running)
2. Navigate to frontend:
   ```bash
   cd path/to/real-estate-agent/frontend
   ```
3. Run the frontend:
   ```bash
   npm run dev
   ```

4. You should see:
   ```
   VITE v4.x.x  ready in XXX ms
   ➜  Local:   http://localhost:5173/
   ```

5. **Leave this terminal running too!**

### Access the Application

1. Open your web browser
2. Go to: **http://localhost:5173**
3. You should see the login page
4. Click **"Login with Microsoft"**
5. Sign in with your Microsoft account
6. Start using the application!

---

## Troubleshooting

### Problem: `python: command not found`

**Solution:**
- Windows: Make sure you checked "Add Python to PATH" during installation. Reinstall Python if needed.
- macOS/Linux: Use `python3` instead of `python`

### Problem: `node: command not found`

**Solution:**
- Make sure Node.js is installed
- Close and reopen your terminal after installation
- Verify with: `node --version`

### Problem: Backend won't start - "validation error"

**Solution:**
- Check your `.env` file in the `backend` folder
- Make sure all required fields are filled in:
  - `OPENAI_API_KEY` (if using OpenAI)
  - `MICROSOFT_CLIENT_ID`
  - `MICROSOFT_CLIENT_SECRET`
  - `JWT_SECRET`
- Remove any quotes around values
- Make sure there are no extra spaces

### Problem: "Port already in use"

**Solution:**
- Backend (port 8000): Another program is using this port
  - Windows: `netstat -ano | findstr :8000` to find the process, then kill it
  - macOS/Linux: `lsof -ti:8000 | xargs kill`
- Frontend (port 5173): Similar process
- Or change the port in the configuration

### Problem: Frontend shows but API calls fail

**Solution:**
- Make sure the backend is running (check Terminal 1)
- Check that `.env.local` in frontend has: `VITE_API_URL=http://localhost:8000`
- Restart the frontend after changing this file

### Problem: "Cannot activate virtual environment"

**Solution:**

Windows - if you get execution policy error:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Then try activating again.

### Problem: Microsoft login doesn't work

**Solution:**
- Check that your `MICROSOFT_CLIENT_ID` and `MICROSOFT_CLIENT_SECRET` are correct
- Make sure the redirect URI in Azure matches: `http://localhost:8000/api/auth/microsoft365/callback`
- In Azure, make sure you clicked "Add permissions" after selecting them
- Try logging out and logging in again

### Problem: AI responses are slow or fail

**Solution:**
- **If using OpenAI:**
  - Check that your API key is correct
  - Check your OpenAI account has credits/billing set up
  - Visit: https://platform.openai.com/account/usage
  
- **If using Ollama:**
  - Make sure Ollama is running: `ollama serve`
  - Make sure you pulled a model: `ollama pull mistral:latest`
  - Check models: `ollama list`
  - In `.env`, set `LLM_API_URL=http://localhost:11434`

### Need More Help?

1. Check the other documentation files:
   - `QUICK_START.md` - Quick reference
   - `SETUP.md` - Technical setup details
   - `DEPLOYMENT.md` - Production deployment

2. Check the logs:
   - Backend logs appear in Terminal 1
   - Frontend logs appear in Terminal 2
   - Browser console (F12) for frontend errors

3. Common error messages:
   - "Validation error": Missing or incorrect `.env` values
   - "Connection refused": Backend not running
   - "CORS error": Frontend URL not in `ALLOWED_ORIGINS`

---

## Optional: Using Local AI (Ollama) - Not Required

**Note:** This is completely optional. The application works perfectly with OpenAI (recommended for beginners). Only set up Ollama if you want to run AI models locally on your computer instead of using cloud-based OpenAI.

### Why Use Ollama?

- **Free:** No API costs
- **Privacy:** AI runs on your computer, emails stay local
- **Offline:** Works without internet (after model download)

### Downsides:

- **Slower:** Requires a powerful computer (recommended: 16GB+ RAM)
- **Setup complexity:** Additional installation and configuration
- **Quality:** May not be as good as OpenAI's GPT models

### Installation (Only If You Want Local AI):

1. **Install Ollama**
   - Go to https://ollama.ai
   - Download and install for your operating system
   - It usually starts automatically after installation

2. **Download a Model**
   ```bash
   ollama pull mistral:latest
   ```
   This may take a while (several GB download).

3. **Verify Installation**
   ```bash
   ollama list
   ```
   You should see `mistral:latest` in the list.

4. **Update Your `.env` File**
   
   Change the LLM configuration in `backend/.env`:
   ```env
   # Comment out OpenAI settings:
   # LLM_API_URL=https://api.openai.com
   # LLM_MODEL=gpt-3.5-turbo
   
   # Use Ollama instead:
   LLM_API_URL=http://localhost:11434
   LLM_MODEL=mistral:latest
   LLM_MODELS=mistral:latest
   ```

5. **Restart Backend**
   - Stop the backend (CTRL+C)
   - Start it again: `python run.py`

---

## Quick Reference Card

**Start Backend:**
```bash
cd backend
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS/Linux
python run.py
```

**Start Frontend:**
```bash
cd frontend
npm run dev
```

**Access App:**
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

**Stop Everything:**
- Press `CTRL+C` in each terminal window

---

## Security Reminders

- ⚠️ Never share your API keys publicly
- ⚠️ Never commit `.env` files to Git
- ⚠️ Change `JWT_SECRET` to a strong random value before production
- ⚠️ Use different API keys for development and production

---

**Congratulations!** 🎉 You should now have the application running. Happy coding!
