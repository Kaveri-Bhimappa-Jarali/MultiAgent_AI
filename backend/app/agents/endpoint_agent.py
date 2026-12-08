from typing import Dict, Any, List
from app.agents.base import BaseAgent
from app.models.event import SecurityEvent

class EndpointAgent(BaseAgent):
    name = "Endpoint Agent"
    role = "Host & EDR Telemetry Specialist"
    description = "Examines host-level process trees, privilege changes, file staging, and malicious execution anomalies."

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        events: List[SecurityEvent] = context.get("events", [])
        endpoint_events = [e for e in events if e.event_type in ["process_execution", "file_access", "privilege_escalation"]]
        self.log("INFO", f"Analyzing {len(endpoint_events)} host-level operational events across managed endpoints")

        findings_count = 0
        for e in endpoint_events:
            # 1. Process execution check
            if e.event_type == "process_execution":
                proc = (e.process_name or "").lower()
                cmd = (e.command_line or "").lower()
                
                if (
                    "vssadmin" in proc
                    or "delete shadows" in cmd
                    or "vgremove" in cmd
                    or (e.file_action or "").upper() == "INHIBIT_SYSTEM_RECOVERY"
                ):
                    self.record_finding(
                        title=f"Inhibition of System Recovery (Shadow Copy Deletion) on {e.host}",
                        severity="CRITICAL",
                        confidence=0.98,
                        description=f"Host {e.host} executed destructive command '{e.command_line}' targeting system/backup recovery.",
                        evidence={
                            "host": e.host,
                            "process_name": e.process_name,
                            "command_line": e.command_line,
                            "user": e.username,
                            "mitre_technique": "T1490",
                            "event_ids": [e.event_id]
                        },
                        recommendations=[
                            f"Immediately isolate host {e.host} from network",
                            "Initiate automated ransomware containment protocol"
                        ],
                        source_event_ids=[e.event_id]
                    )
                    findings_count += 1
                elif "powershell" in proc and ("-enc" in cmd or "downloadstring" in cmd):
                    self.record_finding(
                        title=f"Obfuscated PowerShell Execution on {e.host}",
                        severity="HIGH",
                        confidence=0.92,
                        description=f"Suspicious encoded PowerShell script invocation on host {e.host}: {e.command_line}",
                        evidence={
                            "host": e.host,
                            "process_name": e.process_name,
                            "command_line": e.command_line,
                            "user": e.username,
                            "mitre_technique": "T1059.001",
                            "event_ids": [e.event_id]
                        },
                        recommendations=[
                            f"Collect script block logs and dump process memory on {e.host}",
                            "Kill offending process PID and isolate endpoint"
                        ],
                        source_event_ids=[e.event_id]
                    )
                    findings_count += 1
                elif any(k in cmd for k in ["bash -i", "sh -i", "nc -e", "ncat ", "/dev/tcp/", "python -c", "python3 -c"]):
                    self.record_finding(
                        title=f"Interactive / Reverse Shell Invocations on {e.host}",
                        severity="CRITICAL",
                        confidence=0.96,
                        description=f"Adversarial interactive shell spawn detected on host {e.host}: '{e.command_line}'.",
                        evidence={
                            "host": e.host,
                            "process_name": e.process_name,
                            "command_line": e.command_line,
                            "user": e.username,
                            "mitre_technique": "T1059.004",
                            "event_ids": [e.event_id]
                        },
                        recommendations=[
                            f"Immediately terminate shell process on {e.host}",
                            "Isolate endpoint and check for listening persistence ports"
                        ],
                        source_event_ids=[e.event_id]
                    )
                    findings_count += 1
                elif any(k in cmd for k in ["curl http", "curl https", "wget ", "chmod +x /tmp", "chmod 777 /tmp"]):
                    self.record_finding(
                        title=f"Ingress Tool Transfer / Suspicious Staging on {e.host}",
                        severity="HIGH",
                        confidence=0.90,
                        description=f"Host {e.host} executed binary downloader or staged executable permissions: '{e.command_line}'.",
                        evidence={
                            "host": e.host,
                            "command_line": e.command_line,
                            "user": e.username,
                            "mitre_technique": "T1105",
                            "event_ids": [e.event_id]
                        },
                        recommendations=[
                            f"Quarantine staged files in /tmp on {e.host}",
                            "Inspect proxy/firewall logs for remote download IP"
                        ],
                        source_event_ids=[e.event_id]
                    )
                    findings_count += 1
                elif e.severity in ["HIGH", "CRITICAL"]:
                    self.record_finding(
                        title=f"Suspicious Host Process Execution on {e.host}",
                        severity=e.severity,
                        confidence=0.88,
                        description=f"High-severity process activity detected on host {e.host}: '{e.command_line or e.process_name}'.",
                        evidence={
                            "host": e.host,
                            "process_name": e.process_name,
                            "command_line": e.command_line,
                            "user": e.username,
                            "event_ids": [e.event_id]
                        },
                        recommendations=[
                            f"Audit parent-child process relationship on {e.host}",
                            "Verify whether process execution aligns with approved operational baseline"
                        ],
                        source_event_ids=[e.event_id]
                    )
                    findings_count += 1

            # 2. Privilege escalation check
            elif e.event_type == "privilege_escalation":
                self.record_finding(
                    title=f"Privilege Escalation on Host {e.host}",
                    severity="CRITICAL",
                    confidence=0.95,
                    description=f"Account '{e.username}' performed unauthorized privilege escalation on {e.host} via '{e.command_line}'.",
                    evidence={
                        "host": e.host,
                        "user": e.username,
                        "username": e.username,
                        "command": e.command_line,
                        "mitre_technique": "T1548",
                        "event_ids": [e.event_id]
                    },
                    recommendations=[
                        f"Terminate active shell sessions for '{e.username}'",
                        f"Isolate host {e.host} to prevent credential dumping"
                    ],
                    source_event_ids=[e.event_id]
                )
                findings_count += 1

            # 3. File staging / encryption / ransom note check
            elif e.event_type == "file_access":
                fpath = (e.file_path or "").lower()
                faction = (e.file_action or "").upper()
                cmd_l = (e.command_line or "").lower()
                if faction == "ENCRYPT" or "openssl enc" in cmd_l:
                    self.record_finding(
                        title=f"Ransomware Mass File Encryption Activity on {e.host}",
                        severity="CRITICAL",
                        confidence=0.97,
                        description=f"Account '{e.username}' executed unauthorized file encryption on host {e.host}: '{e.command_line or e.file_path}'.",
                        evidence={
                            "host": e.host,
                            "user": e.username,
                            "username": e.username,
                            "file_path": e.file_path,
                            "action": e.file_action,
                            "mitre_technique": "T1486",
                            "event_ids": [e.event_id]
                        },
                        recommendations=[
                            f"Immediately isolate host {e.host} to stop ransomware encryption",
                            "Terminate active encryption processes and verify backup snapshots"
                        ],
                        source_event_ids=[e.event_id]
                    )
                    findings_count += 1
                elif "ransom" in fpath or "readme_ransom" in cmd_l:
                    self.record_finding(
                        title=f"Ransomware Extortion Note Dropped on {e.host}",
                        severity="CRITICAL",
                        confidence=0.98,
                        description=f"Ransomware extortion note '{e.file_path or 'README_RANSOM'}' written by '{e.username}' on host {e.host}.",
                        evidence={
                            "host": e.host,
                            "user": e.username,
                            "username": e.username,
                            "file_path": e.file_path,
                            "action": e.file_action,
                            "mitre_technique": "T1486",
                            "event_ids": [e.event_id]
                        },
                        recommendations=[
                            f"Isolate host {e.host} immediately and engage incident response",
                            "Preserve forensic artifacts before remediation"
                        ],
                        source_event_ids=[e.event_id]
                    )
                    findings_count += 1
                elif any(p in fpath for p in ["sam", "shadow", "backup.sql", "passwords", "secret", "exfil", "tar.gz"]):
                    self.record_finding(
                        title=f"Sensitive Data Access on {e.host}",
                        severity="HIGH",
                        confidence=0.88,
                        description=f"Account '{e.username}' accessed sensitive protected resource '{e.file_path}' on host {e.host}.",
                        evidence={
                            "host": e.host,
                            "user": e.username,
                            "username": e.username,
                            "file_path": e.file_path,
                            "action": e.file_action,
                            "mitre_technique": "T1005",
                            "event_ids": [e.event_id]
                        },
                        recommendations=[
                            "Review file access authorization matrix",
                            "Verify whether data staging or exfiltration occurred"
                        ],
                        source_event_ids=[e.event_id]
                    )
                    findings_count += 1

        return {
            "endpoint_events_evaluated": len(endpoint_events),
            "findings_count": findings_count
        }
