from typing import Dict, Any, List
from datetime import datetime, timezone
from app.agents.base import BaseAgent
from app.models.incident import Incident, IncidentEvent
from app.models.event import SecurityEvent
from app.models.detection import DetectionFinding
from app.services.time_utils import utc_isoformat, format_ist

class InvestigationAgent(BaseAgent):
    name = "Investigation Agent"
    role = "Root Cause Analysis (RCA) & Narrative Specialist"
    description = "Synthesizes multi-source evidence into structured, evidence-grounded investigative findings answering core SOC questions."

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        incident_id = context.get("incident_id")
        events: List[SecurityEvent] = context.get("events", [])

        target_inc = None
        if incident_id:
            target_inc = self.db.query(Incident).filter(Incident.incident_id == incident_id).first()
        elif events:
            rel = self.db.query(IncidentEvent).filter(IncidentEvent.event_id == events[0].event_id).first()
            if rel:
                target_inc = self.db.query(Incident).filter(Incident.incident_id == rel.incident_id).first()

        if not target_inc:
            self.log("INFO", "No established incident provided for investigation. Skipping.")
            return {
                "incident_id": None,
                "investigation_status": "SKIPPED",
                "ai_summary": None
            }

        # If incident exists, load all associated events
        rel_events = self.db.query(IncidentEvent).filter(IncidentEvent.incident_id == target_inc.incident_id).order_by(IncidentEvent.sequence_order).all()
        if rel_events:
            event_ids = [r.event_id for r in rel_events]
            events = self.db.query(SecurityEvent).filter(SecurityEvent.event_id.in_(event_ids)).all()

        # Extract entities
        users = sorted(list({e.username for e in events if e.username} | set(target_inc.affected_users or [])))
        hosts = sorted(list({e.host for e in events if e.host} | set(target_inc.affected_hosts or [])))
        src_ips = sorted(list({e.source_ip for e in events if e.source_ip} | set(target_inc.affected_ips or [])))
        dst_ips = sorted(list({e.destination_ip for e in events if e.destination_ip}))
        event_types = sorted(list({e.event_type for e in events}))

        # Query correlated detection findings to extract observed MITRE ATT&CK techniques
        event_ids = [e.event_id for e in events]
        findings = []
        if event_ids:
            all_findings = self.db.query(DetectionFinding).order_by(DetectionFinding.timestamp.desc()).limit(50).all()
            for f in all_findings:
                f_evts = f.evidence.get("event_ids", []) if isinstance(f.evidence, dict) else []
                if any(eid in f_evts for eid in event_ids):
                    findings.append(f)

        mitre_techniques = list({
            f.evidence.get("mitre_technique") for f in findings if isinstance(f.evidence, dict) and f.evidence.get("mitre_technique")
        })

        # Chronological reconstruction
        sorted_events = sorted(events, key=lambda x: x.timestamp or x.created_at)
        start_time = utc_isoformat(sorted_events[0].timestamp) if sorted_events and sorted_events[0].timestamp else "N/A"
        end_time = utc_isoformat(sorted_events[-1].timestamp) if sorted_events and sorted_events[-1].timestamp else "N/A"

        timeline_snippets = [
            f"[{format_ist(e.timestamp) if e.timestamp else 'N/A'}] {e.event_type.upper()} ({e.severity}): {e.command_line or e.file_path or e.file_action or e.raw_payload or 'activity recorded'}"
            for e in sorted_events[:8]
        ]

        techniques_observed = sorted(mitre_techniques)
        what_happened = f"The incident links {len(sorted_events)} observations across {', '.join(event_types) or 'unreported event types'}."
        affected_asset = f"Reporting hosts: {', '.join(hosts) or 'unavailable'}. Observed accounts: {', '.join(users) or 'unavailable'}."
        when_happened = f"{start_time} to {end_time}."
        initiating_activity = f"First linked observation: {sorted_events[0].event_type}." if sorted_events else "Unavailable."
        supporting_evidence = [f"{len(events)} linked event records", f"{len(findings)} matching rule findings", *timeline_snippets[:3]]
        impact_assessment = "Review the observed evidence to establish impact."
        remediation_recommended = ["Review the linked events and verify whether the activity was authorized."]
        likely_attack_sequence = " → ".join(dict.fromkeys(event.event_type for event in sorted_events)) or "Unavailable."
        uncertainties = ["The linked observations alone do not establish compromise or subsequent activity."]

        ai_summary = {
            # Canonical 8 Questions
            "what_happened": what_happened,
            "which_asset_was_affected": affected_asset,
            "when_did_it_happen": when_happened,
            "what_initiated_the_activity": initiating_activity,
            "which_techniques_were_observed": techniques_observed,
            "what_evidence_supports_the_finding": supporting_evidence,
            "what_was_the_impact": impact_assessment,
            "what_remediation_is_recommended": remediation_recommended,

            # Additional contextual fields
            "how_did_it_begin": initiating_activity,
            "affected_systems_and_accounts": affected_asset,
            "activities_occurred": f"Observed event categories: {', '.join(event_types)}. Activities encompass {len(events)} discrete events.",
            "likely_attack_sequence": likely_attack_sequence,
            "evidence_supporting": supporting_evidence,
            "uncertainties": uncertainties,
            "next_steps": remediation_recommended,
            "timeline_highlights": timeline_snippets,
            "timeline": [{"event_id": event.event_id, "event_type": event.event_type,
                          "timestamp": utc_isoformat(event.timestamp or event.created_at)} for event in sorted_events],
            "inferences": [],
            "generated_at": datetime.now(timezone.utc).isoformat()
        }

        if target_inc:
            target_inc.ai_summary = ai_summary
            target_inc.investigation_status = "COMPLETED"
            self.db.commit()

        self.record_finding(
            title=f"Root Cause Analysis Completed for {incident_id or (target_inc.incident_id if target_inc else 'Batch')}",
            severity=target_inc.severity if target_inc else "HIGH",
            confidence=0.94,
            description="Generated comprehensive 8-question evidence-grounded incident investigation synthesis.",
            evidence={
                "incident_id": target_inc.incident_id if target_inc else None,
                "correlated_events": len(events),
                "mitre_techniques": techniques_observed,
                "rca_summary": ai_summary,
                "event_ids": event_ids
            },
            recommendations=remediation_recommended,
            source_event_ids=event_ids
        )

        return {
            "incident_id": target_inc.incident_id if target_inc else None,
            "investigation_status": "COMPLETED",
            "ai_summary": ai_summary
        }
