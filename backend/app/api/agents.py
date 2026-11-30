from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timezone

from app.database import get_db
from app.models.agent import AgentExecution, AgentFinding
from app.schemas.agent import AgentExecutionResponse, AgentFindingResponse, AgentStatusItem, AgentRunRequest
from app.agents.orchestrator import AGENT_REGISTRY, MultiAgentSOCEngine
from app.services.time_utils import ensure_utc

router = APIRouter(prefix="/agents", tags=["Agents"])

@router.get("/status", response_model=List[AgentStatusItem])
def get_agents_status(db: Session = Depends(get_db)):
    status_list = []
    now = datetime.now(timezone.utc)
    for name, AgentCls in AGENT_REGISTRY.items():
        last_exec = db.query(AgentExecution).filter(AgentExecution.agent_name == name).order_by(AgentExecution.start_time.desc()).first()
        total_findings = db.query(AgentFinding).filter(AgentFinding.agent_name == name).count()
        total_runs = db.query(AgentExecution).filter(AgentExecution.agent_name == name).count()

        computed_status = "IDLE"
        duration_ms = 0
        current_task = "Standby - awaiting relevant telemetry"
        last_error = None

        if last_exec:
            duration_ms = last_exec.duration_ms or 0
            current_task = last_exec.input_summary or "Execution cycle completed"
            last_error = last_exec.error_message

            exec_time = ensure_utc(last_exec.end_time or last_exec.start_time)
            age_seconds = (now - exec_time).total_seconds()

            if last_exec.status == "RUNNING":
                computed_status = "ACTIVE"
            elif last_exec.status == "FAILED":
                if age_seconds < 60:
                    computed_status = "ERROR"
                else:
                    computed_status = "IDLE"
            elif last_exec.status == "COMPLETED":
                if age_seconds < 45:
                    computed_status = "DETECTING" if (last_exec.findings_count and last_exec.findings_count > 0) else "COMPLETED"
                else:
                    computed_status = "IDLE"

        status_list.append(AgentStatusItem(
            name=name,
            role_description=AgentCls.description,
            status=computed_status,
            last_run_time=last_exec.start_time if last_exec else None,
            total_findings=total_findings,
            health="HEALTHY" if (not last_exec or last_exec.status != "FAILED") else "ERROR",
            events_processed=total_runs,
            current_task=current_task,
            duration_ms=duration_ms,
            last_error=last_error
        ))
    return status_list

@router.get("/runs", response_model=List[AgentExecutionResponse])
def get_agent_runs(limit: int = Query(30, ge=1, le=100), db: Session = Depends(get_db)):
    runs = db.query(AgentExecution).order_by(AgentExecution.start_time.desc()).limit(limit).all()
    return [AgentExecutionResponse.model_validate(r) for r in runs]

@router.get("/findings", response_model=List[AgentFindingResponse])
def get_agent_findings(
    uncorrelated: Optional[bool] = Query(None),
    agent_name: Optional[str] = Query(None),
    incident_id: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    query = db.query(AgentFinding)
    if uncorrelated is True:
        query = query.filter(AgentFinding.incident_id == None)
    elif uncorrelated is False:
        query = query.filter(AgentFinding.incident_id != None)
    if incident_id:
        query = query.filter(AgentFinding.incident_id == incident_id)
    if agent_name:
        query = query.filter(AgentFinding.agent_name == agent_name)
    findings = query.order_by(AgentFinding.created_at.desc()).limit(limit).all()
    return [AgentFindingResponse.model_validate(f) for f in findings]

@router.post("/run")
def trigger_agent_execution(req: AgentRunRequest, db: Session = Depends(get_db)):
    engine = MultiAgentSOCEngine(db)
    result = engine.run_pipeline(
        incident_id=req.incident_id,
        agent_filter=req.agent_name
    )
    return result
