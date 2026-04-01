from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Database
    database_url: str

    # Gmail OAuth
    gmail_client_id: str
    gmail_client_secret: str
    gmail_redirect_uri: str

    # Microsoft 365
    microsoft_client_id: str
    microsoft_client_secret: str
    microsoft_tenant: str
    microsoft_redirect_uri: str

    # Smartsheet API
    smartsheet_api_token: str

    # JWT
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24

    # LLM
    llm_api_url: str
    llm_model: str
    llm_models: str
    llm_discover_models: bool = False
    llm_request_timeout_seconds: int = 90
    llm_tags_timeout_seconds: int = 10
    llm_max_input_chars: int = 7000
    llm_num_predict: int = 160
    llm_num_ctx: int = 3072
    llm_retry_on_timeout: bool = True
    openai_api_key: str

    # Agent profile/signature (used by AI replies)
    agent_name: str = ""
    agent_title: str = "Real Estate Agent"
    agent_company: str = ""
    agent_phone: str = ""
    agent_email: str = ""
    agent_signature: str = ""

    # CORS
    frontend_url: str
    allowed_origins: List[str] = []
    allowed_origins_csv: str = ""

    class Config:
        env_file = ".env"
        case_sensitive = False

    def get_cors_origins(self) -> List[str]:
        """Build CORS origins from list + optional CSV + primary frontend URL."""
        origins: List[str] = []

        def add_origin(value: str) -> None:
            origin = (value or "").strip()
            if origin and origin not in origins:
                origins.append(origin)

        for origin in self.allowed_origins or []:
            add_origin(origin)

        for origin in (self.allowed_origins_csv or "").split(","):
            add_origin(origin)

        add_origin(self.frontend_url)
        return origins or ["http://localhost:5173"]

settings = Settings()
