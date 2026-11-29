from fastapi import APIRouter, Depends, Query, HTTPException, Body
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.models.audit import AuditLog
from app.services.time_utils import utc_isoformat
from app.models.response import ResponseAction, VerificationResult
from app.models.user import User
from app.schemas.response import ResponseActionResponse, VerificationResultResponse
from app.services.auth_service import get_current_user
from app.services.audit_service import log_audit_entry
from app.services.broadcaster import broadcaster
from app.services.response_service import (
    approve_response_action,
    decide_response_action,
    execute_response_action,
    simulate_response_action,
)
from app.services.verification_service import create_and_run_verification

router = APIRouter(prefix="/responses", tags=["Responses"])

ACTIVE_BLOCK_STATUSES = ("APPROVED", "EXECUTED", "PENDING_VERIFICATION", "VERIFIED")


def _require_soc_admin(user: User, db: Session, action_id: str, operation: str) -> None:
    if user.role != "SOC Admin":
        log_audit_entry(
            db,
            actor=user.username,
            action=f"{operation}_DENIED",
            target_type="RESPONSE_ACTION",
            target_id=action_id,
            details={"role": user.role},
            status="FAILED",
        )
        raise HTTPException(status_code=403, detail="SOC Admin role is required for this operation")


@router.get("", response_model=List[ResponseActionResponse])
def list_responses(
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(ResponseAction)
    if status:
        query = query.filter(ResponseAction.status == status.upper())
    actions = query.order_by(ResponseAction.created_at.desc()).limit(limit).all()
    return [ResponseActionResponse.model_validate(a) for a in actions]

@router.get("/verifications", response_model=List[VerificationResultResponse])
def list_verifications(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    results = db.query(VerificationResult).order_by(VerificationResult.verified_at.desc()).limit(limit).all()
    return [VerificationResultResponse.model_validate(v) for v in results]


@router.get("/blocked-ips")
def list_blocked_ips(db: Session = Depends(get_db)):
    rows = db.query(ResponseAction).filter(
        ResponseAction.action_type == "BLOCK_IP",
        ResponseAction.status.in_(ACTIVE_BLOCK_STATUSES),
    ).all()
    ips = sorted({row.target_value for row in rows if row.target_value})
    return {"blocked_ips": ips}


@router.post("/reset-blocks")
def reset_all_ip_blocks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_soc_admin(current_user, db, "ALL_BLOCKS", "RESET_IP_BLOCKS")
    rows = db.query(ResponseAction).filter(
        ResponseAction.action_type == "BLOCK_IP",
        ResponseAction.status.in_(ACTIVE_BLOCK_STATUSES),
    ).all()
    unblocked = sorted({row.target_value for row in rows if row.target_value})
    for row in rows:
        row.status = "ROLLED_BACK"
    db.commit()
    log_audit_entry(
        db,
        actor=current_user.username,
        action="RESET_IP_BLOCKS",
        target_type="RESPONSE_ACTION",
        target_id="ALL_BLOCKS",
        details={"reset_count": len(rows), "unblocked_ips": unblocked},
    )
    broadcaster.publish_sync("RESPONSE_BLOCKS_RESET", {"unblocked_ips": unblocked, "reset_count": len(rows)})
    return {"reset_count": len(rows), "unblocked_ips": unblocked}

@router.get("/{action_id}", response_model=ResponseActionResponse)
def get_response(
    action_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    action = db.query(ResponseAction).filter(ResponseAction.action_id == action_id).first()
    if not action:
        raise HTTPException(status_code=404, detail="Response action not found")
    return ResponseActionResponse.model_validate(action)

@router.get("/{action_id}/history")
def response_history(action_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not db.query(ResponseAction).filter_by(action_id=action_id).first():
        raise HTTPException(404, "Response action not found")
    rows = db.query(AuditLog).filter_by(target_type="RESPONSE_ACTION", target_id=action_id).order_by(
        AuditLog.timestamp.desc(), AuditLog.id.desc()).limit(100).all()
    return [{"id": row.id, "actor": row.actor, "action": row.action, "status": row.status,
             "timestamp": utc_isoformat(row.timestamp), "reason": (row.details or {}).get("reason")}
            for row in rows]


@router.post("/{action_id}/approve", response_model=ResponseActionResponse)
def approve_action(
    action_id: str,
    reason: str = Body("", embed=True, max_length=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_soc_admin(current_user, db, action_id, "APPROVE_RESPONSE_ACTION")
    action = approve_response_action(db, action_id, current_user.username, reason)
    return ResponseActionResponse.model_validate(action)


@router.post("/{action_id}/simulate", response_model=ResponseActionResponse)
def simulate_action(
    action_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    action = simulate_response_action(db, action_id, current_user.username)
    return ResponseActionResponse.model_validate(action)


@router.post("/{action_id}/execute", response_model=ResponseActionResponse)
def execute_action(
    action_id: str,
    dry_run: bool = Body(True, embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not dry_run:
        _require_soc_admin(current_user, db, action_id, "EXECUTE_RESPONSE_ACTION")
    action = execute_response_action(db, action_id, current_user.username, dry_run)
    return ResponseActionResponse.model_validate(action)


@router.post("/{action_id}/verify", response_model=VerificationResultResponse)
def verify_action(
    action_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    action = db.query(ResponseAction).filter(ResponseAction.action_id == action_id).first()
    if not action:
        raise HTTPException(status_code=404, detail="Response action not found")
    _require_soc_admin(current_user, db, action_id, "VERIFY_RESPONSE_ACTION")
    if action.status not in {"EXECUTED", "PENDING_VERIFICATION", "SIMULATED"} and not (
        action.status == "APPROVED" and (action.execution_result or {}).get("is_simulation") is True
    ):
        raise HTTPException(
            status_code=409,
            detail=f"Cannot verify response action currently in '{action.status}' state",
        )

    result = create_and_run_verification(db, action.action_id, action.incident_id)
    return VerificationResultResponse.model_validate(result)


@router.post("/{action_id}/allow", response_model=ResponseActionResponse)
def allow_action(
    action_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Compatibility alias for approval."""
    _require_soc_admin(current_user, db, action_id, "ALLOW_RESPONSE_ACTION")
    return ResponseActionResponse.model_validate(approve_response_action(db, action_id, current_user.username))


@router.post("/{action_id}/deny", response_model=ResponseActionResponse)
def deny_action(
    action_id: str,
    reason: str = Body("", embed=True, max_length=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_soc_admin(current_user, db, action_id, "DENY_RESPONSE_ACTION")
    return ResponseActionResponse.model_validate(decide_response_action(db, action_id, current_user.username, False, reason))


@router.post("/{action_id}/rollback", response_model=ResponseActionResponse)
def rollback_action(
    action_id: str,
    reason: str = Body("", embed=True, max_length=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_soc_admin(current_user, db, action_id, "ROLLBACK_RESPONSE_ACTION")
    action = db.query(ResponseAction).filter(ResponseAction.action_id == action_id).first()
    if not action:
        raise HTTPException(status_code=404, detail="Response action not found")
    action.status = "ROLLED_BACK"
    # If unblocking an IP, also roll back any other active BLOCK_IP actions for the same IP
    if action.action_type == "BLOCK_IP" and action.target_value:
        siblings = db.query(ResponseAction).filter(
            ResponseAction.action_type == "BLOCK_IP",
            ResponseAction.target_value == action.target_value,
            ResponseAction.status.in_(ACTIVE_BLOCK_STATUSES),
        ).all()
        for sib in siblings:
            sib.status = "ROLLED_BACK"
    db.commit()
    db.refresh(action)
    log_audit_entry(
        db,
        actor=current_user.username,
        action="ROLLBACK_RESPONSE_ACTION",
        target_type="RESPONSE_ACTION",
        target_id=action_id,
        details={"target": action.target_value, "reason": reason or "Block reset by SOC Admin"},
    )
    return ResponseActionResponse.model_validate(action)
