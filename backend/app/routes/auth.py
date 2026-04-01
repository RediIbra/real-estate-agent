import time
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends, Query, Header, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..config import settings
from ..models import ActivityLog, Settings, User
from ..services.llm_service import LLMService
from ..services_microsoft import Microsoft365EmailService
from ..services.microsoft_auth import Microsoft365AuthService
from ..services.jwt_utils import JWTUtils

router = APIRouter()

APP_VERSION = "0.1.0"

# Temporary in-memory store for completed OAuth tokens keyed by state.
# The frontend polls GET /poll/{state} to retrieve them.
_pending_tokens: dict = {}


class RefreshTokenRequest(BaseModel):
    microsoft_refresh_token: str


class ProfileSettingsRequest(BaseModel):
    full_name: str = ""
    email: str = ""
    phone: str = ""
    title: str = ""
    company: str = ""
    signature: Optional[str] = None


class EmailIntegrationSettingsRequest(BaseModel):
    sync_frequency: str = "hourly"
    auto_sync: bool = True


class SmartsheetConnectRequest(BaseModel):
    api_token: str

# --- Microsoft 365 Contact Sync Endpoint ---
@router.post("/contacts/sync-microsoft", status_code=status.HTTP_200_OK)
async def sync_microsoft_contacts(
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    """Sync contacts from Microsoft 365 for the authenticated user."""
    user = None
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authorization header missing")
    token = authorization.replace("Bearer ", "")
    token_data = JWTUtils.verify_token(token)
    if not token_data:
        raise HTTPException(status_code=401, detail="Invalid or expired JWT token")
    user = db.query(User).filter(User.id == token_data["user_id"]).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    if not user.microsoft_token:
        raise HTTPException(status_code=400, detail="No Microsoft 365 token found for user")

    contacts = await Microsoft365AuthService.get_contacts(user.microsoft_token)
    # Optionally: Save contacts to DB here
    return {"contacts": contacts, "count": len(contacts)}

class RefreshTokenRequest(BaseModel):
    microsoft_refresh_token: str


class ProfileSettingsRequest(BaseModel):
    full_name: str = ""
    email: str = ""
    phone: str = ""
    title: str = ""
    company: str = ""
    signature: Optional[str] = None


class EmailIntegrationSettingsRequest(BaseModel):
    sync_frequency: str = "hourly"
    auto_sync: bool = True


class SmartsheetConnectRequest(BaseModel):
    api_token: str

# Test endpoint to verify callback is being called
@router.get("/test-callback")
async def test_callback():
    """Test endpoint to verify callback routing works"""
    return {
        "status": "Backend is responding",
        "message": "OAuth callback route is accessible"
    }

# Helper function - must be defined before routes that use it
def get_auth_header(authorization: str = Header(None)) -> str:
    """
    Extract and validate Authorization header
    """
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header missing")
    
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header format")
    
    return authorization


def _get_current_user_from_auth(authorization: str, db: Session) -> User:
    token = authorization.replace("Bearer ", "")
    token_data = JWTUtils.verify_token(token)
    if not token_data:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user = db.query(User).filter(User.id == token_data["user_id"]).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def _get_or_create_settings_row(user_id: int, db: Session) -> Settings:
    row = db.query(Settings).filter(Settings.user_id == user_id).first()
    if row:
        return row

    row = Settings(user_id=user_id)
    db.add(row)
    db.flush()
    return row


def _get_backend_last_updated_iso() -> str:
    """Compute latest modified timestamp across backend app Python files."""
    app_root = Path(__file__).resolve().parents[1]
    latest_mtime = 0.0
    for py_file in app_root.rglob("*.py"):
        try:
            latest_mtime = max(latest_mtime, py_file.stat().st_mtime)
        except OSError:
            continue

    if latest_mtime <= 0:
        return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    return datetime.fromtimestamp(latest_mtime, tz=timezone.utc).isoformat().replace("+00:00", "Z")

# Microsoft 365 Authentication Endpoints

@router.get("/microsoft365/login")
async def microsoft365_login():
    """
    Get Microsoft 365 authorization URL and a unique state key.
    Frontend opens the auth_url in a popup, then polls /poll/{state}
    every second until tokens are ready.
    """
    try:
        result = Microsoft365AuthService.get_auth_url()
        return {
            "auth_url": result["auth_url"],
            "state": result["state"],
            "message": "Open auth_url in a popup, then poll /api/auth/poll/{state}"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating auth URL: {str(e)}")


@router.get("/poll/{state}")
async def poll_auth(state: str):
    """
    Frontend polls this endpoint after opening the OAuth popup.
    Returns 202 while waiting, 200 with tokens once OAuth completes.
    Automatically cleans up entries older than 10 minutes.
    """
    # Clean up stale entries (> 10 minutes old)
    now = time.time()
    stale = [k for k, v in _pending_tokens.items() if now - v["created_at"] > 600]
    for k in stale:
        _pending_tokens.pop(k, None)

    entry = _pending_tokens.pop(state, None)
    if entry is None:
        # Not ready yet
        return {"status": "pending"}

    return {"status": "complete", "data": entry["data"]}

@router.get("/microsoft365/callback")
async def microsoft365_callback(
    code: Optional[str] = Query(default=None),
    state: str = Query(None),
    session_state: str = Query(None),
    error: Optional[str] = Query(default=None),
    error_description: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """
    Handle Microsoft 365 OAuth callback
    Called by Microsoft after user authorizes the app
    Exchanges authorization code for access token
    Returns HTML that automatically posts token to parent window
    """
    try:
        print(f"\n[AUTH] MICROSOFT OAUTH CALLBACK", flush=True)
        print(f"   Received callback", flush=True)

        if error:
            # Common when consent was denied or tenant policies block delegated permissions.
            safe_desc = (error_description or "No details provided").replace("+", " ")
            return HTMLResponse(
                content=f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <title>Authentication Error</title>
                    <style>
                      body {{ font-family: Arial; padding: 40px; text-align: center; color: #b91c1c; }}
                      p {{ color: #374151; font-size: 14px; }}
                      .box {{ max-width: 640px; margin: 0 auto; background: #fef2f2; border: 1px solid #fecaca; border-radius: 8px; padding: 16px; text-align: left; }}
                    </style>
                </head>
                <body>
                    <h2>Microsoft sign-in was not completed</h2>
                    <div class="box">
                        <p><strong>Error:</strong> {error}</p>
                        <p><strong>Description:</strong> {safe_desc}</p>
                        <p>If this mentions admin approval, an administrator must grant consent for this app in Azure before users can sign in.</p>
                    </div>
                    <p style="margin-top:16px">You can close this window and try again after admin approval.</p>
                </body>
                </html>
                """,
                status_code=400,
            )

        if not code:
            return HTMLResponse(
                content="""
                <!DOCTYPE html>
                <html>
                <head><title>Authentication Error</title></head>
                <body style=\"font-family: Arial; padding: 40px; text-align: center;\">
                    <h2>Microsoft sign-in failed</h2>
                    <p>Missing authorization code in callback.</p>
                    <p>This usually happens when consent is cancelled or blocked by tenant policy.</p>
                </body>
                </html>
                """,
                status_code=400,
            )

        print(f"   Received authorization code", flush=True)
        
        # Exchange code for tokens
        token_response = await Microsoft365AuthService.exchange_code_for_token(code)
        
        access_token = token_response.get("access_token")
        refresh_token = token_response.get("refresh_token")
        
        if not access_token:
            raise Exception("Failed to get access token")
        
        print(f"[INFO] Microsoft Token Response:", flush=True)
        print(f"   - access_token starts with: {access_token[:10]}...", flush=True)
        print(f"   - access_token is JWT (eyJ): {access_token.startswith('eyJ')}", flush=True)
        print(f"   - access_token is Bearer (EwA): {access_token.startswith('EwA')}", flush=True)
        print(f"   - refresh_token exists: {'YES' if refresh_token else 'NO'}", flush=True)
        
        # Get user info from Microsoft Graph
        user_info = await Microsoft365AuthService.get_user_info(access_token)
        print(f"[USER] User info retrieved:", flush=True)
        print(f"   - ID: {user_info.get('id')}", flush=True)
        print(f"   - Email that will be sent: {user_info.get('email')}", flush=True)
        print(f"   - Name: {user_info.get('name')}", flush=True)
        
        user_email = (user_info.get("email") or "").strip().lower()
        if not user_email:
            raise Exception("Microsoft account did not return a usable email")

        # Upsert user by unique email.
        user = db.query(User).filter(User.email == user_email).first()
        if not user:
            user = User(
                email=user_email,
                username=user_email,
                full_name=user_info.get("name", ""),
                microsoft_id=user_info.get("id", ""),
                microsoft_token=access_token,
                microsoft_refresh_token=refresh_token,
            )
            db.add(user)
            db.flush()
        else:
            user.full_name = user_info.get("name", user.full_name)
            user.microsoft_id = user_info.get("id", user.microsoft_id)
            user.microsoft_token = access_token
            user.microsoft_refresh_token = refresh_token

        db.add(
            ActivityLog(
                user_id=user.id,
                activity_type="auth",
                action="Microsoft 365 login successful",
                details=f"User: {user_email}",
            )
        )
        db.commit()

        # Generate JWT token for frontend with real DB user_id.
        jwt_token = JWTUtils.create_token(user.id, user_email)
        print(f"[TOKEN] JWT token generated: {jwt_token[:30]}...", flush=True)
        
        # Prepare data as JSON string
        import json
        auth_data = {
            "access_token": jwt_token,
            "microsoft_access_token": access_token,
            "microsoft_refresh_token": refresh_token,
            "user": {
                "email": user_info["email"],
                "name": user_info.get("name", ""),
                "microsoft_id": user_info.get("id", "")
            }
        }
        
        print(f"[SEND] Sending to frontend:", flush=True)
        print(f"   - access_token (JWT): {auth_data['access_token'][:30]}...", flush=True)
        print(f"   - microsoft_access_token: {auth_data['microsoft_access_token'][:10]}...", flush=True)
        print(f"   - microsoft_access_token is JWT (eyJ): {auth_data['microsoft_access_token'].startswith('eyJ')}", flush=True)
        print(f"   - microsoft_access_token is Bearer (EwA): {auth_data['microsoft_access_token'].startswith('EwA')}", flush=True)
        print(f"   - microsoft_refresh_token: {'YES' if auth_data['microsoft_refresh_token'] else 'NO'}", flush=True)
        
        auth_data_json = json.dumps(auth_data)
        
        # Store tokens in server-side dict so frontend can retrieve via polling.
        # This is the primary delivery mechanism — no window.opener needed.
        if state:
            _pending_tokens[state] = {
                "data": auth_data,
                "created_at": time.time()
            }
            print(f"[AUTH] Stored tokens for state: {state[:10]}...", flush=True)
        
        # Return a simple close-me HTML page.
        # postMessage is kept as a secondary/instant path for browsers that support it.
        html_response = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authenticated</title>
            <style>
              body {{ font-family: Arial; padding: 40px; text-align: center; color: #1d4ed8; }}
              p {{ color: #374151; font-size: 14px; }}
            </style>
        </head>
        <body>
            <h2>Login successful!</h2>
            <p>This window will close automatically...</p>
            <script>
                // Try postMessage as a fast path (may not work in all browsers)
                try {{
                    if (window.opener) {{
                        window.opener.postMessage({{
                            type: 'OAUTH_SUCCESS',
                            data: {auth_data_json}
                        }}, '*');
                    }}
                }} catch (e) {{
                    // postMessage failed — frontend polling will handle it
                }}
                // Close after a short delay so the server-side store is definitely written
                setTimeout(function() {{ window.close(); }}, 1000);
            </script>
        </body>
        </html>
        """
        
        return HTMLResponse(content=html_response)
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        # Return error HTML
        error_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authentication Error</title>
        </head>
        <body>
            <h1>Authentication Failed</h1>
            <p>Error: {str(e)}</p>
            <p><a href="javascript:window.close()">Close this window</a></p>
        </body>
        </html>
        """
        return HTMLResponse(content=error_html, status_code=500)

@router.get("/me")
async def get_current_user(
    authorization: str = Depends(get_auth_header),
    db: Session = Depends(get_db),
):
    """
    Get current authenticated user info
    Requires JWT token in Authorization header
    """
    try:
        # Verify JWT token
        user = _get_current_user_from_auth(authorization, db)

        return {
            "email": user.email,
            "name": user.full_name or "",
            "user_id": user.id,
            "message": "User authenticated"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting user info: {str(e)}")

@router.post("/logout")
async def logout(
    authorization: str = Depends(get_auth_header)
):
    """
    Logout user
    Frontend should remove the JWT token
    """
    try:
        token = authorization.replace("Bearer ", "")
        token_data = JWTUtils.verify_token(token)
        
        if not token_data:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        return {
            "success": True,
            "message": "Successfully logged out. Please remove the token from client."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Logout error: {str(e)}")

@router.post("/refresh-token")
async def refresh_token(payload: RefreshTokenRequest):
    """
    Refresh the Microsoft access token using refresh token
    Frontend should call this when email API returns 401
    """
    try:
        if not payload.microsoft_refresh_token:
            raise HTTPException(status_code=400, detail="Refresh token required")
        
        # Refresh the token
        token_response = await Microsoft365AuthService.refresh_access_token(payload.microsoft_refresh_token)
        
        new_access_token = token_response.get("access_token")
        new_refresh_token = token_response.get("refresh_token", payload.microsoft_refresh_token)
        
        if not new_access_token:
            raise HTTPException(status_code=401, detail="Failed to refresh token")
        
        return {
            "success": True,
            "access_token": new_access_token,
            "refresh_token": new_refresh_token,
            "expires_in": token_response.get("expires_in")
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] Token refresh error: {str(e)}", flush=True)
        raise HTTPException(status_code=401, detail=f"Token refresh failed: {str(e)}")


@router.get("/profile")
async def get_profile_settings(
    authorization: str = Depends(get_auth_header),
    db: Session = Depends(get_db),
):
    user = _get_current_user_from_auth(authorization, db)

    return {
        "profile": {
            "full_name": user.agent_name or user.full_name or settings.agent_name or "",
            "email": user.agent_email or user.email or settings.agent_email or "",
            "phone": user.agent_phone or settings.agent_phone or "",
            "title": user.agent_title or settings.agent_title or "",
            "company": user.agent_company or settings.agent_company or "",
            "signature": user.agent_signature or settings.agent_signature or "",
        }
    }


@router.put("/profile")
async def update_profile_settings(
    payload: ProfileSettingsRequest,
    authorization: str = Depends(get_auth_header),
    db: Session = Depends(get_db),
):
    user = _get_current_user_from_auth(authorization, db)

    full_name = (payload.full_name or "").strip()
    email = (payload.email or "").strip().lower()
    phone = (payload.phone or "").strip()
    title = (payload.title or "").strip()
    company = (payload.company or "").strip()

    if not full_name:
        raise HTTPException(status_code=400, detail="Full Name is required")
    if not email:
        raise HTTPException(status_code=400, detail="Email is required")
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        raise HTTPException(status_code=400, detail="Email format is invalid")
    if not phone:
        raise HTTPException(status_code=400, detail="Phone is required")
    if not title:
        raise HTTPException(status_code=400, detail="Title is required")
    if not company:
        raise HTTPException(status_code=400, detail="Company is required")

    user.agent_name = full_name
    user.agent_email = email
    user.agent_phone = phone
    user.agent_title = title
    user.agent_company = company
    if payload.signature is not None:
        user.agent_signature = (payload.signature or "").strip()

    db.add(
        ActivityLog(
            user_id=user.id,
            activity_type="settings",
            action="Updated profile settings",
            details=f"Name: {user.agent_name or '(empty)'}",
        )
    )
    db.commit()

    return {
        "success": True,
        "message": "Profile settings saved",
        "profile": {
            "full_name": user.agent_name or "",
            "email": user.agent_email or "",
            "phone": user.agent_phone or "",
            "title": user.agent_title or "",
            "company": user.agent_company or "",
            "signature": user.agent_signature or "",
        },
    }


@router.get("/email-integration")
async def get_email_integration_settings(
    authorization: str = Depends(get_auth_header),
    db: Session = Depends(get_db),
):
    user = _get_current_user_from_auth(authorization, db)
    row = _get_or_create_settings_row(user.id, db)
    db.commit()

    return {
        "integration": {
            "provider": "microsoft365",
            "connected": bool(user.microsoft_token),
            "connected_email": user.email or "",
            "sync_frequency": row.email_sync_frequency or "hourly",
            "auto_sync": bool(row.email_auto_sync),
        }
    }


@router.put("/email-integration")
async def update_email_integration_settings(
    payload: EmailIntegrationSettingsRequest,
    authorization: str = Depends(get_auth_header),
    db: Session = Depends(get_db),
):
    user = _get_current_user_from_auth(authorization, db)
    row = _get_or_create_settings_row(user.id, db)

    allowed = {"realtime", "hourly", "daily", "weekly"}
    sync_frequency = (payload.sync_frequency or "hourly").lower().strip()
    if sync_frequency not in allowed:
        raise HTTPException(status_code=400, detail="Invalid sync frequency")

    row.email_sync_frequency = sync_frequency
    row.email_auto_sync = bool(payload.auto_sync)

    db.add(
        ActivityLog(
            user_id=user.id,
            activity_type="settings",
            action="Updated email integration settings",
            details=f"Auto sync: {'ON' if row.email_auto_sync else 'OFF'}, Frequency: {row.email_sync_frequency}",
        )
    )
    db.commit()

    return {
        "success": True,
        "message": "Email integration settings saved",
        "integration": {
            "provider": "microsoft365",
            "connected": bool(user.microsoft_token),
            "connected_email": user.email or "",
            "sync_frequency": row.email_sync_frequency,
            "auto_sync": bool(row.email_auto_sync),
        },
    }


@router.post("/email-integration/sync-now")
async def email_integration_sync_now(
    authorization: str = Depends(get_auth_header),
    x_microsoft_token: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    user = _get_current_user_from_auth(authorization, db)
    token = x_microsoft_token or user.microsoft_token
    if not token:
        raise HTTPException(status_code=401, detail="Microsoft token required")

    try:
        service = Microsoft365EmailService(token)
        emails = await service.fetch_emails(max_results=20, offset=0)
    except PermissionError as e:
        status = 403 if "Missing permission" in str(e) else 401
        raise HTTPException(status_code=status, detail=str(e))

    db.add(
        ActivityLog(
            user_id=user.id,
            activity_type="sync",
            action="Synced emails from Microsoft 365",
            details=f"Fetched: {len(emails)}, triggered: settings",
        )
    )
    db.commit()

    return {
        "success": True,
        "message": "Email sync completed",
        "fetched": len(emails),
    }


@router.post("/email-integration/disconnect")
async def disconnect_email_integration(
    authorization: str = Depends(get_auth_header),
    db: Session = Depends(get_db),
):
    user = _get_current_user_from_auth(authorization, db)

    user.microsoft_token = None
    user.microsoft_refresh_token = None

    db.add(
        ActivityLog(
            user_id=user.id,
            activity_type="auth",
            action="Disconnected Microsoft 365",
            details=f"User: {user.email}",
        )
    )
    db.commit()

    return {
        "success": True,
        "message": "Microsoft 365 disconnected",
    }


@router.get("/system-info")
async def get_system_info(
    authorization: str = Depends(get_auth_header),
    db: Session = Depends(get_db),
):
    user = _get_current_user_from_auth(authorization, db)
    row = _get_or_create_settings_row(user.id, db)
    db.commit()

    return {
        "app_version": APP_VERSION,
        "last_updated": _get_backend_last_updated_iso(),
    }


@router.post("/settings/reset-defaults")
async def reset_settings_to_defaults(
    authorization: str = Depends(get_auth_header),
    db: Session = Depends(get_db),
):
    user = _get_current_user_from_auth(authorization, db)
    row = _get_or_create_settings_row(user.id, db)

    row.auto_reply_enabled = False
    row.ai_model = "gpt-3.5-turbo"
    row.llm_reply_tone = "professional"
    row.llm_max_response_length = 500
    row.llm_prompt_template = None
    row.email_sync_frequency = "hourly"
    row.email_auto_sync = True

    db.add(
        ActivityLog(
            user_id=user.id,
            activity_type="settings",
            action="Reset settings to defaults",
            details="AI, email integration, and system settings were reset",
        )
    )
    db.commit()

    return {
        "success": True,
        "message": "Settings reset to defaults",
        "settings": {
            "email": {
                "sync_frequency": row.email_sync_frequency,
                "auto_sync": bool(row.email_auto_sync),
            },
            "ai": {
                "llm_model": row.ai_model,
                "reply_tone": row.llm_reply_tone,
                "auto_generate_replies": bool(row.auto_reply_enabled),
                "max_response_length": int(row.llm_max_response_length or 500),
                "prompt_template": LLMService.get_default_prompt_template(),
                "is_custom_prompt": False,
            },
        },
    }

@router.put("/smartsheet/connect")
async def connect_smartsheet(
    payload: SmartsheetConnectRequest,
    authorization: str = Depends(get_auth_header),
    db: Session = Depends(get_db),
):
    """
    Accept and store the user's Smartsheet API token.
    """
    user = _get_current_user_from_auth(authorization, db)
    token = (payload.api_token or "").strip()
    if not token:
        raise HTTPException(status_code=400, detail="Smartsheet API token required")
    user.smartsheet_token = token
    db.add(
        ActivityLog(
            user_id=user.id,
            activity_type="settings",
            action="Connected Smartsheet",
            details="User connected Smartsheet account."
        )
    )
    db.commit()
    return {"success": True, "message": "Smartsheet connected"}
