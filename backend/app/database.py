from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import settings

# Create database engine
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if "sqlite" in settings.database_url else {}
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for all models
Base = declarative_base()

def get_db():
    """Dependency injection for database sessions"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)

    # Minimal SQLite migration support for newly added columns.
    if "sqlite" in settings.database_url:
        with engine.begin() as conn:
            user_columns = {
                row[1] for row in conn.execute(text("PRAGMA table_info(users)")).fetchall()
            }
            if "agent_name" not in user_columns:
                conn.execute(text("ALTER TABLE users ADD COLUMN agent_name VARCHAR"))
            if "agent_title" not in user_columns:
                conn.execute(text("ALTER TABLE users ADD COLUMN agent_title VARCHAR"))
            if "agent_company" not in user_columns:
                conn.execute(text("ALTER TABLE users ADD COLUMN agent_company VARCHAR"))
            if "agent_phone" not in user_columns:
                conn.execute(text("ALTER TABLE users ADD COLUMN agent_phone VARCHAR"))
            if "agent_email" not in user_columns:
                conn.execute(text("ALTER TABLE users ADD COLUMN agent_email VARCHAR"))
            if "agent_signature" not in user_columns:
                conn.execute(text("ALTER TABLE users ADD COLUMN agent_signature TEXT"))

            settings_columns = {
                row[1] for row in conn.execute(text("PRAGMA table_info(settings)")).fetchall()
            }
            if settings_columns:
                if "email_sync_frequency" not in settings_columns:
                    conn.execute(text("ALTER TABLE settings ADD COLUMN email_sync_frequency VARCHAR DEFAULT 'hourly'"))
                if "email_auto_sync" not in settings_columns:
                    conn.execute(text("ALTER TABLE settings ADD COLUMN email_auto_sync BOOLEAN DEFAULT 1"))
                if "llm_reply_tone" not in settings_columns:
                    conn.execute(text("ALTER TABLE settings ADD COLUMN llm_reply_tone VARCHAR DEFAULT 'professional'"))
                if "llm_max_response_length" not in settings_columns:
                    conn.execute(text("ALTER TABLE settings ADD COLUMN llm_max_response_length INTEGER DEFAULT 500"))
                if "llm_prompt_template" not in settings_columns:
                    conn.execute(text("ALTER TABLE settings ADD COLUMN llm_prompt_template TEXT"))
                if "debug_mode" not in settings_columns:
                    conn.execute(text("ALTER TABLE settings ADD COLUMN debug_mode BOOLEAN DEFAULT 0"))
                if "smartsheet_sheet_id" not in settings_columns:
                    conn.execute(text("ALTER TABLE settings ADD COLUMN smartsheet_sheet_id VARCHAR"))
                if "smartsheet_sync_frequency" not in settings_columns:
                    conn.execute(text("ALTER TABLE settings ADD COLUMN smartsheet_sync_frequency VARCHAR DEFAULT 'daily'"))
                if "smartsheet_auto_sync_contacts" not in settings_columns:
                    conn.execute(text("ALTER TABLE settings ADD COLUMN smartsheet_auto_sync_contacts BOOLEAN DEFAULT 1"))

            columns = {
                row[1] for row in conn.execute(text("PRAGMA table_info(emails)")).fetchall()
            }
            if "reply_sent" not in columns:
                conn.execute(text("ALTER TABLE emails ADD COLUMN reply_sent BOOLEAN DEFAULT 0"))
            if "replied_at" not in columns:
                conn.execute(text("ALTER TABLE emails ADD COLUMN replied_at DATETIME"))
            if "last_reply_content" not in columns:
                conn.execute(text("ALTER TABLE emails ADD COLUMN last_reply_content TEXT"))
