from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, UniqueConstraint, event
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

ACTIVITY_LOG_LIMIT = 400

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String, nullable=True)
    full_name = Column(String)
    agent_name = Column(String, nullable=True)
    agent_title = Column(String, nullable=True)
    agent_company = Column(String, nullable=True)
    agent_phone = Column(String, nullable=True)
    agent_email = Column(String, nullable=True)
    agent_signature = Column(Text, nullable=True)
    gmail_token = Column(Text, nullable=True)  # Gmail OAuth token
    microsoft_token = Column(Text, nullable=True)  # Microsoft 365 access token
    microsoft_refresh_token = Column(Text, nullable=True)  # Microsoft 365 refresh token
    microsoft_id = Column(String, nullable=True, unique=True)  # Microsoft user ID
    smartsheet_token = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    emails = relationship("Email", back_populates="user")
    drafts = relationship("EmailDraft", back_populates="user")
    activities = relationship("ActivityLog", back_populates="user")

class Email(Base):
    __tablename__ = "emails"
    __table_args__ = (
        UniqueConstraint("user_id", "gmail_id", name="uq_user_gmail_id"),
    )
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    gmail_id = Column(String, index=True)
    sender = Column(String)
    recipient = Column(String)
    subject = Column(String)
    body = Column(Text)
    received_at = Column(DateTime)
    read = Column(Boolean, default=False)
    reply_sent = Column(Boolean, default=False)
    replied_at = Column(DateTime, nullable=True)
    last_reply_content = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="emails")
    draft = relationship("EmailDraft", back_populates="email", uselist=False)

class EmailDraft(Base):
    __tablename__ = "email_drafts"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    email_id = Column(Integer, ForeignKey("emails.id"))
    ai_generated_reply = Column(Text)
    user_edited_reply = Column(Text, nullable=True)
    is_approved = Column(Boolean, default=False)
    is_sent = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="drafts")
    email = relationship("Email", back_populates="draft")

class Settings(Base):
    __tablename__ = "settings"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    auto_reply_enabled = Column(Boolean, default=False)
    ai_model = Column(String, default="mistral")
    llm_reply_tone = Column(String, default="professional")
    llm_max_response_length = Column(Integer, default=500)
    llm_prompt_template = Column(Text, nullable=True)
    email_sync_frequency = Column(String, default="hourly")
    email_auto_sync = Column(Boolean, default=True)
    smartsheet_sheet_id = Column(String, nullable=True)
    smartsheet_sync_frequency = Column(String, default="daily")
    smartsheet_auto_sync_contacts = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    activity_type = Column(String, index=True)  # sync, ai, sent, auth, smartsheet
    action = Column(String)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    user = relationship("User", back_populates="activities")


@event.listens_for(ActivityLog, "after_insert")
def trim_activity_log(mapper, connection, target):
    """Keep only the most recent ACTIVITY_LOG_LIMIT records per user after each insert."""
    tbl = ActivityLog.__table__
    rows = connection.execute(
        tbl.select()
        .with_only_columns(tbl.c.id)
        .where(tbl.c.user_id == target.user_id)
        .order_by(tbl.c.created_at.desc())
        .limit(ACTIVITY_LOG_LIMIT)
    )
    keep_ids = [row[0] for row in rows]
    if len(keep_ids) >= ACTIVITY_LOG_LIMIT:
        connection.execute(
            tbl.delete().where(
                (tbl.c.user_id == target.user_id) &
                tbl.c.id.notin_(keep_ids)
            )
        )
