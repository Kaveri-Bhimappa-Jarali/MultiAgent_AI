import re

with open("backend/app/agents/correlation_agent.py", "r", encoding="utf-8") as f:
    code = f.read()

# 1. Add settings import and dynamic window
if "from app.config import settings" not in code:
    code = code.replace(
        "from app.services.time_utils import ensure_utc",
        "from app.services.time_utils import ensure_utc\nfrom app.config import settings"
    )
code = re.sub(
    r"CORRELATION_WINDOW_SECONDS = \d+",
    'CORRELATION_WINDOW_SECONDS = getattr(settings, "CORRELATION_WINDOW_SECONDS", 900)',
    code
)

# 2. Add record_finding on incident update
update_audit_anchor = """                if new_finding_linked or new_events_introduced:
                    self.db.add(IncidentAudit(
                        incident_id=inc_id,
                        actor="Correlation Agent",
                        action="INCIDENT_UPDATED",
                        previous_state=target_incident.status,
                        new_state=target_incident.status,
                        timestamp=now
                    ))"""

update_finding_code = """                if new_finding_linked or new_events_introduced:
                    self.db.add(IncidentAudit(
                        incident_id=inc_id,
                        actor="Correlation Agent",
                        action="INCIDENT_UPDATED",
                        previous_state=target_incident.status,
                        new_state=target_incident.status,
                        timestamp=now
                    ))
                    # Record Correlation Agent Finding for newly correlated signals
                    self.record_finding(
                        title=f"Correlation Enrichment: New Signals for {inc_id}",
                        severity=target_incident.severity,
                        confidence=0.95,
                        description=(
                            f"Correlated new attack signals into ongoing incident {inc_id} ({pivot_entity}). "
                            f"Updated incident to {target_incident.event_count} events across "
                            f"{len(target_incident.participating_agents or [])} participating agents."
                        ),
                        evidence={
                            "incident_id": inc_id,
                            "pivot_entity": pivot_entity,
                            "contributing_agents": target_incident.participating_agents or [],
                            "participating_agents": target_incident.participating_agents or [],
                            "correlation_reasons": merged_reasons,
                            "event_ids": list(existing_incident_events)
                        },
                        recommendations=[
                            f"Evaluate escalating threat velocity on incident {inc_id}",
                            "Confirm automated containment and block enforcement status"
                        ],
                        source_event_ids=list(existing_incident_events)
                    )"""

if update_audit_anchor in code and "Correlation Enrichment: New Signals" not in code:
    code = code.replace(update_audit_anchor, update_finding_code)
    print("Added record_finding on incident update")

# 3. Add record_finding on new incident creation
create_incident_anchor = """                self.db.add(new_inc)
                self.db.commit()"""

create_finding_code = """                self.db.add(new_inc)
                self.db.commit()

                # Record Correlation Agent Finding for newly established incident
                self.record_finding(
                    title=f"Multi-Signal Incident Correlation: {inc_id}",
                    severity=max_sev,
                    confidence=conf_avg,
                    description=(
                        f"Correlated {len(findings_with_provenance)} distinct findings across "
                        f"{len(participating_agents)} specialized agent(s) ({', '.join(participating_agents)}) "
                        f"linked to entity '{pivot_entity}' into new incident {inc_id}."
                    ),
                    evidence={
                        "incident_id": inc_id,
                        "pivot_entity": pivot_entity,
                        "affected_hosts": sorted(list(cluster_hosts)),
                        "affected_ips": sorted(list(cluster_ips)),
                        "affected_users": sorted(list(cluster_users)),
                        "cluster_findings": list(cluster_fids),
                        "contributing_agents": participating_agents,
                        "participating_agents": participating_agents,
                        "correlation_reasons": correlation_reasons,
                        "event_ids": [e.event_id for e in unique_cluster_events]
                    },
                    recommendations=[
                        f"Review consolidated incident dossier for {pivot_entity}",
                        "Authorize recommended SOAR containment actions"
                    ],
                    source_event_ids=[e.event_id for e in unique_cluster_events]
                )"""

if create_incident_anchor in code and "Multi-Signal Incident Correlation:" not in code:
    code = code.replace(create_incident_anchor, create_finding_code)
    print("Added record_finding on incident creation")

with open("backend/app/agents/correlation_agent.py", "w", encoding="utf-8") as f:
    f.write(code)

print("Finished updating correlation_agent.py")
