import re

filepath = "backend/app/agents/orchestrator.py"

with open(filepath, "r", encoding="utf-8") as f:
    content = f.read()

# 1. In run_pipeline, remove fallback to latest_open incident
old_fallback = """            # If no new incident created in this batch, check if there is an active open incident to update
            if not incident_ids:
                latest_open = self.db.query(Incident).filter(
                    Incident.status.in_(["NEW", "INVESTIGATING", "CONTAINED"])
                ).order_by(Incident.last_seen.desc()).first()
                if latest_open:
                    incident_ids = [latest_open.incident_id]"""

new_fallback = """            # Explicit incident requested by caller if applicable
            if incident_id and incident_id not in incident_ids:
                incident_ids.append(incident_id)"""

if old_fallback in content:
    content = content.replace(old_fallback, new_fallback)
    print("Replaced run_pipeline incident fallback successfully.")
else:
    print("Warning: old_fallback not found in content!")

# 2. Replace dispatch_event_driven_pipeline
dispatch_start = content.find("    def dispatch_event_driven_pipeline(")
if dispatch_start != -1:
    new_dispatch = '''    def dispatch_event_driven_pipeline(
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
        from app.services.time_utils import ensure_utc

        batch_id = f"EVT-TRIGGER-{uuid.uuid4().hex[:6].upper()}"
        agent_results = []
        
        # Load related recent events for entity multi-event context
        recent_events = self.db.query(SecurityEvent).filter(
            (SecurityEvent.source_ip == event.source_ip) |
            (SecurityEvent.username == event.username) |
            (SecurityEvent.host == event.host)
        ).order_by(SecurityEvent.timestamp.desc()).limit(25).all()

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
        if event.event_type in ["network_connection", "network_traffic", "network"]:
            domain_agents.append(NetworkMonitoringAgent)

        # Endpoint Agent: ONLY for host/process/privilege/file events
        if event.event_type in ["process_execution", "file_access", "privilege_escalation"]:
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

        # Malicious Behaviour Agent: evaluate behavioral chains across multiple event types for the same entity
        entity_event_types = {e.event_type for e in (recent_events or [event])}
        is_multi_stage = (
            len(entity_event_types) >= 2 and (
                ("authentication" in entity_event_types and "privilege_escalation" in entity_event_types) or
                ("network_connection" in entity_event_types and "authentication" in entity_event_types) or
                ("network_connection" in entity_event_types and "process_execution" in entity_event_types) or
                ("privilege_escalation" in entity_event_types and "file_access" in entity_event_types)
            )
        )
        if is_multi_stage and event.severity in ["MEDIUM", "HIGH", "CRITICAL"]:
            domain_agents.append(MaliciousBehaviourAgent)

        # Execute selected specialized detection agents (deduplicated)
        for AgentCls in list(dict.fromkeys(domain_agents)):
            agent = AgentCls(self.db)
            broadcaster.publish_sync("AGENT_STATUS_CHANGED", {
                "name": agent.name,
                "status": "DETECTING",
                "event_id": event.event_id
            })
            res = agent.execute(shared_context)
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
'''
    content = content[:dispatch_start] + new_dispatch
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print("Updated dispatch_event_driven_pipeline successfully.")
else:
    print("Error: dispatch_event_driven_pipeline not found in orchestrator.py!")
