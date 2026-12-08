import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.config import settings

from app.models.event import SecurityEvent
from app.models.incident import Incident
from app.agents.network_agent import NetworkMonitoringAgent
from app.agents.auth_agent import AuthenticationAgent
from app.agents.endpoint_agent import EndpointAgent
from app.agents.malicious_behaviour_agent import MaliciousBehaviourAgent
from app.agents.anomaly_detection_agent import AnomalyDetectionAgent
from app.agents.threat_intel_agent import ThreatIntelligenceAgent
from app.agents.correlation_agent import CorrelationAgent
from app.agents.attack_path_agent import AttackPathAgent
from app.agents.investigation_agent import InvestigationAgent
from app.agents.response_agent import ResponseAgent
from app.models.agent import AgentFinding
from app.services.time_utils import utc_isoformat

AGENT_REGISTRY = {
    "Network Monitoring Agent": NetworkMonitoringAgent,
    "Authentication Agent": AuthenticationAgent,
    "Endpoint Agent": EndpointAgent,
    "Malicious Behaviour Agent": MaliciousBehaviourAgent,
    "Anomaly Detection Agent": AnomalyDetectionAgent,
    "Threat Intelligence Agent": ThreatIntelligenceAgent,
    "Correlation Agent": CorrelationAgent,
    "Attack-Path Analysis Agent": AttackPathAgent,
    "Investigation Agent": InvestigationAgent,
    "Response Agent": ResponseAgent,
}

class MultiAgentSOCEngine:
    def __init__(self, db: Session):
        self.db = db

    def run_pipeline(
        self,
        events: Optional[List[SecurityEvent]] = None,
        incident_id: Optional[str] = None,
        agent_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Coordinates execution of the multi-agent SOC pipeline.
        Passes shared context, runs agents in dependency sequence, records telemetries.
        """
        from app.services.broadcaster import broadcaster

        batch_id = f"BATCH-{uuid.uuid4().hex[:8].upper()}"
        
        # Load events if not directly provided
        if events is None:
            if incident_id:
                # Load events for incident
                inc = self.db.query(Incident).filter(Incident.incident_id == incident_id).first()
                if inc:
                    from app.models.incident import IncidentEvent
                    event_rels = self.db.query(IncidentEvent).filter(IncidentEvent.incident_id == incident_id).all()
                    event_ids = [r.event_id for r in event_rels]
                    events = self.db.query(SecurityEvent).filter(SecurityEvent.event_id.in_(event_ids)).all()
                else:
                    events = []
            else:
                # Load latest 100 unprocessed or recent events
                events = self.db.query(SecurityEvent).order_by(SecurityEvent.timestamp.desc()).limit(100).all()

        # If downstream agent selected without explicit incident_id, resolve latest incident
        target_incident_id = incident_id
        if not target_incident_id and agent_filter in ["Attack-Path Analysis Agent", "Investigation Agent", "Response Agent"]:
            latest_inc = self.db.query(Incident).order_by(Incident.created_at.desc()).first()
            if latest_inc:
                target_incident_id = latest_inc.incident_id

        shared_context = {
            "batch_id": batch_id,
            "incident_id": target_incident_id,
            "events": events or [],
            "summary": f"Pipeline execution over {len(events or [])} events (Incident: {target_incident_id or 'General'})"
        }

        agent_results = []

        if agent_filter and agent_filter in AGENT_REGISTRY:
            AgentClass = AGENT_REGISTRY[agent_filter]
            agent_instance = AgentClass(self.db)
            broadcaster.publish_sync("AGENT_STATUS_CHANGED", {
                "name": agent_instance.name,
                "status": "RUNNING"
            })
            res = agent_instance.execute(shared_context)
            agent_results.append(res)
            broadcaster.publish_sync("AGENT_STATUS_CHANGED", {
                "name": agent_instance.name,
                "status": res["status"],
                "duration_ms": res.get("duration_ms", 0),
                "findings_count": len(res.get("findings", []))
            })
        elif incident_id:
            # Investigating an established incident
            downstream_agents = [
                AttackPathAgent,
                InvestigationAgent,
                ResponseAgent
            ]
            for AgentClass in downstream_agents:
                agent_instance = AgentClass(self.db)
                broadcaster.publish_sync("AGENT_STATUS_CHANGED", {
                    "name": agent_instance.name,
                    "status": "RUNNING",
                    "incident_id": incident_id
                })
                res = agent_instance.execute(shared_context)
                agent_results.append(res)
                broadcaster.publish_sync("AGENT_STATUS_CHANGED", {
                    "name": agent_instance.name,
                    "status": res["status"],
                    "duration_ms": res.get("duration_ms", 0),
                    "findings_count": len(res.get("findings", []))
                })

            inc = self.db.query(Incident).filter(Incident.incident_id == incident_id).first()
            if inc:
                from app.services.risk_service import calculate_incident_risk
                calculate_incident_risk(self.db, inc)
        else:
            # Full canonical sequence: Specialized detection agents first
            detection_agents = [
                NetworkMonitoringAgent,
                AuthenticationAgent,
                EndpointAgent,
                MaliciousBehaviourAgent,
                AnomalyDetectionAgent,
                ThreatIntelligenceAgent
            ]
            for AgentClass in detection_agents:
                agent_instance = AgentClass(self.db)
                broadcaster.publish_sync("AGENT_STATUS_CHANGED", {
                    "name": agent_instance.name,
                    "status": "RUNNING"
                })
                res = agent_instance.execute(shared_context)
                agent_results.append(res)
                broadcaster.publish_sync("AGENT_STATUS_CHANGED", {
                    "name": agent_instance.name,
                    "status": res["status"],
                    "duration_ms": res.get("duration_ms", 0),
                    "findings_count": len(res.get("findings", []))
                })

            # Correlation Agent evaluates persisted findings
            corr_agent = CorrelationAgent(self.db)
            broadcaster.publish_sync("AGENT_STATUS_CHANGED", {
                "name": corr_agent.name,
                "status": "RUNNING"
            })
            corr_res = corr_agent.execute(shared_context)
            agent_results.append(corr_res)
            broadcaster.publish_sync("AGENT_STATUS_CHANGED", {
                "name": corr_agent.name,
                "status": corr_res["status"],
                "duration_ms": corr_res.get("duration_ms", 0),
                "findings_count": len(corr_res.get("findings", []))
            })

            # Downstream execution only for established / updated incidents
            created_inc_ids = corr_res.get("data", {}).get("incidents_created", [])
            updated_inc_ids = corr_res.get("data", {}).get("incidents_updated", [])
            incident_ids = list(set(created_inc_ids + updated_inc_ids))
            
            # Explicit incident requested by caller if applicable
            if incident_id and incident_id not in incident_ids:
                incident_ids.append(incident_id)

            for inc_id in incident_ids:
                inc_context = dict(shared_context)
                inc_context["incident_id"] = inc_id

                for AgentCls in [AttackPathAgent, InvestigationAgent, ResponseAgent]:
                    down_agent = AgentCls(self.db)
                    broadcaster.publish_sync("AGENT_STATUS_CHANGED", {
                        "name": down_agent.name,
                        "status": "RUNNING",
                        "incident_id": inc_id
                    })
                    res = down_agent.execute(inc_context)
                    agent_results.append(res)
                    broadcaster.publish_sync("AGENT_STATUS_CHANGED", {
                        "name": down_agent.name,
                        "status": res["status"],
                        "duration_ms": res.get("duration_ms", 0),
                        "findings_count": len(res.get("findings", []))
                    })

                inc = self.db.query(Incident).filter(Incident.incident_id == inc_id).first()
                if inc:
                    from app.services.risk_service import calculate_incident_risk
                    calculate_incident_risk(self.db, inc)

        # Collect and broadcast all newly generated findings across all executed agents
        new_fids = []
        for res in agent_results:
            new_fids.extend(res.get("findings", []))
        if new_fids:
            new_f_objs = self.db.query(AgentFinding).filter(AgentFinding.finding_id.in_(new_fids)).all()
            for af in new_f_objs:
                broadcaster.publish_sync("AGENT_FINDING_RECORDED", {
                    "id": af.id,
                    "finding_id": af.finding_id,
                    "agent_name": af.agent_name,
                    "title": af.title,
                    "severity": af.severity,
                    "confidence": af.confidence,
                    "description": af.description,
                    "incident_id": af.incident_id,
                    "created_at": utc_isoformat(af.created_at)
                })

        return {
            "batch_id": batch_id,
            "events_evaluated": len(events or []),
            "agents_executed": len(agent_results),
            "pipeline_status": "COMPLETED",
            "results": agent_results
        }

    def dispatch_event_driven_pipeline(
        self,
        event: SecurityEvent,
        findings: Optional[List[Any]] = None
    ) -> Dict[str, Any]:
        """
        Event-driven multi-agent execution: Coordinates specialized domain agents,
        anomaly models, threat intelligence, composite behavior, and downstream RCA/SOAR.
        Enforces strict per-event routing:
        - No attack = no fabricated detection.
        - No relevant event = no unnecessary agent execution.
        - Relevant attack = corresponding agent activates.
        - Uninvolved agents remain strictly IDLE.
        """
        from app.services.broadcaster import broadcaster
        from app.services.threat_intel_service import lookup_indicator
        from app.agents.correlation_agent import SPECIALIZED_DETECTION_AGENTS
        from datetime import timedelta
        from sqlalchemy import or_
        from app.services.time_utils import ensure_utc

        batch_id = f"EVT-TRIGGER-{uuid.uuid4().hex[:6].upper()}"
        agent_results = []

        NETWORK_TYPES = {"network_connection", "network_traffic", "network"}
        ENDPOINT_TYPES = {"process_execution", "file_access", "privilege_escalation"}

        # Load recent events within the correlation window using only non-empty entity filters
        # (prevents SQL `col IS NULL` cross-contamination across unrelated attacks)
        window_seconds = getattr(settings, "CORRELATION_WINDOW_SECONDS", 900)
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=window_seconds)
        entity_filters = []
        if event.source_ip:
            entity_filters.append(SecurityEvent.source_ip == event.source_ip)
        if event.username:
            entity_filters.append(SecurityEvent.username == event.username)
        if event.host:
            entity_filters.append(SecurityEvent.host == event.host)
        if event.event_type in NETWORK_TYPES and event.destination_ip:
            entity_filters.append(SecurityEvent.destination_ip == event.destination_ip)

        if entity_filters:
            candidate_events = (
                self.db.query(SecurityEvent)
                .filter(or_(*entity_filters), SecurityEvent.timestamp >= cutoff)
                .order_by(SecurityEvent.timestamp.desc())
                .limit(50)
                .all()
            )
        else:
            candidate_events = [event]

        # Scope recent_events strictly to the same attack/session context so unrelated
        # attacks hitting the same host (e.g. portscan vs brute_force vs ransomware) never mix.
        recent_events: List[SecurityEvent] = []
        seen_ids = set()
        for ce in [event] + candidate_events:
            if ce.event_id in seen_ids:
                continue
            if ce.event_id == event.event_id:
                recent_events.append(ce)
                seen_ids.add(ce.event_id)
                continue

            same_src = bool(event.source_ip and ce.source_ip == event.source_ip)
            diff_src = bool(event.source_ip and ce.source_ip and ce.source_ip != event.source_ip)
            same_user = bool(event.username and ce.username == event.username)
            same_dst_net = bool(
                event.event_type in NETWORK_TYPES
                and ce.event_type in NETWORK_TYPES
                and event.destination_ip
                and ce.destination_ip == event.destination_ip
            )
            both_local_endpoint = bool(
                event.event_type in ENDPOINT_TYPES
                and ce.event_type in ENDPOINT_TYPES
                and not event.source_ip
                and not ce.source_ip
                and event.host
                and ce.host == event.host
            )
            local_post_auth_chain = bool(
                (not event.source_ip and event.event_type in ENDPOINT_TYPES and ce.event_type == "authentication" and (ce.file_action or "").upper() != "FAILED")
                or (event.event_type == "authentication" and (event.file_action or "").upper() != "FAILED" and not ce.source_ip and ce.event_type in ENDPOINT_TYPES)
            ) and bool(same_user or (event.host and ce.host == event.host))
            net_to_local_exfil = bool(
                (event.event_type in NETWORK_TYPES and ce.event_type in ENDPOINT_TYPES and same_user)
                or (event.event_type in ENDPOINT_TYPES and ce.event_type in NETWORK_TYPES and same_user)
            )

            if diff_src and not same_dst_net and not same_user:
                continue

            if same_src or same_dst_net or both_local_endpoint or local_post_auth_chain or net_to_local_exfil:
                recent_events.append(ce)
                seen_ids.add(ce.event_id)
            elif same_user and not (not event.source_ip and ce.event_type == "authentication" and (ce.file_action or "").upper() == "FAILED"):
                recent_events.append(ce)
                seen_ids.add(ce.event_id)
            elif event.event_type == ce.event_type and event.host and ce.host == event.host and not diff_src and not (event.source_ip or ce.source_ip):
                recent_events.append(ce)
                seen_ids.add(ce.event_id)

        shared_context = {
            "batch_id": batch_id,
            "events": recent_events or [event],
            "primary_event": event,
            "findings": findings or [],
            "summary": f"Selective real-time pipeline triggered by event {event.event_id} ({event.event_type})"
        }

        # 1. Determine Specialized Detection Agents to run strictly based on incoming event domain
        domain_agents = []
        
        # Authentication Agent: ONLY for authentication events
        if event.event_type == "authentication":
            domain_agents.append(AuthenticationAgent)

        # Network Monitoring Agent: ONLY for network connections / network traffic
        if event.event_type in NETWORK_TYPES:
            domain_agents.append(NetworkMonitoringAgent)

        # Endpoint Agent: ONLY for host/process/privilege/file events
        if event.event_type in ENDPOINT_TYPES:
            domain_agents.append(EndpointAgent)

        # Threat Intelligence Agent: runs when event IPs match known indicators or require CTI enrichment
        has_ti_hit = False
        for ip in [event.source_ip, event.destination_ip]:
            if ip and ip not in ["127.0.0.1", "localhost", "0.0.0.0"]:
                ti_lookup = lookup_indicator(self.db, ip)
                if ti_lookup and ti_lookup.found and ti_lookup.risk_level in ["MALICIOUS", "SUSPICIOUS"]:
                    has_ti_hit = True
                    break
        if has_ti_hit:
            domain_agents.append(ThreatIntelligenceAgent)

        # Anomaly Detection Agent: evaluate ML deviation when flagged by detection rules or high-risk outlier
        has_anom_signal = (
            any(getattr(f, "detection_method", "") == "ANOMALY_DETECTION" for f in (findings or [])) or
            (event.severity in ["HIGH", "CRITICAL"] and getattr(event, "raw_payload", None) and any(k in event.raw_payload.lower() for k in ["anomaly", "outlier", "exfiltration", "beacon", "burst"]))
        )
        if has_anom_signal:
            domain_agents.append(AnomalyDetectionAgent)

        # Malicious Behaviour Agent: evaluate behavioral chains across multiple event types for the same attack context
        entity_event_types = {e.event_type for e in (recent_events or [event])}
        has_ransomware_chain_signals = (
            "process_execution" in entity_event_types
            and "file_access" in entity_event_types
            and any(
                (e.file_action or "").upper() in ["ENCRYPT", "INHIBIT_SYSTEM_RECOVERY"]
                or any(k in (e.command_line or "").lower() for k in ["openssl enc", "vssadmin", "vgremove", "ransom"])
                for e in (recent_events or [event])
            )
        )
        is_multi_stage = (
            len(entity_event_types) >= 2 and (
                ("authentication" in entity_event_types and "privilege_escalation" in entity_event_types) or
                ("network_connection" in entity_event_types and "authentication" in entity_event_types) or
                ("network_connection" in entity_event_types and "process_execution" in entity_event_types) or
                ("privilege_escalation" in entity_event_types and "file_access" in entity_event_types) or
                has_ransomware_chain_signals
            )
        )
        if is_multi_stage and event.severity in ["MEDIUM", "HIGH", "CRITICAL"]:
            domain_agents.append(MaliciousBehaviourAgent)

        # Execute selected specialized detection agents (deduplicated), each with appropriately scoped events
        for AgentCls in list(dict.fromkeys(domain_agents)):
            agent = AgentCls(self.db)
            agent_context = dict(shared_context)
            if AgentCls in (ThreatIntelligenceAgent, AnomalyDetectionAgent):
                agent_context["events"] = [event]
            broadcaster.publish_sync("AGENT_STATUS_CHANGED", {
                "name": agent.name,
                "status": "DETECTING",
                "event_id": event.event_id
            })
            res = agent.execute(agent_context)
            agent_results.append(res)
            broadcaster.publish_sync("AGENT_STATUS_CHANGED", {
                "name": agent.name,
                "status": res["status"],
                "duration_ms": res.get("duration_ms", 0),
                "findings_count": len(res.get("findings", []))
            })

        # 2. Correlation Agent evaluates persisted findings within the window
        # Only invoke correlation if domain agents produced findings OR there are active un-correlated findings
        new_domain_findings = []
        for r in agent_results:
            new_domain_findings.extend(r.get("findings", []))

        should_correlate = bool(new_domain_findings or findings)
        if not should_correlate:
            cutoff = datetime.now(timezone.utc) - timedelta(seconds=getattr(settings, "CORRELATION_WINDOW_SECONDS", 900))
            uncorrelated_count = self.db.query(AgentFinding).filter(
                AgentFinding.agent_name.in_(SPECIALIZED_DETECTION_AGENTS),
                AgentFinding.incident_id == None,
                AgentFinding.created_at >= cutoff
            ).count()
            should_correlate = (uncorrelated_count >= 2)

        created_inc_ids = []
        updated_inc_ids = []

        if should_correlate:
            corr_agent = CorrelationAgent(self.db)
            corr_context = dict(shared_context)
            corr_context["window_seconds"] = getattr(settings, "CORRELATION_WINDOW_SECONDS", 900)
            broadcaster.publish_sync("AGENT_STATUS_CHANGED", {
                "name": corr_agent.name,
                "status": "RUNNING",
                "event_id": event.event_id
            })
            corr_res = corr_agent.execute(corr_context)
            agent_results.append(corr_res)
            broadcaster.publish_sync("AGENT_STATUS_CHANGED", {
                "name": corr_agent.name,
                "status": corr_res["status"],
                "duration_ms": corr_res.get("duration_ms", 0),
                "findings_count": len(corr_res.get("findings", []))
            })

            created_inc_ids = corr_res.get("data", {}).get("incidents_created", [])
            updated_inc_ids = corr_res.get("data", {}).get("incidents_updated", [])

        incident_ids = list(set(created_inc_ids + updated_inc_ids))

        # 3. Downstream execution strictly for genuinely established or updated incidents
        for inc_id in incident_ids:
            downstream_context = dict(shared_context)
            downstream_context["incident_id"] = inc_id

            for AgentCls in [AttackPathAgent, InvestigationAgent, ResponseAgent]:
                agent = AgentCls(self.db)
                broadcaster.publish_sync("AGENT_STATUS_CHANGED", {
                    "name": agent.name,
                    "status": "RUNNING",
                    "incident_id": inc_id
                })
                res = agent.execute(downstream_context)
                agent_results.append(res)
                broadcaster.publish_sync("AGENT_STATUS_CHANGED", {
                    "name": agent.name,
                    "status": res["status"],
                    "duration_ms": res.get("duration_ms", 0),
                    "findings_count": len(res.get("findings", []))
                })

            # Recalculate calibrated multi-factor risk score
            inc = self.db.query(Incident).filter(Incident.incident_id == inc_id).first()
            if inc:
                from app.services.risk_service import calculate_incident_risk
                calculate_incident_risk(self.db, inc)

                # Optional LLM Threat Reasoning Layer
                try:
                    from app.services.llm_service import analyze_threat_findings
                    llm_verdict = analyze_threat_findings(
                        self.db,
                        findings=findings or [],
                        event=event,
                        incident=inc
                    )
                    if llm_verdict.get("response_status") == "AUTONOMOUSLY_CONTAINED":
                        inc.response_status = "AUTONOMOUSLY_CONTAINED"
                        inc.status = "CONTAINED"
                    self.db.commit()
                except Exception as llm_err:
                    pass

                event_topic = "INCIDENT_CREATED" if inc_id in created_inc_ids else "INCIDENT_UPDATED"
                broadcaster.publish_sync(event_topic, {
                    "incident_id": inc.incident_id,
                    "title": inc.title,
                    "severity": inc.severity,
                    "risk_score": inc.risk_score,
                    "status": inc.status,
                    "event_count": inc.event_count,
                    "finding_count": getattr(inc, "finding_count", 0),
                    "participating_agents": getattr(inc, "participating_agents", [])
                })

        # 4. Collect and broadcast ALL newly generated findings across ALL executed agents
        all_new_finding_ids = []
        for res in agent_results:
            fids = res.get("findings", [])
            if fids:
                all_new_finding_ids.extend(fids)

        if all_new_finding_ids:
            new_f_objs = self.db.query(AgentFinding).filter(AgentFinding.finding_id.in_(all_new_finding_ids)).all()
            for af in new_f_objs:
                broadcaster.publish_sync("AGENT_FINDING_RECORDED", {
                    "id": af.id,
                    "finding_id": af.finding_id,
                    "agent_name": af.agent_name,
                    "title": af.title,
                    "severity": af.severity,
                    "confidence": af.confidence,
                    "description": af.description,
                    "incident_id": af.incident_id,
                    "created_at": utc_isoformat(af.created_at)
                })

        return {
            "batch_id": batch_id,
            "agents_executed": len(agent_results),
            "results": agent_results
        }
