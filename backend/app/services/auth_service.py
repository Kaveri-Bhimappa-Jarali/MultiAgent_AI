import bcrypt
from hashlib import sha256
import hmac
import uuid
import jwt
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models.user import User, RevokedSession

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
    except Exception:
        return False

def get_password_hash(password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "jti": uuid.uuid4().hex})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def token_claims(token):
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM],
                          options={"require": ["exp", "jti", "sub"]})
    except jwt.PyJWTError as exc:
        raise HTTPException(401, "Session expired or invalid", headers={"WWW-Authenticate": "Bearer"}) from exc


def password_signature(user):
    return sha256(user.hashed_password.encode()).hexdigest()


def can_sign_in(user):
    return user.is_active and (
        not settings.SOC_DOCKER_LAB or user.username not in {"admin", "analyst"} or user.credential_managed
    )


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    payload = token_claims(token)
    user = db.query(User).filter(User.username == payload["sub"]).first()
    signature = payload.get("credential")
    if (user is None or not can_sign_in(user) or db.get(RevokedSession, payload["jti"]) is not None
            or (signature is not None and not hmac.compare_digest(signature, password_signature(user)))):
        raise HTTPException(401, "Session expired or invalid", headers={"WWW-Authenticate": "Bearer"})
    return user


def seed_default_users(db: Session):
    if settings.SOC_DOCKER_LAB:
        return
    for username, password, role, name in (
        ("admin", settings.DEFAULT_ADMIN_PASSWORD, "SOC Admin", "SOC Administrator"),
        ("analyst", settings.DEFAULT_ANALYST_PASSWORD, "SOC Analyst", "SOC Analyst"),
    ):
        if password and not db.query(User).filter(User.username == username).first():
            db.add(User(username=username, email=f"{username}@soc-enterprise.local",
                        hashed_password=get_password_hash(password), full_name=name,
                        role=role, is_active=True, credential_managed=True))
    db.commit()


def require_soc_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "SOC Admin":
        raise HTTPException(403, "SOC Admin role is required for this operation")
    return user
