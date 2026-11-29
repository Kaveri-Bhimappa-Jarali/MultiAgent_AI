from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import delete
from datetime import datetime, timezone
from app.database import get_db
from app.schemas.auth import LoginRequest, TokenResponse, UserResponse
from app.models.user import User, RevokedSession
from app.services.auth_service import verify_password, create_access_token, get_current_user, can_sign_in, password_signature, oauth2_scheme, token_claims
from app.services.audit_service import log_audit_entry

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/login", response_model=TokenResponse)
def login(creds: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == creds.username).first()
    if not user or not verify_password(creds.password, user.hashed_password):
        log_audit_entry(
            db,
            actor=creds.username,
            action="LOGIN_FAILED",
            target_type="USER",
            status="FAILED"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not can_sign_in(user):
        raise HTTPException(status_code=401, detail="Account unavailable. Ask the SOC operator to initialize or recover it.")

    user.last_login = datetime.now(timezone.utc)
    access_token = create_access_token(data={"sub": user.username, "role": user.role, "credential": password_signature(user)})
    log_audit_entry(
        db,
        actor=user.username,
        action="USER_LOGIN",
        target_type="USER",
        target_id=str(user.id),
        status="SUCCESS"
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user)
    )

@router.get("/me", response_model=UserResponse)
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)

@router.post("/logout")
def logout(token: str = Depends(oauth2_scheme), current_user: User = Depends(get_current_user),
           db: Session = Depends(get_db)):
    claims = token_claims(token)
    now = datetime.now(timezone.utc)
    db.execute(delete(RevokedSession).where(RevokedSession.expires_at <= now))
    db.merge(RevokedSession(token_id=claims["jti"], expires_at=datetime.fromtimestamp(claims["exp"], timezone.utc)))
    db.commit()
    log_audit_entry(
        db,
        actor=current_user.username,
        action="USER_LOGOUT",
        target_type="USER",
        target_id=str(current_user.id)
    )
    return {"message": "Logged out successfully"}
