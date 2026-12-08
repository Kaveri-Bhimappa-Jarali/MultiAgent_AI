from typing import Dict, Any, List
from app.agents.base import BaseAgent
from app.models.event import SecurityEvent

class MaliciousBehaviourAgent(BaseAgent):
    name = "Malicious Behaviour Agent"
    role = "Composite Threat Behavior Specialist"
    description = "Examines cross-domain telemetry combinations indicating coordinated multi-stage cyberattacks."

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        events: List[SecurityEvent] = context.get("events", [])
        self.log("INFO", f"Correlating behavioral signatures across {len(events)} events")

        event_types = {e.event_type for e in events}
        hosts = {e.host for e in events if e.host}
        users = {e.username for e in events if e.username}
        
        composite_findings = []

        # Check multi-stage sequence: Auth + Privilege + File access
        has_auth = "authentication" in event_types
        has_priv = "privilege_escalation" in event_types or any("sudo" in (e.command_line or "").lower() for e in events)
        has_file = "file_access" in event_types
        has_proc = "process_execution" in event_types
        has_net = "network_connection" in event_types

        event_ids = [e.event_id for e in events]
        primary_host = next((h for h in hosts if h), None)
        primary_user = next((u for u in users if u), None)

        # 1. Full Intrusion Kill-Chain: Auth + Privilege + File access
        if has_auth and has_priv and has_file:
            self.record_finding(
                title="Multi-Stage Attack Chain: Compromise → Escalation → Data Staging",
                severity="CRITICAL",
                confidence=0.96,
                description=f"Detected coordinated intrusion lifecycle across hosts {list(hosts)} and identities {list(users)}. Attacker progressed from access to privilege escalation and unauthorized file access.",
                evidence={
                    "stages_detected": ["Authentication", "Privilege Escalation", "File Access"],
                    "associated_hosts": list(hosts),
                    "associated_users": list(users),
                    "host": primary_host,
                    "username": primary_user,
                    "total_chain_events": len(events),
                    "event_ids": event_ids
                },
                recommendations=[
                    "Trigger automated Incident Escalation protocol",
                    "Execute host isolation on all involved endpoints simultaneously",
                    "Initiate emergency credential revocation for involved user identities"
                ],
                source_event_ids=event_ids
            )
            composite_findings.append("Full Intrusion Kill-Chain identified")

        # 2. Ransomware / Host Impact Kill-Chain: Execution/PrivEsc + File Encryption/Recovery Inhibition
        elif (has_priv and has_file and not has_auth) or (
            has_proc and has_file and not has_auth and any(
                (e.file_action or "").upper() in ["ENCRYPT", "INHIBIT_SYSTEM_RECOVERY"]
                or any(k in (e.command_line or "").lower() for k in ["openssl enc", "vssadmin", "vgremove", "ransom"])
                for e in events
            )
        ):
            self.record_finding(
                title="Multi-Stage Attack Chain: Execution → Privilege Escalation → Ransomware Impact",
                severity="CRITICAL",
                confidence=0.96,
                description=f"Detected coordinated ransomware/impact lifecycle across hosts {list(hosts)} and identities {list(users)} involving execution, privilege escalation, and mass file encryption or recovery inhibition.",
                evidence={
                    "stages_detected": ["Execution", "Privilege Escalation", "File Encryption / Impact"],
                    "associated_hosts": list(hosts),
                    "associated_users": list(users),
                    "host": primary_host,
                    "username": primary_user,
                    "total_chain_events": len(events),
                    "event_ids": event_ids
                },
                recommendations=[
                    "Immediately isolate affected endpoints to halt encryption spread",
                    "Kill unauthorized encryption/locker processes and preserve volatile memory",
                    "Verify offline backup integrity before restoration"
                ],
                source_event_ids=event_ids
            )
            composite_findings.append("Ransomware Kill-Chain identified")

        # 3. Network Reconnaissance followed by Authentication Abuse
        elif has_net and has_auth:
            self.record_finding(
                title="Multi-Stage Attack Chain: Network Reconnaissance → Credential Access",
                severity="HIGH",
                confidence=0.92,
                description="Observed correlation between network probing/connection activity and subsequent authentication attempts, indicating targeted service exploitation.",
                evidence={
                    "event_types": list(event_types),
                    "target_hosts": list(hosts),
                    "host": primary_host,
                    "username": primary_user,
                    "event_ids": event_ids
                },
                recommendations=[
                    "Block attacking source IP at perimeter firewall",
                    "Verify SSH / identity gateway rate-limiting policies"
                ],
                source_event_ids=event_ids
            )
            composite_findings.append("Network-to-Auth sequence observed")

        # 3. Suspicious Network Ingress followed by Process Execution
        elif has_net and has_proc:
            has_suspicious_net = any(
                e.severity in ["HIGH", "CRITICAL"] or
                (e.destination_port and e.destination_port in [4444, 1337, 31337, 8888, 6667, 80, 22]) or
                any(k in (e.command_line or "").lower() for k in ["syn flood", "sweep", "scan", "c2", "exploit", "shell", "reverse"])
                for e in events if e.event_type == "network_connection"
            )
            has_suspicious_proc = any(
                e.severity in ["HIGH", "CRITICAL"] or
                any(k in (e.command_line or "").lower() for k in ["powershell", "mimikatz", "sh -i", "bash -i", "nc -e", "chmod 777", "token_elevation", "curl", "wget", "eval", "-enc", "hidden"])
                for e in events if e.event_type == "process_execution"
            )

            if has_suspicious_net or has_suspicious_proc:
                self.record_finding(
                    title="Suspicious Network Ingress Followed by Process Execution",
                    severity="HIGH",
                    confidence=0.90,
                    description="Network activity correlated immediately with script/binary execution on target host, suggesting remote command delivery or dropper invocation.",
                    evidence={
                        "event_types": list(event_types),
                        "target_hosts": list(hosts),
                        "host": primary_host,
                        "username": primary_user,
                        "event_ids": event_ids
                    },
                    recommendations=[
                        "Inspect firewall inbound flow logs",
                        "Audit EDR parent-child process relationship"
                    ],
                    source_event_ids=event_ids
                )
                composite_findings.append("Network-to-Execution pivot observed")

        # 4. Multi-Target Credential Stuffing / Password Spray
        elif has_auth:
            failed_auths = [
                e for e in events 
                if e.event_type == "authentication" and (
                    e.severity in ["HIGH", "CRITICAL", "MEDIUM"] or "fail" in (e.file_action or "").lower() or "fail" in (e.command_line or "").lower()
                )
            ]
            if len(failed_auths) >= 3 or len(users) >= 2:
                self.record_finding(
                    title="Coordinated Credential Stuffing / Password Spray Campaign",
                    severity="HIGH",
                    confidence=0.91,
                    description=f"Behavioral pattern indicates automated credential guessing campaign targeting identities: {list(users)}.",
                    evidence={
                        "failed_attempt_count": len(failed_auths),
                        "targeted_users": list(users),
                        "host": primary_host,
                        "event_ids": [e.event_id for e in failed_auths]
                    },
                    recommendations=[
                        "Enforce temporary account lockouts or CAPTCHA gating",
                        "Audit source IP reputation across perimeter threat feeds"
                    ],
                    source_event_ids=[e.event_id for e in failed_auths]
                )
                composite_findings.append("Credential stuffing campaign observed")

        return {
            "events_analyzed": len(events),
            "findings_count": len(self.findings),
            "composite_patterns_identified": composite_findings
        }
