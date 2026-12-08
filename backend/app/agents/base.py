import time
import uuid
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.agent import AgentExecution, AgentFinding
from app.services.time_utils import ensure_utc
from app.config import settings

class BaseAgent:
    name: str = "BaseAgent"
    role: str = "Security Operations Agent"
    description: str = "Base SOC autonomous agent"

    def __init__(self, db: Session):
        self.db = db
        self.run_id: str = f"RUN-{uuid.uuid4().hex[:8].upper()}"
        self.logs: List[Dict[str, Any]] = []
        self.findings: List[AgentFinding] = []

    def log(self, level: str, message: str, details: Optional[Dict[str, Any]] = None):
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": level.upper(),
            "message": message,
            "details": details or {}
        }
        self.logs.append(entry)

    def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Template method that executes the agent's core reasoning logic with full telemetry.
        """
        start_time = datetime.now(timezone.utc)
        start_perf = time.perf_counter()
        
        execution_record = AgentExecution(
            run_id=self.run_id,
            agent_name=self.name,
            status="RUNNING",
            start_time=start_time,
            input_summary=str(context.get("summary", "Standard batch evaluation context")),
            findings_count=0,
            execution_log=self.logs,
            error_message=None
        )
        self.db.add(execution_record)
        self.db.commit()

        try:
            self.log("INFO", f"Agent '{self.name}' started execution cycle")
            results = self.analyze(context)
            duration_ms = int((time.perf_counter() - start_perf) * 1000)
            
            execution_record.status = "COMPLETED"
            execution_record.end_time = datetime.now(timezone.utc)
            execution_record.duration_ms = duration_ms
            execution_record.findings_count = len(self.findings)
            execution_record.execution_log = self.logs
            self.db.commit()
            
            self.log("INFO", f"Agent '{self.name}' completed cycle in {duration_ms}ms with {len(self.findings)} findings")
            return {
                "run_id": self.run_id,
                "agent_name": self.name,
                "status": "COMPLETED",
                "duration_ms": duration_ms,
                "findings": [f.finding_id for f in self.findings],
                "data": results
            }
        except Exception as e:
            duration_ms = int((time.perf_counter() - start_perf) * 1000)
            self.log("ERROR", f"Agent '{self.name}' encountered error: {str(e)}")
            execution_record.status = "FAILED"
            execution_record.end_time = datetime.now(timezone.utc)
            execution_record.duration_ms = duration_ms
            execution_record.execution_log = self.logs
            execution_record.error_message = str(e)
            self.db.commit()
            
            return {
                "run_id": self.run_id,
                "agent_name": self.name,
                "status": "FAILED",
                "duration_ms": duration_ms,
                "error": str(e),
                "findings": [],
                "data": {}
            }

    def record_finding(
        self,
        title: str,
        severity: str,
        confidence: float,
        description: str,
        evidence: Dict[str, Any],
        recommendations: List[str],
        source_event_ids: Optional[List[str]] = None
    ) -> AgentFinding:
        fid = f"AFIND-{uuid.uuid4().hex[:8].upper()}"
        event_ids = list(source_event_ids or [])
        if not event_ids and isinstance(evidence, dict):
            if "event_ids" in evidence and isinstance(evidence["event_ids"], list):
                event_ids.extend([str(eid) for eid in evidence["event_ids"]])
            elif "event_id" in evidence and evidence["event_id"]:
                event_ids.append(str(evidence["event_id"]))

        # Normalize and deduplicate event references
        normalized_event_ids = sorted(list({str(eid).strip() for eid in event_ids if eid and str(eid).strip()}))
        if isinstance(evidence, dict) and "event_ids" in evidence:
            evidence["event_ids"] = normalized_event_ids

        # Check for incident association in evidence
        assoc_incident_id = None
        if isinstance(evidence, dict):
            assoc_incident_id = evidence.get("incident_id")
            if assoc_incident_id in ["unassigned", "None", ""]:
                assoc_incident_id = None

        # 1. Deduplication for downstream agents attached to an incident
        if assoc_incident_id:
            existing = self.db.query(AgentFinding).filter(
                AgentFinding.agent_name == self.name,
                AgentFinding.incident_id == assoc_incident_id
            ).first()
            if existing:
                existing.run_id = self.run_id
                existing.title = title
                existing.severity = severity.upper()
                existing.confidence = confidence
                existing.description = description
                existing.evidence = evidence
                existing.recommendations = recommendations
                existing.source_event_ids = sorted(list(set((existing.source_event_ids or []) + normalized_event_ids)))
                self.db.commit()
                self.findings.append(existing)
                self.log("INFO", f"Updated existing finding {existing.finding_id} for incident {assoc_incident_id}")
                return existing

        # 2. Deduplication for domain agents evaluating the same ongoing attack / source events
        window_seconds = getattr(settings, "CORRELATION_WINDOW_SECONDS", 900)
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=window_seconds)
        sev_rank = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "INFO": 0}

        def _merge_into(cand: AgentFinding) -> AgentFinding:
            cand.run_id = self.run_id
            if sev_rank.get(severity.upper(), 0) >= sev_rank.get((cand.severity or "INFO").upper(), 0):
                cand.severity = severity.upper()
                cand.title = title
            cand.confidence = max(float(cand.confidence or 0.0), float(confidence))
            cand.description = description
            merged_eids = sorted(list({str(x).strip() for x in ((cand.source_event_ids or []) + normalized_event_ids) if x and str(x).strip()}))
            cand.source_event_ids = merged_eids
            if isinstance(evidence, dict):
                merged_ev = dict(evidence)
                if "event_ids" in merged_ev:
                    merged_ev["event_ids"] = merged_eids
                cand.evidence = merged_ev
            cand.recommendations = recommendations
            if assoc_incident_id and not cand.incident_id:
                cand.incident_id = assoc_incident_id
            self.db.commit()
            self.findings.append(cand)
            self.log("INFO", f"Idempotent match: updated existing finding {cand.finding_id}")
            return cand

        if normalized_event_ids:
            recent_same_agent = (
                self.db.query(AgentFinding)
                .filter(AgentFinding.agent_name == self.name)
                .order_by(AgentFinding.created_at.desc())
                .limit(50)
                .all()
            )
            ev_dict = evidence if isinstance(evidence, dict) else {}
            ev_ip = ev_dict.get("source_ip") or ev_dict.get("indicator") or ev_dict.get("destination_ip")
            ev_host = ev_dict.get("host")

            for cand in recent_same_agent:
                cand_eids = sorted(list({str(x).strip() for x in (cand.source_event_ids or []) if x}))
                if cand.title == title and cand_eids == normalized_event_ids:
                    return _merge_into(cand)

                # Within active correlation window, aggregate ongoing attack findings for the same target/title
                if cand.created_at and ensure_utc(cand.created_at) >= cutoff:
                    cand_ev = cand.evidence if isinstance(cand.evidence, dict) else {}
                    cand_ip = cand_ev.get("source_ip") or cand_ev.get("indicator") or cand_ev.get("destination_ip")
                    cand_host = cand_ev.get("host")

                    same_title_same_scope = (
                        cand.title == title
                        and (
                            (ev_ip and cand_ip == ev_ip)
                            or (ev_host and cand_host == ev_host)
                            or bool(set(cand_eids) & set(normalized_event_ids))
                        )
                    )
                    same_anomaly_scope = (
                        self.name == "Anomaly Detection Agent"
                        and cand.title.startswith("Statistical Behavioral Outlier Detected")
                        and title.startswith("Statistical Behavioral Outlier Detected")
                        and (ev_ip or ev_host)
                        and cand_ip == ev_ip
                        and cand_host == ev_host
                    )
                    if same_title_same_scope or same_anomaly_scope:
                        return _merge_into(cand)

        finding = AgentFinding(
            finding_id=fid,
            run_id=self.run_id,
            agent_name=self.name,
            incident_id=assoc_incident_id,
            title=title,
            severity=severity.upper(),
            confidence=confidence,
            description=description,
            evidence=evidence,
            source_event_ids=normalized_event_ids,
            recommendations=recommendations,
            created_at=datetime.now(timezone.utc)
        )
        self.db.add(finding)
        self.db.commit()
        self.findings.append(finding)
        self.log("INFO", f"Registered finding {fid}: {title} [{severity}]")
        return finding

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Subclasses override this to implement domain-specific agent reasoning."""
        raise NotImplementedError
