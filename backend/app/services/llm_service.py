"""LLM integration service for generating email replies"""
import asyncio
import os
import re

import aiohttp
from ..config import settings


class LLMServiceError(Exception):
    """Raised when LLM generation fails."""
    pass

class LLMService:
    """Service for interacting with LLM (Ollama, Hugging Face, etc.)"""
    
    def __init__(self, api_url: str = None, model: str = None):
        self.api_url = self._resolve_api_url(api_url or settings.llm_api_url)
        self.model = model or settings.llm_model
        self.request_timeout_seconds = max(10, int(settings.llm_request_timeout_seconds or 120))
        self.tags_timeout_seconds = max(3, int(settings.llm_tags_timeout_seconds or 10))
        self.max_input_chars = max(1000, int(settings.llm_max_input_chars or 12000))
        self.num_predict = max(64, int(settings.llm_num_predict or 220))
        self.num_ctx = max(1024, int(settings.llm_num_ctx or 4096))
        self.retry_on_timeout = bool(settings.llm_retry_on_timeout)
        print(f"[LLM INIT] Using model: {self.model} | API URL: {self.api_url}", flush=True)

    @staticmethod
    def _running_in_docker() -> bool:
        return os.path.exists('/.dockerenv')

    def _resolve_api_url(self, api_url: str) -> str:
        """Map localhost LLM URL to host gateway when backend runs in Docker."""
        resolved = (api_url or '').strip() or 'http://localhost:11434'
        if self._running_in_docker() and ('localhost' in resolved or '127.0.0.1' in resolved):
            resolved = resolved.replace('localhost', 'host.docker.internal').replace('127.0.0.1', 'host.docker.internal')
        return resolved

    def _truncate_text(self, text: str, limit: int) -> str:
        if not text:
            return ""
        if len(text) <= limit:
            return text
        # Keep head and tail because many emails place key asks near the top and signatures at the end.
        head = int(limit * 0.75)
        tail = max(0, limit - head)
        return f"{text[:head]}\n\n[...truncated for speed...]\n\n{text[-tail:]}".strip()

    @staticmethod
    def get_default_prompt_template() -> str:
        return """You are an expert real estate agent assistant writing client-ready replies.

Write as a trustworthy, proactive real estate professional.
Rules:
- Keep the tone warm, confident, and concise.
- Preferred tone style: {reply_tone}.
- Acknowledge the client's request clearly.
    - For simple greetings (e.g. 'hi', 'how are you'), respond naturally and briefly, then offer to help with property needs.
- Provide practical next steps (showing, call, paperwork, financing, timeline, or documents) when relevant.
- Never invent property facts, pricing, or availability.
- Do not output unresolved placeholders such as [link], [name], [email], or [phone].
- If details are missing, ask 1-2 clarifying questions.
- Keep the response under approximately {max_response_length} characters.
- Output only the email body text. No markdown. No labels.
    - Add a polite sign-off.
{signature_instruction}

Incoming email details:
Subject: {email_subject}
Sender name: {sender_name}
Sender email: {sender_email}

Email content:
{email_content}
"""

    def _render_prompt(self, template: str, values: dict[str, str]) -> str:
        rendered = template
        for key, value in values.items():
            rendered = rendered.replace(f"{{{key}}}", str(value or ""))
        return rendered

    def _profile_value(self, profile: dict, key: str, fallback: str = "") -> str:
        if profile and profile.get(key):
            return str(profile.get(key)).strip()
        return fallback.strip() if isinstance(fallback, str) else ""

    def _build_signature(self, profile: dict | None = None) -> str:
        """Always build a full professional signature block from profile fields and signature."""
        agent_name = self._profile_value(profile, "agent_name", settings.agent_name)
        agent_title = self._profile_value(profile, "agent_title", settings.agent_title)
        agent_company = self._profile_value(profile, "agent_company", settings.agent_company)
        agent_phone = self._profile_value(profile, "agent_phone", settings.agent_phone)
        agent_email = self._profile_value(profile, "agent_email", settings.agent_email)
        agent_signature = self._profile_value(profile, "agent_signature", settings.agent_signature)

        lines = []
        if agent_signature:
            lines.append(agent_signature)
        if agent_name:
            lines.append(agent_name)
        if agent_title:
            lines.append(agent_title)
        if agent_company:
            lines.append(agent_company)
        if agent_phone:
            lines.append(f"Phone: {agent_phone}")
        if agent_email:
            lines.append(f"Email: {agent_email}")

        return "\n".join(lines).strip()

    def _replace_placeholders(self, text: str, signature: str, profile: dict | None = None) -> str:
        """Replace common template placeholders with configured agent details."""
        if not text:
            return text

        agent_name = self._profile_value(profile, "agent_name", settings.agent_name)
        agent_email = self._profile_value(profile, "agent_email", settings.agent_email)
        agent_phone = self._profile_value(profile, "agent_phone", settings.agent_phone)
        agent_company = self._profile_value(profile, "agent_company", settings.agent_company)

        contact_info = " | ".join(
            [item for item in [agent_email, agent_phone] if item]
        )

        replacements = {
            r"\[\s*Your\s+Name\s*\]": agent_name,
            r"\[\s*Your\s+Email\s*\]": agent_email,
            r"\[\s*Your\s+Phone\s+Number\s*\]": agent_phone,
            r"\[\s*Your\s+Real\s+Estate\s+Company\s*\]": agent_company,
            r"\[\s*Your\s+Brokerage\s*\]": agent_company,
            r"\[\s*Your\s+Contact\s+Information(?:\s*,\s*if\s+provided)?\s*\]": contact_info,
        }

        result = text
        for pattern, value in replacements.items():
            replacement_value = value if value else ""
            result = re.sub(pattern, replacement_value, result, flags=re.IGNORECASE)

        # Remove unresolved bracket placeholders like [manage app link] that models may emit.
        result = re.sub(r"\[[^\]\n]{2,120}\]", "", result)

        # Remove dangling contact labels with no values.
        result = re.sub(r"(?im)^\s*(Email|Phone|Website|Link)\s*:\s*$", "", result)

        # Collapse extra blank lines after replacements.
        result = re.sub(r"\n{3,}", "\n\n", result).strip()

        # Clean malformed greeting patterns like "Dear ,".
        result = re.sub(r"(?im)^(Dear|Hi|Hello)\s*,\s*$", r"\1,", result)
        result = re.sub(r"(?im)^(Dear|Hi|Hello)\s*,\s*\n", r"\1,\n", result)

        if signature:
            if signature not in result:
                result = f"{result}\n\n{signature}".strip()

        return result

    def _fit_reply_with_signature(self, reply: str, signature: str, max_len: int) -> str:
        """Keep signature in final output even when max length is tight."""
        cleaned = (reply or "").strip()
        if not cleaned:
            return signature.strip() if signature else ""

        if not signature:
            if len(cleaned) <= max_len:
                return cleaned
            return cleaned[:max_len].rsplit(" ", 1)[0].strip()

        sig = signature.strip()
        # Remove duplicate signature blocks before appending one final copy.
        body = cleaned.replace(sig, "").strip()

        if not max_len or max_len <= 0:
            return f"{body}\n\n{sig}".strip()

        reserve = len(sig) + 2
        if reserve >= max_len:
            # Prioritize identity block when limit is very small.
            return sig

        allowed_body = max_len - reserve
        if len(body) > allowed_body:
            body = body[:allowed_body].rsplit(" ", 1)[0].strip()

        return f"{body}\n\n{sig}".strip() if body else sig
    
    async def generate_reply(
        self,
        email_content: str,
        context: str = "",
        email_subject: str = "",
        sender_name: str = "",
        sender_email: str = "",
        agent_profile: dict | None = None,
        reply_tone: str = "professional",
        max_response_length: int = 500,
        prompt_template: str | None = None,
    ) -> str:
        """
        Generate an email reply using LLM
        
        Args:
            email_content: The original email content
            context: Additional context (e.g., user preferences, business info)
            email_subject: Subject of the incoming email
            sender_name: Sender display name
            sender_email: Sender email address
        
        Returns:
            Generated reply text
        """
        signature = self._build_signature(agent_profile)
        max_len = max(100, min(max_response_length or 500, 3000))
        # Fast path: keep prompt compact so local models respond in practical time.
        effective_input_limit = max(1400, min(self.max_input_chars, max_len * 5))
        bounded_email_content = self._truncate_text(email_content or "", effective_input_limit)
        effective_num_predict = max(80, min(self.num_predict, (max_len // 6) + 45))
        effective_num_ctx = max(1024, min(self.num_ctx, max(1536, effective_input_limit + 600)))
        selected_template = (prompt_template or "").strip() or self.get_default_prompt_template()
        signature_instruction = (
            f"- Use this exact signature block at the end:\n{signature}"
            if signature
            else "- If no signature is configured, do not invent contact details."
        )

        prompt = self._render_prompt(
            selected_template,
            {
                "reply_tone": reply_tone or "professional",
                "max_response_length": str(max_len),
                "signature_instruction": signature_instruction,
                "email_subject": email_subject or "(No Subject)",
                "sender_name": sender_name or "there",
                "sender_email": sender_email or "(Unknown)",
                "email_content": bounded_email_content,
            },
        )

        # Detect OpenAI endpoint
        is_openai = "openai" in (self.api_url or "").lower() or "api.openai.com" in (self.api_url or "").lower()
        if is_openai:
            openai_api_key = os.getenv("OPENAI_API_KEY") or getattr(settings, "openai_api_key", None)
            if not openai_api_key:
                raise LLMServiceError("OPENAI_API_KEY not set in environment or settings.")
            generate_url = f"{self.api_url.rstrip('/')}/v1/chat/completions"
            payload = {
                "model": self.model or "gpt-3.5-turbo",
                "messages": [
                    {"role": "system", "content": "You are an expert real estate agent assistant writing client-ready replies."},
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": max_len,
                "temperature": 0.4
            }
            headers = {
                "Authorization": f"Bearer {openai_api_key}",
                "Content-Type": "application/json"
            }
            print(f"[LLM] Calling OpenAI model='{self.model}' api_url='{self.api_url.rstrip('/')}' prompt_chars={len(prompt)} max_tokens={max_len}", flush=True)
            try:
                async with aiohttp.ClientSession() as session:
                    timeout = aiohttp.ClientTimeout(total=self.request_timeout_seconds)
                    async with session.post(generate_url, json=payload, headers=headers, timeout=timeout) as response:
                        if response.status != 200:
                            error_text = await response.text()
                            raise LLMServiceError(f"OpenAI API returned {response.status}: {error_text[:200]}")
                        data = await response.json()
                        reply = (data.get("choices", [{}])[0].get("message", {}).get("content", "")).strip()
                        if not reply:
                            # Instead of raising, return a user-friendly message
                            reply = "AI could not generate a reply at this time. Please try again later."
                        result = self._replace_placeholders(reply, signature, agent_profile)
                        return self._fit_reply_with_signature(result, signature, max_len)
            except Exception as e:
                raise LLMServiceError(f"OpenAI API error: {str(e)}") from e
        else:
            # Supports Ollama's /api/generate endpoint by default.
            generate_url = f"{self.api_url.rstrip('/')}/api/generate"
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.4,
                    "num_predict": effective_num_predict,
                    "num_ctx": effective_num_ctx,
                },
            }
            print(
                f"[LLM] Calling Ollama model='{self.model}' api_url='{self.api_url.rstrip('/')}' prompt_chars={len(prompt)} num_predict={effective_num_predict} num_ctx={effective_num_ctx}",
                flush=True,
            )
            try:
                async with aiohttp.ClientSession() as session:
                    timeout = aiohttp.ClientTimeout(total=self.request_timeout_seconds)
                    async with session.post(generate_url, json=payload, timeout=timeout) as response:
                        if response.status != 200:
                            error_text = await response.text()
                            raise LLMServiceError(
                                f"LLM API returned {response.status}: {error_text[:200]}"
                            )
                        data = await response.json()
                        reply = (data.get("response") or "").strip()
                        if not reply:
                            raise LLMServiceError("LLM returned an empty reply")
                        result = self._replace_placeholders(reply, signature, agent_profile)
                        return self._fit_reply_with_signature(result, signature, max_len)
            except aiohttp.ClientError as e:
                raise LLMServiceError(f"LLM connection error: {str(e)}") from e
            except asyncio.TimeoutError as e:
                if self.retry_on_timeout:
                    retry_payload = dict(payload)
                    retry_payload["prompt"] = self._truncate_text(prompt, max(900, effective_input_limit // 2))
                    retry_options = dict(payload.get("options") or {})
                    retry_options["num_predict"] = max(64, min(effective_num_predict, 96))
                    retry_options["num_ctx"] = max(1024, min(effective_num_ctx, 1792))
                    retry_payload["options"] = retry_options

                    try:
                        print("[LLM] Timeout hit. Retrying once with smaller prompt/options.", flush=True)
                        async with aiohttp.ClientSession() as retry_session:
                            timeout = aiohttp.ClientTimeout(total=self.request_timeout_seconds)
                            async with retry_session.post(generate_url, json=retry_payload, timeout=timeout) as response:
                                if response.status != 200:
                                    error_text = await response.text()
                                    raise LLMServiceError(
                                        f"LLM API returned {response.status}: {error_text[:200]}"
                                    )
                                data = await response.json()
                                reply = (data.get("response") or "").strip()
                                if not reply:
                                    raise LLMServiceError("LLM returned an empty reply")
                                result = self._replace_placeholders(reply, signature, agent_profile)
                                return self._fit_reply_with_signature(result, signature, max_len)
                    except asyncio.TimeoutError as retry_error:
                        raise LLMServiceError(
                            f"LLM request timed out after {self.request_timeout_seconds}s (including retry)"
                        ) from retry_error
                    except aiohttp.ClientError as retry_conn_error:
                        raise LLMServiceError(f"LLM connection error during retry: {str(retry_conn_error)}") from retry_conn_error

                raise LLMServiceError(
                    f"LLM request timed out after {self.request_timeout_seconds}s"
                ) from e

    async def check_health(self) -> bool:
        """Check if LLM service is available."""
        tags_url = f"{self.api_url.rstrip('/')}/api/tags"
        try:
            async with aiohttp.ClientSession() as session:
                timeout = aiohttp.ClientTimeout(total=self.tags_timeout_seconds)
                async with session.get(tags_url, timeout=timeout) as response:
                    return response.status == 200
        except Exception:
            return False

    @staticmethod
    def configured_models() -> list[str]:
        """Return comma-separated model names configured in .env via LLM_MODELS."""
        raw = (settings.llm_models or "").strip()
        if not raw:
            return []

        models: list[str] = []
        for item in raw.split(","):
            name = item.strip()
            if name and name not in models:
                models.append(name)
        return models

    async def _discover_ollama_models(self) -> list[str]:
        """Return model names discovered from Ollama /api/tags."""
        tags_url = f"{self.api_url.rstrip('/')}/api/tags"
        try:
            async with aiohttp.ClientSession() as session:
                timeout = aiohttp.ClientTimeout(total=self.tags_timeout_seconds)
                async with session.get(tags_url, timeout=timeout) as response:
                    if response.status != 200:
                        return []
                    data = await response.json()
                    models = data.get("models") or []
                    names = [m.get("name", "") for m in models if m.get("name")]
                    return sorted(set(names))
        except Exception:
            return []

    async def list_models(self) -> list[str]:
        """Return model list for UI (LLM_MODELS plus discovered Ollama models)."""
        configured = self.configured_models()
        discovered = await self._discover_ollama_models() if settings.llm_discover_models else []

        merged: list[str] = []
        for name in configured + discovered:
            if name and name not in merged:
                merged.append(name)

        if not merged:
            merged = [self.model]
        return merged
