from datetime import datetime

from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ActivityLog, Email, User
from ..services.jwt_utils import JWTUtils
from ..services_microsoft import Microsoft365EmailService
from fastapi import Depends

router = APIRouter()


class SendReplyRequest(BaseModel):
    reply_content: str


def _get_current_user(authorization: str, db: Session) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authorization header missing")

    token = authorization.replace("Bearer ", "")
    token_data = JWTUtils.verify_token(token)
    if not token_data:
        raise HTTPException(status_code=401, detail="Invalid or expired JWT token")

    user = db.query(User).filter(User.id == token_data["user_id"]).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def _parse_datetime(value: str):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except Exception:
        return None

@router.get("/")
async def list_emails(
    x_microsoft_token: str = Header(None),
    authorization: str = Header(None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """Get all emails for the authenticated user from Microsoft 365"""
    try:
        print(f"\n[EMAIL] EMAIL LIST ENDPOINT CALLED", flush=True)
        print(f"   x_microsoft_token received: {'YES' if x_microsoft_token else 'NO'}", flush=True)
        
        if x_microsoft_token:
            print(f"   Token type: {x_microsoft_token[:30]}...", flush=True)
            is_jwt = x_microsoft_token.startswith('eyJ')
            is_bearer = x_microsoft_token.startswith('EwA')
            print(f"   Starts with 'eyJ' (JWT): {is_jwt}", flush=True) 
            print(f"   Starts with 'EwA' (Microsoft token): {is_bearer}", flush=True)
        
        if not x_microsoft_token:
            print("[ERROR] NO MICROSOFT TOKEN PROVIDED", flush=True)
            raise HTTPException(status_code=401, detail="Microsoft token required")
        
        print(f"[INFO] Token received (first 50 chars): {x_microsoft_token[:50]}...", flush=True)
        print(f"[INFO] Token type: {type(x_microsoft_token)}", flush=True)
        
        # Create email service with the Microsoft token
        email_service = Microsoft365EmailService(x_microsoft_token)
        user = _get_current_user(authorization, db)
        
        # Fetch emails from Microsoft 365
        emails = await email_service.fetch_emails(max_results=limit, offset=offset)

        persisted_count = 0
        for item in emails:
            gmail_id = item.get("id")
            if not gmail_id:
                continue

            existing = (
                db.query(Email)
                .filter(Email.user_id == user.id, Email.gmail_id == gmail_id)
                .first()
            )
            if existing:
                existing.sender = item.get("sender", existing.sender)
                existing.recipient = item.get("recipient", existing.recipient)
                existing.subject = item.get("subject", existing.subject)
                existing.body = item.get("body", existing.body)
                existing.received_at = _parse_datetime(item.get("received_at")) or existing.received_at
            else:
                db.add(
                    Email(
                        user_id=user.id,
                        gmail_id=gmail_id,
                        sender=item.get("sender", ""),
                        recipient=item.get("recipient", ""),
                        subject=item.get("subject", ""),
                        body=item.get("body", ""),
                        received_at=_parse_datetime(item.get("received_at")),
                    )
                )
                persisted_count += 1

        if persisted_count > 0:
            db.add(
                ActivityLog(
                    user_id=user.id,
                    activity_type="sync",
                    action="Synced emails from Microsoft 365",
                    details=f"Fetched: {len(emails)}, new: {persisted_count}",
                )
            )
        db.commit()

        persisted_rows = (
            db.query(Email)
            .filter(Email.user_id == user.id, Email.gmail_id.in_([e.get("id") for e in emails if e.get("id")]))
            .all()
        )
        persisted_map = {row.gmail_id: row for row in persisted_rows}

        for item in emails:
            row = persisted_map.get(item.get("id"))
            if row:
                item["reply_sent"] = bool(row.reply_sent)
                item["replied_at"] = row.replied_at.isoformat() if row.replied_at else None
                item["last_reply_content"] = row.last_reply_content
            else:
                item["reply_sent"] = False
                item["replied_at"] = None
                item["last_reply_content"] = None
        
        return {
            "success": True,
            "emails": emails,
            "count": len(emails),
            "limit": limit,
            "offset": offset,
            "has_more": len(emails) == limit,
        }
    except Exception as e:
        if isinstance(e, PermissionError):
            raise HTTPException(status_code=401, detail=str(e))
        print(f"[ERROR] Error in list_emails: {str(e)}", flush=True)
        raise HTTPException(status_code=500, detail=f"Failed to fetch emails: {str(e)}")

@router.get("/{email_id}")
async def get_email(email_id: str, x_microsoft_token: str = Header(None)):
    """Get a specific email by ID"""
    try:
        if not x_microsoft_token:
            raise HTTPException(status_code=401, detail="Microsoft token required")
        
        email_service = Microsoft365EmailService(x_microsoft_token)
        email = await email_service.get_email(email_id)
        
        return {
            "success": True,
            "email": email
        }
    except Exception as e:
        if isinstance(e, PermissionError):
            raise HTTPException(status_code=401, detail=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to fetch email: {str(e)}")


@router.get("/stats/count")
async def get_email_counts(
    x_microsoft_token: str = Header(None),
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    """Get total email counts from Microsoft Inbox and local persisted DB."""
    try:
        if not x_microsoft_token:
            raise HTTPException(status_code=401, detail="Microsoft token required")

        user = _get_current_user(authorization, db)
        email_service = Microsoft365EmailService(x_microsoft_token)

        microsoft_inbox_total = await email_service.get_inbox_total_count()
        local_persisted_total = (
            db.query(Email)
            .filter(Email.user_id == user.id)
            .count()
        )

        return {
            "success": True,
            "microsoft_inbox_total": microsoft_inbox_total,
            "local_persisted_total": local_persisted_total,
        }
    except Exception as e:
        if isinstance(e, PermissionError):
            raise HTTPException(status_code=401, detail=str(e))
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=500, detail=f"Failed to fetch email counts: {str(e)}")

@router.post("/{email_id}/send-reply")
async def send_email_reply(
    email_id: str,
    payload: SendReplyRequest,
    x_microsoft_token: str = Header(None),
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    """Send a reply to an email"""
    try:
        if not x_microsoft_token:
            raise HTTPException(status_code=401, detail="Microsoft token required")
        user = _get_current_user(authorization, db)

        email_row = (
            db.query(Email)
            .filter(Email.user_id == user.id, Email.gmail_id == email_id)
            .first()
        )
        if email_row and email_row.reply_sent:
            raise HTTPException(
                status_code=409,
                detail={
                    "message": "Reply already sent for this email",
                    "replied_at": email_row.replied_at.isoformat() if email_row.replied_at else None,
                    "last_reply_content": email_row.last_reply_content,
                },
            )

        email_service = Microsoft365EmailService(x_microsoft_token)
        success = await email_service.send_reply(email_id, payload.reply_content)
        
        if success:
            if email_row:
                email_row.reply_sent = True
                email_row.replied_at = datetime.utcnow()
                email_row.last_reply_content = payload.reply_content

            db.add(
                ActivityLog(
                    user_id=user.id,
                    activity_type="sent",
                    action="Sent email reply",
                    details=f"Subject: {(email_row.subject if email_row and email_row.subject else '(No Subject)')}",
                )
            )
            db.commit()
            return {
                "success": True,
                "message": "Reply sent successfully",
                "reply_sent": True,
                "replied_at": email_row.replied_at.isoformat() if email_row and email_row.replied_at else None,
            }
        else:
            return {"success": False, "message": "Failed to send reply"}
    except Exception as e:
        if isinstance(e, PermissionError):
            raise HTTPException(status_code=401, detail=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to send reply: {str(e)}")


@router.delete("/{email_id}")
async def delete_email(
    email_id: str,
    x_microsoft_token: str = Header(None),
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    """Delete an email from Microsoft inbox and local DB mirror."""
    try:
        if not x_microsoft_token:
            raise HTTPException(status_code=401, detail="Microsoft token required")

        user = _get_current_user(authorization, db)
        email_service = Microsoft365EmailService(x_microsoft_token)
        success = await email_service.delete_email(email_id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete email")

        local_row = (
            db.query(Email)
            .filter(Email.user_id == user.id, Email.gmail_id == email_id)
            .first()
        )
        if local_row:
            db.delete(local_row)

        db.add(
            ActivityLog(
                user_id=user.id,
                activity_type="delete",
                action="Deleted email",
                details=f"Subject: {(local_row.subject if local_row and local_row.subject else '(No Subject)')}",
            )
        )
        db.commit()

        return {"success": True, "message": "Email deleted successfully", "email_id": email_id}
    except Exception as e:
        if isinstance(e, PermissionError):
            status = 403 if "Missing permission" in str(e) else 401
            raise HTTPException(status_code=status, detail=str(e))
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=500, detail=f"Failed to delete email: {str(e)}")
