from sqlalchemy import Column, Integer, String, Boolean, DateTime
from datetime import datetime, timezone
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=True)
    role = Column(String(50), default="SOC Analyst", nullable=False)  # "SOC Analyst", "Incident Responder", "SOC Admin"
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    last_login = Column(DateTime, nullable=True)
    credential_managed = Column(Boolean, default=False, server_default="0", nullable=False)


class RevokedSession(Base):
    __tablename__ = "revoked_sessions"

    token_id = Column(String(32), primary_key=True)
    expires_at = Column(DateTime, nullable=False, index=True)
