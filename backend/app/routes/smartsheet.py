from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
import re
from typing import Optional
from sqlalchemy.orm import Session
from ..config import settings
from ..database import get_db
from ..models import ActivityLog, Settings, User
from ..services.jwt_utils import JWTUtils
from ..services.smartsheet_service import SmartsheetService, SmartsheetServiceError

router = APIRouter()


class SyncContactRequest(BaseModel):
    email: str
    name: str = ""
    phone: str = ""
    sheet_id: Optional[str] = None


class SmartsheetSettingsRequest(BaseModel):
    api_token: Optional[str] = None
    sheet_id: str = ""
    sync_frequency: str = "daily"
    auto_sync_contacts: bool = True


class UpdateWorkflowRequest(BaseModel):
    email_id: int
    status: str


def _get_current_user(authorization: str, db: Session) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authorization header missing")

    token_data = JWTUtils.verify_token(authorization.replace("Bearer ", ""))
    if not token_data:
        raise HTTPException(status_code=401, detail="Invalid or expired JWT token")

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


def _mask_token(token: str) -> str:
    if not token:
        return ""
    stripped = token.strip()
    if len(stripped) <= 8:
        return "*" * len(stripped)
    return f"{stripped[:4]}...{stripped[-4:]}"


def _resolve_smartsheet_token(user: User) -> str:
    # User token has priority; env token acts as fallback for local/dev usage.
    return (user.smartsheet_token or settings.smartsheet_api_token or "").strip()


@router.get("/settings")
async def get_smartsheet_settings(
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    user = _get_current_user(authorization, db)
    row = _get_or_create_settings_row(user.id, db)
    db.commit()

    token = _resolve_smartsheet_token(user)
    connected = bool(token and (row.smartsheet_sheet_id or "").strip())

    return {
        "smartsheet": {
            "connected": connected,
            "token_masked": _mask_token(token),
            "sheet_id": row.smartsheet_sheet_id or "",
            "sync_frequency": row.smartsheet_sync_frequency or "daily",
            "auto_sync_contacts": bool(row.smartsheet_auto_sync_contacts),
        }
    }


@router.put("/settings")
async def update_smartsheet_settings(
    payload: SmartsheetSettingsRequest,
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    user = _get_current_user(authorization, db)
    row = _get_or_create_settings_row(user.id, db)

    sync_frequency = (payload.sync_frequency or "daily").strip().lower()
    if sync_frequency not in {"realtime", "hourly", "daily", "weekly"}:
        raise HTTPException(status_code=400, detail="Invalid sync frequency")

    sheet_id = (payload.sheet_id or "").strip()
    if not sheet_id:
        raise HTTPException(status_code=400, detail="Smartsheet sheet ID is required")

    incoming_token = (payload.api_token or "").strip()
    token = incoming_token or _resolve_smartsheet_token(user)
    if not token:
        raise HTTPException(status_code=400, detail="Smartsheet API token is required")

    try:
        service = SmartsheetService(token)
        sheet = service.get_sheet(sheet_id)
        sheet_name = sheet.get("name") or "Unknown"
    except SmartsheetServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if incoming_token:
        user.smartsheet_token = incoming_token

    row.smartsheet_sheet_id = sheet_id
    row.smartsheet_sync_frequency = sync_frequency
    row.smartsheet_auto_sync_contacts = bool(payload.auto_sync_contacts)

    db.add(
        ActivityLog(
            user_id=user.id,
            activity_type="smartsheet",
            action="Updated Smartsheet settings",
            details=f"Sheet: {sheet_id} ({sheet_name}), auto sync: {'ON' if row.smartsheet_auto_sync_contacts else 'OFF'}",
        )
    )
    db.commit()

    return {
        "success": True,
        "message": "Smartsheet settings saved",
        "smartsheet": {
            "connected": True,
            "token_masked": _mask_token(token),
            "sheet_id": row.smartsheet_sheet_id,
            "sync_frequency": row.smartsheet_sync_frequency,
            "auto_sync_contacts": bool(row.smartsheet_auto_sync_contacts),
            "sheet_name": sheet_name,
        },
    }


@router.post("/disconnect")
async def disconnect_smartsheet(
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    user = _get_current_user(authorization, db)
    row = _get_or_create_settings_row(user.id, db)

    user.smartsheet_token = None
    row.smartsheet_sheet_id = None

    db.add(
        ActivityLog(
            user_id=user.id,
            activity_type="smartsheet",
            action="Disconnected Smartsheet",
            details=f"User: {user.email}",
        )
    )
    db.commit()

    return {
        "success": True,
        "message": "Smartsheet disconnected",
    }

@router.post("/sync-contact")
async def sync_contact_to_smartsheet(
    payload: SyncContactRequest,
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    """Sync one contact into Smartsheet (upsert by email)."""
    user = _get_current_user(authorization, db)

    email = (payload.email or "").strip().lower()
    if not email:
        raise HTTPException(status_code=400, detail="Contact email is required")
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        raise HTTPException(status_code=400, detail="Contact email format is invalid")

    row = _get_or_create_settings_row(user.id, db)
    token = _resolve_smartsheet_token(user)
    if not token:
        raise HTTPException(status_code=400, detail="Smartsheet API token is not configured")

    sheet_id = (payload.sheet_id or row.smartsheet_sheet_id or "").strip()
    if not sheet_id:
        raise HTTPException(status_code=400, detail="Smartsheet sheet ID is required")

    inferred_name = (payload.name or "").strip() or email.split("@")[0].replace(".", " ").title()
    phone = (payload.phone or "").strip()

    try:
        service = SmartsheetService(token)
        result = service.upsert_contact(sheet_id=sheet_id, email=email, name=inferred_name, phone=phone)
    except SmartsheetServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    db.add(
        ActivityLog(
            user_id=user.id,
            activity_type="smartsheet",
            action="Contact synced to Smartsheet",
            details=f"Email: {email}",
        )
    )
    db.commit()

    return {
        "success": True,
        "message": "Contact synced to Smartsheet",
        "contact": {
            "email": email,
            "name": inferred_name,
            "phone": phone,
        },
        "result": result,
    }

@router.get("/contacts")
async def get_smartsheet_contacts(
    authorization: str = Header(None),
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """Get contacts from Smartsheet"""
    user = _get_current_user(authorization, db)
    row = _get_or_create_settings_row(user.id, db)
    token = _resolve_smartsheet_token(user)
    sheet_id = (row.smartsheet_sheet_id or "").strip()

    if not token:
        raise HTTPException(status_code=400, detail="Smartsheet API token is not configured")
    if not sheet_id:
        raise HTTPException(status_code=400, detail="Smartsheet sheet ID is required")

    try:
        service = SmartsheetService(token)
        contacts = service.get_contacts(sheet_id=sheet_id, limit=max(1, min(limit, 500)))
    except SmartsheetServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "success": True,
        "contacts": contacts,
        "count": len(contacts),
        "sheet_id": sheet_id,
    }

@router.post("/update-workflow")
async def update_workflow_status(
    payload: UpdateWorkflowRequest,
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    """Update workflow status in Smartsheet"""
    user = _get_current_user(authorization, db)
    db.add(
        ActivityLog(
            user_id=user.id,
            activity_type="smartsheet",
            action="Smartsheet workflow updated",
            details=f"Email ID: {payload.email_id}, status: {payload.status}",
        )
    )
    db.commit()
    return {"message": "Workflow update - not yet implemented"}
