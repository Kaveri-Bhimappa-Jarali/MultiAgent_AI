from typing import Dict, Any, List
from app.agents.base import BaseAgent
from app.models.incident import Incident, IncidentEvent
from app.models.event import SecurityEvent

class AttackPathAgent(BaseAgent):
    name = "Attack-Path Analysis Agent"
    role = "Graph-Based Threat Topology Specialist"
    description = "Examines entity relationships and traces multi-hop adversarial traversal across enterprise infrastructure."

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        incident_id = context.get("incident_id")
        events: List[SecurityEvent] = context.get("events", [])
        
        target_inc = None
        if incident_id:
            target_inc = self.db.query(Incident).filter(Incident.incident_id == incident_id).first()
        elif events:
            # Look up incident for first event
            rel = self.db.query(IncidentEvent).filter(IncidentEvent.event_id == events[0].event_id).first()
            if rel:
                target_inc = self.db.query(Incident).filter(Incident.incident_id == rel.incident_id).first()

        if not target_inc:
            self.log("INFO", "No established incident provided for attack-path synthesis. Skipping.")
            return {
                "graph": {"nodes": [], "edges": [], "summary_path": "No established incident"},
                "entities_mapped": 0,
                "hops_discovered": 0
            }

        # Load all events linked to the incident
        rel_events = self.db.query(IncidentEvent).filter(IncidentEvent.incident_id == target_inc.incident_id).order_by(IncidentEvent.sequence_order).all()
        if rel_events:
            event_ids = [r.event_id for r in rel_events]
            events = self.db.query(SecurityEvent).filter(SecurityEvent.event_id.in_(event_ids)).all()

        nodes = {}
        edges = {}
        sorted_events = sorted(events, key=lambda item: (item.timestamp or item.created_at, item.event_id))
        for event in sorted_events:
            identities = {
                "source_ip": event.source_ip, "destination_ip": event.destination_ip,
                "host": event.host, "account": event.username, "resource": event.file_path,
            }
            keys = {}
            for kind, label in identities.items():
                if label:
                    prefix = {"source_ip": "ip", "destination_ip": "dst", "account": "user", "resource": "res"}.get(kind, kind)
                    key = f"{prefix}:{label}"
                    nodes[key] = {"id": key, "label": label, "type": "endpoint" if kind == "host" else kind,
                                  "status": "observed", "details": {kind: label}}
                    keys[kind] = key
            relationships = (
                ("source_ip", "destination_ip", "reported_peer"),
                ("source_ip", "account", "reported_account"),
                ("account", "host", "account_observed_on_host"),
                ("host", "resource", "served_resource" if event.event_type == "file_transfer" else "reported_resource"),
            )
            for source, target, relation in relationships:
                if source not in keys or target not in keys:
                    continue
                key = f"edge:{keys[source]}:{keys[target]}:{relation}"
                edge = edges.setdefault(key, {
                    "id": key, "source": keys[source], "target": keys[target], "relation": relation,
                    "stage": event.event_type, "confidence": None, "status": "observed",
                    "event_ids": [], "timestamps": [],
                })
                edge["event_ids"].append(event.event_id)
                edge["timestamps"].append((event.timestamp or event.created_at).isoformat())
        attack_path_graph = {
            "nodes": list(nodes.values()), "edges": list(edges.values()),
            "summary_path": f"{len(edges)} observed relationships across {len(sorted_events)} records",
        }

        if target_inc:
            target_inc.attack_path_json = attack_path_graph
            self.db.commit()

        self.record_finding(
            title=f"Attack-Path Graph Synthesized for {incident_id or (target_inc.incident_id if target_inc else 'Batch')}",
            severity="MEDIUM" if len(edges) < 3 else "HIGH",
            confidence=target_inc.confidence,
            description=f"Recorded telemetry relationships across {len(nodes)} distinct network and identity entities.",
            evidence={
                "incident_id": incident_id or (target_inc.incident_id if target_inc else "unassigned"),
                "node_count": len(nodes),
                "edge_count": len(edges),
                "progression": attack_path_graph["summary_path"]
            },
            recommendations=[
                "Review the source events linked to each graph edge",
                "Confirm any inferred compromise independently"
            ],
            source_event_ids=[e.event_id for e in sorted_events]
        )

        return {
            "graph": attack_path_graph,
            "entities_mapped": len(nodes),
            "hops_discovered": len(edges)
        }
