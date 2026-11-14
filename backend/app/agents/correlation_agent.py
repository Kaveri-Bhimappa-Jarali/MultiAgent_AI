"""
CorrelationAgent — Spatial-Temporal Multi-Signal Clustering Engine

Correct Correlation Rules
--------------------------
An incident is created ONLY when ALL of the following conditions are satisfied:

1. MINIMUM EVENTS:  At least MIN_EVENTS (default 2) *distinct* events, by unique event_id.
2. TIME WINDOW:     All events must fall within CORRELATION_WINDOW_SECONDS (default 300 s = 5 min).
3. SHARED ENTITY:   Events must share at least one of: source_ip, username, host (the pivot key).
4. RELATIONSHIP:    Event types must have a meaningful security relationship
                    (see RELATED_EVENT_TYPE_PAIRS). Two unrelated event types sharing
                    only an IP are NOT sufficient.
5. DEDUPLICATION:   Unique event_ids are enforced at every write path.
                    Existing open incidents are updated, not duplicated.
"""
import uuid
from typing import Dict, Any, List, Set
from datetime import datetime, timezone, timedelta
from app.agents.base import BaseAgent
from app.models.event import SecurityEvent
from app.models.incident import Incident, IncidentEvent, IncidentAudit

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
MIN_EVENTS: int = 2                     # minimum *distinct* events to open an incident
CORRELATION_WINDOW_SECONDS: int = 300   # 5-minute sliding window

# Meaningful security relationships between event types.
# A frozenset pair that appears here is considered "related".
RELATED_EVENT_TYPE_PAIRS: Set[frozenset] = {
    frozenset({"network_connection", "authentication"}),          # recon → credential attack
    frozenset({"network_connection", "process_execution"}),       # C2 → payload execution
    frozenset({"network_connection", "file_access"}),             # exfil
    frozenset({"authentication", "privilege_escalation"}),        # credential abuse → priv esc
    frozenset({"authentication", "process_execution"}),           # login → lateral exec
    frozenset({"authentication", "file_access"}),                 # login → data access
    frozenset({"privilege_escalation", "file_access"}),           # priv esc → data access
    frozenset({"privilege_escalation", "process_execution"}),     # priv esc → exec
    frozenset({"process_execution", "file_access"}),              # malware → file writes
    # Same-type pairs that indicate progression
    frozenset({"authentication"}),                                 # multiple auth events
    frozenset({"network_connection"}),                            # port scan (multiple conn)
}


def _types_are_related(event_types: Set[str]) -> bool:
    """
    Return True when the observed combination of event types has at least one
    meaningful security relationship defined in RELATED_EVENT_TYPE_PAIRS.
    """
    if not event_types:
        return False
    if len(event_types) == 1:
        return frozenset(event_types) in RELATED_EVENT_TYPE_PAIRS
    types_list = list(event_types)
    for i in range(len(types_list)):
        for j in range(i + 1, len(types_list)):
            if frozenset({types_list[i], types_list[j]}) in RELATED_EVENT_TYPE_PAIRS:
                return True
    return False


def _within_time_window(events: List[SecurityEvent], window_seconds: int) -> bool:
    """Return True if all events fall within the specified time window."""
    timestamps = [e.timestamp for e in events if e.timestamp is not None]
    if not timestamps:
        return True
    earliest = min(timestamps)
    latest = max(timestamps)
    if earliest.tzinfo is None:
        earliest = earliest.replace(tzinfo=timezone.utc)
    if latest.tzinfo is None:
        latest = latest.replace(tzinfo=timezone.utc)
    return (latest - earliest).total_seconds() <= window_seconds


class CorrelationAgent(BaseAgent):
    name = "Correlation Agent"
    role = "Incident Synthesis & Alert Aggregator"
    description = "Clusters fragmented detection findings and telemetry into unified, actionable security incidents."

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        events: List[SecurityEvent] = context.get("events", [])
        if not events:
            self.log("INFO", "No events provided for correlation")
            return {"incidents_created": 0, "incidents_updated": 0, "incident_ids": []}

        # --- Deduplicate the input list by event_id ---
        seen_ids: Set[str] = set()
        unique_events: List[SecurityEvent] = []
        for e in events:
            if e.event_id and e.event_id not in seen_ids:
                seen_ids.add(e.event_id)
                unique_events.append(e)

        self.log("INFO",
                 f"Correlating {len(unique_events)} unique security events "
                 f"(window={CORRELATION_WINDOW_SECONDS}s, min_events={MIN_EVENTS})")

        # --- Cluster events by shared pivot entity ---
        clusters: Dict[str, List[SecurityEvent]] = {}
        for evt in unique_events:
            key = evt.username or evt.host or evt.source_ip or "unassigned_cluster"
            clusters.setdefault(key, []).append(evt)

        incidents_created = 0
        incidents_updated = 0
        incident_ids: List[str] = []

        for pivot_key, cluster_events in clusters.items():

            # 1. Deduplicate the cluster itself by event_id
            seen_in_cluster: Set[str] = set()
            deduped: List[SecurityEvent] = []
            for e in cluster_events:
                if e.event_id not in seen_in_cluster:
                    seen_in_cluster.add(e.event_id)
                    deduped.append(e)
            cluster_events = deduped

            # 2. Minimum event count gate  ← KEY FIX
            if len(cluster_events) < MIN_EVENTS:
                self.log("DEBUG",
                         f"Cluster '{pivot_key}': {len(cluster_events)} event(s) < "
                         f"minimum {MIN_EVENTS}. Recording as individual finding, not incident.")
                continue

            # 3. Time-window gate  ← KEY FIX
            if not _within_time_window(cluster_events, CORRELATION_WINDOW_SECONDS):
                self.log("DEBUG",
                         f"Cluster '{pivot_key}': events span > {CORRELATION_WINDOW_SECONDS}s window. "
                         f"Skipping correlation.")
                continue

            # 4. Relationship gate  ← KEY FIX
            event_types: Set[str] = {e.event_type for e in cluster_events if e.event_type}
            if not _types_are_related(event_types):
                self.log("DEBUG",
                         f"Cluster '{pivot_key}': event types {event_types} have no "
                         f"defined security relationship. Skipping.")
                continue

            # ----- All gates passed — this cluster qualifies for an incident -----

            has_auth = "authentication" in event_types
            has_priv = "privilege_escalation" in event_types
            has_file = "file_access" in event_types
            has_net = "network_connection" in event_types
            has_proc = "process_execution" in event_types

            max_sev = "MEDIUM"
            if any(e.severity == "CRITICAL" for e in cluster_events) or (has_auth and has_priv):
                max_sev = "CRITICAL"
            elif any(e.severity == "HIGH" for e in cluster_events):
                max_sev = "HIGH"

            if has_auth and has_priv:
                title = f"Multi-Stage Account Compromise & Privilege Escalation ({pivot_key})"
            elif has_net and len(cluster_events) >= 5:
                title = f"High-Volume Network Reconnaissance & Scanning ({pivot_key})"
            elif has_proc:
                title = f"Suspicious Process Execution & Endpoint Anomaly ({pivot_key})"
            else:
                title = f"Suspicious Activity Cluster ({pivot_key})"

            timestamps = [e.timestamp for e in cluster_events if e.timestamp]
            first_seen = min(timestamps) if timestamps else datetime.now(timezone.utc)
            last_seen = max(timestamps) if timestamps else datetime.now(timezone.utc)
            if first_seen.tzinfo is None:
                first_seen = first_seen.replace(tzinfo=timezone.utc)
            if last_seen.tzinfo is None:
                last_seen = last_seen.replace(tzinfo=timezone.utc)

            users = list({e.username for e in cluster_events if e.username})
            hosts = list({e.host for e in cluster_events if e.host})
            ips = list(
                {e.source_ip for e in cluster_events if e.source_ip} |
                {e.destination_ip for e in cluster_events if e.destination_ip}
            )
            is_sim = any(e.is_simulated for e in cluster_events)
            cluster_event_ids: Set[str] = {e.event_id for e in cluster_events}

            # --- Look for a matching open incident to update instead of creating a new one ---
            existing_inc = self._find_existing_incident(pivot_key)

            if existing_inc:
                # UPDATE existing incident
                existing_inc.last_seen = last_seen
                if max_sev == "CRITICAL":
                    existing_inc.severity = "CRITICAL"

                added = self._add_new_events_to_incident(existing_inc.incident_id, cluster_events)
                # event_count = actual linked rows in DB (source of truth)
                existing_inc.event_count = self._count_incident_events(existing_inc.incident_id)
                existing_inc.updated_at = datetime.now(timezone.utc)
                self.db.commit()

                self.log("INFO",
                         f"Updated incident {existing_inc.incident_id}: "
                         f"+{added} new event(s), total={existing_inc.event_count}")

                incident_ids.append(existing_inc.incident_id)
                incidents_updated += 1
                target_inc = existing_inc

            else:
                # CREATE new incident
                inc_id = (
                    f"INC-{datetime.now(timezone.utc).strftime('%Y%m')}-"
                    f"{uuid.uuid4().hex[:6].upper()}"
                )

                new_inc = Incident(
                    incident_id=inc_id,
                    title=title,
                    description=(
                        f"Correlated {len(cluster_events)} security events linked to "
                        f"entity '{pivot_key}' with peak severity {max_sev}."
                    ),
                    severity=max_sev,
                    risk_score=(
                        75 if max_sev == "CRITICAL" else
                        (60 if max_sev == "HIGH" else 45)
                    ),
                    confidence=0.91,
                    status="NEW",
                    first_seen=first_seen,
                    last_seen=last_seen,
                    affected_users=users,
                    affected_hosts=hosts,
                    affected_ips=ips,
                    event_count=len(cluster_events),
                    assigned_analyst="Unassigned",
                    investigation_status="PENDING",
                    response_status=(
                        "RECOMMENDED" if max_sev in ["HIGH", "CRITICAL"] else "NONE"
                    ),
                    is_simulated=is_sim,
                    created_at=datetime.now(timezone.utc),
                    updated_at=datetime.now(timezone.utc)
                )
                self.db.add(new_inc)
                self.db.commit()

                # Link events (deduplicated)
                for idx, e in enumerate(cluster_events):
                    already = self.db.query(IncidentEvent).filter(
                        IncidentEvent.incident_id == inc_id,
                        IncidentEvent.event_id == e.event_id
                    ).first()
                    if not already:
                        self.db.add(IncidentEvent(
                            incident_id=inc_id,
                            event_id=e.event_id,
                            sequence_order=idx,
                            added_at=datetime.now(timezone.utc)
                        ))

                self.db.add(IncidentAudit(
                    incident_id=inc_id,
                    actor="Correlation Agent",
                    action="INCIDENT_CREATED",
                    previous_state=None,
                    new_state="NEW",
                    timestamp=datetime.now(timezone.utc)
                ))
                self.db.commit()

                self.log("INFO",
                         f"Created new incident {inc_id} with "
                         f"{len(cluster_events)} event(s), severity={max_sev}")

                incident_ids.append(inc_id)
                incidents_created += 1
                target_inc = new_inc

            # Record AgentFinding for the Correlation Agent's audit log
            contributing_agents = self._deduce_contributing_agents(cluster_events, event_types)
            duration_sec = (last_seen - first_seen).total_seconds()
            why_correlated = (
                f"Clustered {len(cluster_events)} security telemetry signals around "
                f"entity '{pivot_key}'. Activity spans "
                f"[{', '.join(sorted(event_types))}] exhibiting progressive adversarial "
                f"traversal with peak severity {max_sev}."
            )
            when_correlated = {
                "start_time": first_seen.isoformat(),
                "end_time": last_seen.isoformat(),
                "duration_seconds": round(duration_sec, 2),
                "timestamp_str": (
                    f"{first_seen.strftime('%Y-%m-%d %H:%M:%S')} → "
                    f"{last_seen.strftime('%H:%M:%S')} UTC"
                )
            }
            how_correlated = (
                f"Spatio-temporal entity graph clustering (Δt={round(duration_sec, 1)}s) "
                f"indexed by pivot '{pivot_key}' with cross-agent correlation combining "
                f"{len(contributing_agents)} agent(s): "
                f"{', '.join(sorted(contributing_agents))}."
            )

            self.record_finding(
                title=(
                    f"Incident {'Created' if not existing_inc else 'Updated'}: "
                    f"{target_inc.incident_id} ({title})"
                ),
                severity=max_sev,
                confidence=0.92,
                description=(
                    f"Unified {len(cluster_events)} individual telemetry signals into "
                    f"incident {target_inc.incident_id}."
                ),
                evidence={
                    "incident_id": target_inc.incident_id,
                    "pivot_entity": pivot_key,
                    "event_count": target_inc.event_count,
                    "event_ids": list(cluster_event_ids),
                    "why": why_correlated,
                    "when": when_correlated,
                    "how": how_correlated,
                    "contributing_agents": sorted(contributing_agents)
                },
                recommendations=[
                    f"Assign incident {target_inc.incident_id} to tier-2 SOC investigator",
                    "Execute attack-path mapping and multi-agent RCA"
                ]
            )

        return {
            "total_clusters": len(clusters),
            "incidents_created": incidents_created,
            "incidents_updated": incidents_updated,
            "incidents_created_or_updated": incidents_created + incidents_updated,
            "incident_ids": incident_ids
        }

    # -------------------------------------------------------------------------
    # Private helpers
    # -------------------------------------------------------------------------

    def _find_existing_incident(self, pivot_key: str) -> "Incident | None":
        """
        Find an open incident that shares the pivot entity.
        Only consider NEW / INVESTIGATING incidents updated within twice the time window.
        """
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=CORRELATION_WINDOW_SECONDS * 2)
        open_incidents = (
            self.db.query(Incident)
            .filter(
                Incident.status.in_(["NEW", "INVESTIGATING"]),
                Incident.last_seen >= cutoff
            )
            .all()
        )
        for inc in open_incidents:
            combined = (
                (inc.affected_users or []) +
                (inc.affected_hosts or []) +
                (inc.affected_ips or [])
            )
            if pivot_key in combined:
                return inc
        return None

    def _add_new_events_to_incident(
        self,
        incident_id: str,
        events: List[SecurityEvent]
    ) -> int:
        """
        Link events to an existing incident — skipping any already linked.
        Returns the count of *newly* added event links.
        """
        existing_links = (
            self.db.query(IncidentEvent)
            .filter(IncidentEvent.incident_id == incident_id)
            .all()
        )
        already_linked: Set[str] = {lnk.event_id for lnk in existing_links}
        next_seq = max((lnk.sequence_order for lnk in existing_links), default=-1) + 1
        added = 0

        for e in events:
            if e.event_id not in already_linked:
                self.db.add(IncidentEvent(
                    incident_id=incident_id,
                    event_id=e.event_id,
                    sequence_order=next_seq,
                    added_at=datetime.now(timezone.utc)
                ))
                already_linked.add(e.event_id)
                next_seq += 1
                added += 1

        if added:
            self.db.commit()
        return added

    def _count_incident_events(self, incident_id: str) -> int:
        """Return the actual number of unique events linked to an incident in the DB."""
        return (
            self.db.query(IncidentEvent)
            .filter(IncidentEvent.incident_id == incident_id)
            .count()
        )

    def _deduce_contributing_agents(
        self,
        events: List[SecurityEvent],
        event_types: Set[str]
    ) -> Set[str]:
        agents: Set[str] = set()
        if "authentication" in event_types:
            agents.add("Authentication Agent")
        if "network_connection" in event_types:
            agents.add("Network Monitoring Agent")
        if "process_execution" in event_types or "file_access" in event_types:
            agents.add("Endpoint Agent")
        if "privilege_escalation" in event_types:
            agents.add("Malicious Behaviour Agent")
        if any(
            e.source_ip and not any(
                e.source_ip.startswith(p) for p in ["127.", "10.", "192.168."]
            )
            for e in events
        ):
            agents.add("Threat Intelligence Agent")
        if any(e.severity in ["HIGH", "CRITICAL"] for e in events):
            agents.add("Anomaly Detection Agent")
        return agents
