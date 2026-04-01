from datetime import datetime, timezone

from fastapi import APIRouter, Header, HTTPException, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ActivityLog, Email, User
from ..services.jwt_utils import JWTUtils
from ..services_microsoft import Microsoft365EmailService

router = APIRouter()


def _to_utc_iso(value: datetime | None) -> str | None:
    if not value:
        return None

    # Treat naive DB timestamps as UTC and always return explicit UTC format.
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    else:
        value = value.astimezone(timezone.utc)

    return value.isoformat().replace("+00:00", "Z")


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


@router.get("/activity")
async def get_activity(
    offset: int = 0,
    limit: int = 20,
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    user = _get_current_user(authorization, db)
    total = db.query(func.count(ActivityLog.id)).filter(ActivityLog.user_id == user.id).scalar() or 0
    rows = (
        db.query(ActivityLog)
        .filter(ActivityLog.user_id == user.id)
        .order_by(ActivityLog.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return {
        "items": [
            {
                "id": row.id,
                "action": row.action,
                "type": row.activity_type,
                "details": row.details,
                "created_at": _to_utc_iso(row.created_at),
            }
            for row in rows
        ],
        "total": total,
        "has_more": offset + len(rows) < total,
    }


@router.get("/stats")
async def get_dashboard_stats(
    authorization: str = Header(None),
    x_microsoft_token: str = Header(None),
    db: Session = Depends(get_db),
):
    user = _get_current_user(authorization, db)

    missing_created_at_rows = (
        db.query(ActivityLog)
        .filter(ActivityLog.user_id == user.id, ActivityLog.created_at.is_(None))
        .all()
    )
    if missing_created_at_rows:
        now_utc = datetime.utcnow()
        for row in missing_created_at_rows:
            row.created_at = now_utc
        db.commit()

    total_emails = db.query(func.count(Email.id)).filter(Email.user_id == user.id).scalar() or 0
    if x_microsoft_token:
        try:
            email_service = Microsoft365EmailService(x_microsoft_token)
            microsoft_total = await email_service.get_inbox_total_count()
            if microsoft_total > 0:
                total_emails = microsoft_total
        except Exception:
            # Fallback to local persisted count if Graph count call fails.
            pass
    replies_generated = (
        db.query(func.count(ActivityLog.id))
        .filter(ActivityLog.user_id == user.id, ActivityLog.activity_type == "ai")
        .scalar()
        or 0
    )
    replies_sent = (
        db.query(func.count(ActivityLog.id))
        .filter(ActivityLog.user_id == user.id, ActivityLog.activity_type == "sent")
        .scalar()
        or 0
    )
    contacts_synced = (
        db.query(func.count(func.distinct(ActivityLog.details)))
        .filter(
            ActivityLog.user_id == user.id,
            ActivityLog.activity_type == "smartsheet",
            ActivityLog.action == "Contact synced to Smartsheet",
        )
        .scalar()
        or 0
    )

    recent_rows = (
        db.query(ActivityLog)
        .filter(ActivityLog.user_id == user.id)
        .order_by(ActivityLog.created_at.desc())
        .limit(10)
        .all()
    )

    recent_activity = [
        {
            "id": row.id,
            "action": row.action,
            "type": row.activity_type,
            "details": row.details,
            "created_at": _to_utc_iso(row.created_at),
        }
        for row in recent_rows
    ]

    return {
        "stats": {
            "totalEmails": total_emails,
            "repliesGenerated": replies_generated,
            "repliesSent": replies_sent,
            "contactsSynced": contacts_synced,
        },
        "recentActivity": recent_activity,
    }
