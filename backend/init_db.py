#!/usr/bin/env python3
"""
Initialize the SQLite database with all required tables
"""
from app.database import Base, engine
from app.models import User, Email, EmailDraft, Settings, ActivityLog

print("🗄️  Creating database tables...")

# Create all tables based on models
Base.metadata.create_all(bind=engine)

print("✅ Database initialized successfully!")
print("📊 Created tables:")
print("   - users")
print("   - emails")
print("   - email_drafts")
print("   - settings")
print("   - activity_logs")
