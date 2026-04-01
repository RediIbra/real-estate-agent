from typing import Optional
import html
import re

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ActivityLog, Settings, User
from ..config import settings
from ..services.llm_service import LLMService, LLMServiceError
from ..services.jwt_utils import JWTUtils
from ..services_microsoft import Microsoft365EmailService
from fastapi import Depends

router = APIRouter()


def _clean_html_to_text(value: str) -> str:
    """Normalize HTML-ish body content into plain text."""
    if not value:
        return ""

    text = value

    # Remove CSS/JS/comment noise from rich HTML emails.
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.DOTALL)
    text = re.sub(
        r"<(style|script|head|noscript|meta|link|title)[^>]*>.*?</\1>",
        " ",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    text = re.sub(
        r"(?:^|\n)\s*[a-z0-9\.#\-\s>,:\[\]\(\)\"'=@]+\s*\{[\s\S]*?\}",
        "\n",
        text,
        flags=re.IGNORECASE,
    )

    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"</p\s*>", "\n\n", text, flags=re.IGNORECASE)
    text = re.sub(r"</(div|li|tr|h1|h2|h3|h4|h5|h6)\s*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = text.replace("\xa0", " ")
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _trim_email_thread(value: str) -> str:
    """Keep only the newest message block and drop long quoted history."""
    if not value:
        return ""

    separators = [
        r"(?im)^\s*on\s+.+\s+wrote:\s*$",
        r"(?im)^\s*from:\s*.*$",
        r"(?im)^\s*sent:\s*.*$",
        r"(?im)^\s*subject:\s*.*$",
        r"(?im)^\s*-{2,}\s*original\s+message\s*-{2,}\s*$",
        r"(?im)^\s*_{5,}\s*$",
    ]

    cut_at = None
    for pattern in separators:
        match = re.search(pattern, value)
        if match:
            cut_at = match.start() if cut_at is None else min(cut_at, match.start())

    if cut_at is not None and cut_at > 0:
        value = value[:cut_at]

    # Remove quoted lines that still remain from reply chains.
    value = re.sub(r"(?im)^\s*>.*$", "", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip()


class GenerateReplyRequest(BaseModel):
    email_id: Optional[str] = None
    email_subject: Optional[str] = None
    email_body: Optional[str] = None
    sender_name: Optional[str] = None
    sender_email: Optional[str] = None
    context: Optional[str] = ""


class AISettingsRequest(BaseModel):
    llm_model: str = "mistral:latest"
    reply_tone: str = "professional"
    auto_generate_replies: bool = False
    max_response_length: int = 500
    prompt_template: Optional[str] = None


def _get_current_user(authorization: str, db: Session) -> Optional[User]:
    if not authorization or not authorization.startswith("Bearer "):
        return None

    token = authorization.replace("Bearer ", "")
    token_data = JWTUtils.verify_token(token)
    if not token_data:
        return None

    return db.query(User).filter(User.id == token_data["user_id"]).first()


def _get_or_create_settings_row(user_id: int, db: Session) -> Settings:
    row = db.query(Settings).filter(Settings.user_id == user_id).first()
    if row:
        return row

    row = Settings(user_id=user_id)
    db.add(row)
    db.flush()
    return row

@router.post("/generate-reply")
async def generate_email_reply(
    payload: GenerateReplyRequest,
    x_microsoft_token: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """Generate a real-estate-focused AI reply from email content."""
    try:
        subject = (payload.email_subject or "").strip()
        body = _trim_email_thread(_clean_html_to_text((payload.email_body or "").strip()))
        sender_name = (payload.sender_name or "").strip()
        sender_email = (payload.sender_email or "").strip()

        # Fallback: fetch full content from Microsoft if only email_id is provided.
        if (not body or not subject) and payload.email_id and x_microsoft_token:
            email_service = Microsoft365EmailService(x_microsoft_token)
            email = await email_service.get_email(payload.email_id)
            if email:
                subject = subject or email.get("subject", "")
                body = body or _trim_email_thread(_clean_html_to_text(email.get("body", "")))
                sender_name = sender_name or email.get("sender_name", "")
                sender_email = sender_email or email.get("sender", "")

        if not body:
            raise HTTPException(
                status_code=400,
                detail="Email body is required to generate a reply",
            )

        user = _get_current_user(authorization, db)
        user_settings = None
        llm_model = None
        agent_profile = None
        if user:
            user_settings = _get_or_create_settings_row(user.id, db)
            llm_model = (user_settings.ai_model or "").strip() or None
            agent_profile = {
                "agent_name": user.agent_name or user.full_name or "",
                "agent_title": user.agent_title or "",
                "agent_company": user.agent_company or "",
                "agent_phone": user.agent_phone or "",
                "agent_email": user.agent_email or user.email or "",
                "agent_signature": user.agent_signature or "",
            }

        llm_service = LLMService(model=llm_model)
        try:
            generated_reply = await llm_service.generate_reply(
                email_content=body,
                context=payload.context or "",
                email_subject=subject,
                sender_name=sender_name,
                sender_email=sender_email,
                agent_profile=agent_profile,
                reply_tone=(user_settings.llm_reply_tone if user_settings else "professional"),
                max_response_length=(user_settings.llm_max_response_length if user_settings else 500),
                prompt_template=(user_settings.llm_prompt_template if user_settings else None),
            )
        except LLMServiceError as e:
            error_text = str(e)
            fallback_model = (settings.llm_model or "").strip()
            should_retry_with_fallback = (
                "not found" in error_text.lower()
                and "model" in error_text.lower()
                and fallback_model
                and fallback_model != llm_service.model
            )

            if not should_retry_with_fallback:
                raise HTTPException(status_code=503, detail=error_text)

            print(
                f"[LLM] Model '{llm_service.model}' unavailable. Retrying with fallback '{fallback_model}'.",
                flush=True,
            )
            fallback_service = LLMService(model=fallback_model)
            try:
                generated_reply = await fallback_service.generate_reply(
                    email_content=body,
                    context=payload.context or "",
                    email_subject=subject,
                    sender_name=sender_name,
                    sender_email=sender_email,
                    agent_profile=agent_profile,
                    reply_tone=(user_settings.llm_reply_tone if user_settings else "professional"),
                    max_response_length=(user_settings.llm_max_response_length if user_settings else 500),
                    prompt_template=(user_settings.llm_prompt_template if user_settings else None),
                )
                llm_service = fallback_service
                if user_settings:
                    user_settings.ai_model = fallback_model
                    db.add(
                        ActivityLog(
                            user_id=user.id,
                            activity_type="settings",
                            action="Auto-corrected unavailable LLM model",
                            details=f"Updated AI model to fallback: {fallback_model}",
                        )
                    )
            except LLMServiceError as fallback_error:
                raise HTTPException(status_code=503, detail=str(fallback_error))

        if user:
            db.add(
                ActivityLog(
                    user_id=user.id,
                    activity_type="ai",
                    action="Generated email reply",
                    details=f"Subject: {subject or '(No Subject)'}",
                )
            )
            db.commit()

        return {
            "email_id": payload.email_id,
            "generated_reply": generated_reply,
            "model": llm_service.model,
            "source": "llm",
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate reply: {str(e)}")


@router.get("/models")
async def get_llm_models():
    llm_service = LLMService()
    models = await llm_service.list_models()
    configured_models = llm_service.configured_models()
    return {
        "models": models,
        "configured_models": configured_models,
        "discover_models": bool(settings.llm_discover_models),
        "default_model": llm_service.model,
    }


@router.get("/settings")
async def get_llm_settings(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    user = _get_current_user(authorization, db)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or missing authorization")

    row = _get_or_create_settings_row(user.id, db)
    llm_service = LLMService()
    available_models = await llm_service.list_models()
    fallback_model = (settings.llm_model or llm_service.model or "mistral:latest").strip()
    selected_model = (row.ai_model or "").strip() or fallback_model

    if available_models and selected_model not in available_models:
        selected_model = fallback_model if fallback_model in available_models else available_models[0]
        row.ai_model = selected_model

    db.commit()
    return {
        "settings": {
            "llm_model": selected_model,
            "reply_tone": row.llm_reply_tone or "professional",
            "auto_generate_replies": bool(row.auto_reply_enabled),
            "max_response_length": int(row.llm_max_response_length or 500),
            "prompt_template": (row.llm_prompt_template or LLMService.get_default_prompt_template()),
            "is_custom_prompt": bool((row.llm_prompt_template or "").strip()),
        }
    }


@router.put("/settings")
async def update_llm_settings(
    payload: AISettingsRequest,
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    user = _get_current_user(authorization, db)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or missing authorization")

    tone = (payload.reply_tone or "professional").strip().lower()
    if tone not in {"professional", "friendly", "formal", "casual"}:
        raise HTTPException(status_code=400, detail="Invalid reply tone")

    max_len = max(100, min(int(payload.max_response_length or 500), 3000))
    model_name = (payload.llm_model or "mistral:latest").strip()
    if not model_name:
        raise HTTPException(status_code=400, detail="LLM model is required")

    llm_service = LLMService()
    available_models = await llm_service.list_models()
    if available_models and model_name not in available_models:
        raise HTTPException(
            status_code=400,
            detail=f"LLM model '{model_name}' is not available. Available models: {', '.join(available_models)}",
        )

    print(
        f"[LLM] Model updated from settings: user_id={user.id} model='{model_name}'",
        flush=True,
    )

    row = _get_or_create_settings_row(user.id, db)
    row.ai_model = model_name
    row.llm_reply_tone = tone
    row.auto_reply_enabled = bool(payload.auto_generate_replies)
    row.llm_max_response_length = max_len
    if payload.prompt_template is not None:
        cleaned_prompt = (payload.prompt_template or "").strip()
        row.llm_prompt_template = cleaned_prompt if cleaned_prompt else None

    db.add(
        ActivityLog(
            user_id=user.id,
            activity_type="settings",
            action="Updated AI & LLM settings",
            details=f"Model: {row.ai_model}, Tone: {row.llm_reply_tone}, Auto-generate: {'ON' if row.auto_reply_enabled else 'OFF'}",
        )
    )
    db.commit()

    return {
        "success": True,
        "message": "AI settings saved",
        "settings": {
            "llm_model": row.ai_model,
            "reply_tone": row.llm_reply_tone,
            "auto_generate_replies": bool(row.auto_reply_enabled),
            "max_response_length": int(row.llm_max_response_length or 500),
            "prompt_template": (row.llm_prompt_template or LLMService.get_default_prompt_template()),
            "is_custom_prompt": bool((row.llm_prompt_template or "").strip()),
        },
    }


@router.post("/settings/reset-prompt")
async def reset_llm_prompt_template(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    user = _get_current_user(authorization, db)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or missing authorization")

    row = _get_or_create_settings_row(user.id, db)
    row.llm_prompt_template = None

    db.add(
        ActivityLog(
            user_id=user.id,
            activity_type="settings",
            action="Reset AI prompt template",
            details="Restored default prompt template",
        )
    )
    db.commit()

    return {
        "success": True,
        "message": "Prompt template reset to default",
        "prompt_template": LLMService.get_default_prompt_template(),
        "is_custom_prompt": False,
    }

@router.get("/status")
async def check_llm_status():
    """Check if LLM service is available."""
    llm_service = LLMService()
    healthy = await llm_service.check_health()
    return {
        "status": "available" if healthy else "unavailable",
        "model": llm_service.model,
        "api_url": llm_service.api_url,
    }
