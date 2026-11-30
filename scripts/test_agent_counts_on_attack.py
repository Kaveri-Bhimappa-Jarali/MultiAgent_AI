import sys
import os
import time
from datetime import datetime, timezone, timedelta

# Ensure backend directory is in path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.database import SessionLocal, engine, Base
from app.models.event import SecurityEvent
from app.models.agent import AgentFinding, AgentExecution
from app.models.incident import Incident, IncidentEvent, IncidentFinding, IncidentAudit
from app.models.response import ResponseAction, VerificationResult
from app.models.detection import DetectionFinding
from app.models.threat_intel import ThreatIndicator
from app.agents.orchestrator import MultiAgentSOCEngine, AGENT_REGISTRY
from app.services.ingestion_service import normalize_and_ingest_events
from app.services.threat_intel_service import seed_threat_intelligence
from app.services.demo_service import run_scenario_1_brute_force, run_scenario_2_network_scan, run_scenario_3_account_compromise
from app.api.agents import get_agents_status
from app.api.dashboard import get_dashboard_summary

def run_test():
    print("==================================================================")
    print(" TESTING AGENT COUNTS UPDATES BASED ON ATTACKS")
    print("==================================================================")

    db = SessionLocal()

    # 1. Clean Database Reset
    print("\n[Phase 1] Resetting Database to Clean Initial Zero-State...")
    db.query(IncidentAudit).delete()
    db.query(IncidentFinding).delete()
    db.query(IncidentEvent).delete()
    db.query(ResponseAction).delete()
    db.query(VerificationResult).delete()
    db.query(DetectionFinding).delete()
    db.query(Incident).delete()
    db.query(AgentFinding).delete()
    db.query(AgentExecution).delete()
    db.query(SecurityEvent).delete()
    db.commit()

    # Ensure CTI is seeded
    seed_threat_intelligence(db)

    # Verify 0 initial state
    init_events = db.query(SecurityEvent).count()
    init_findings = db.query(AgentFinding).count()
    init_incidents = db.query(Incident).count()
    init_status = get_agents_status(db)
    init_summary = get_dashboard_summary(db)

    print(f"Initial Events: {init_events}")
    print(f"Initial Agent Findings: {init_findings}")
    print(f"Initial Correlated Incidents: {init_incidents}")
    print(f"Initial Dashboard Correlated: {init_summary.metrics.unique_correlated_incidents}")
    
    assert init_events == 0, f"Expected 0 events, got {init_events}"
    assert init_findings == 0, f"Expected 0 findings, got {init_findings}"
    assert init_incidents == 0, f"Expected 0 incidents, got {init_incidents}"
    assert all(a.total_findings == 0 for a in init_status), "Expected all agent counts to be 0 initially"
    print(">> Clean Zero State Verified: 100% PASS\n")

    # 2. Ingest Multi-Stage / Real-World Attack
    print("[Phase 2] Simulating Attack Ingestion & Processing...")
    # Ingest Scenario 1 (Brute-Force Attack from 185.220.101.45)
    res_s1 = run_scenario_1_brute_force(db)
    print(f"Ingested Scenario 1 (Brute Force): {res_s1.get('events_generated')} events")

    # Also Ingest Scenario 2 (Network Scan from 192.0.2.144)
    res_s2 = run_scenario_2_network_scan(db)
    print(f"Ingested Scenario 2 (Port Scan): {res_s2.get('events_generated')} events")

    # Process events through MultiAgentSOCEngine
    engine = MultiAgentSOCEngine(db)
    all_events = db.query(SecurityEvent).order_by(SecurityEvent.timestamp.asc()).all()
    print(f"Processing {len(all_events)} security events through event queue / multi-agent engine...")

    for evt in all_events:
        from app.services.detection_service import evaluate_event_with_rolling_window
        det_findings = evaluate_event_with_rolling_window(db, evt)
        engine.dispatch_event_driven_pipeline(evt, det_findings)

    db.commit()

    # 3. Inspect Agent Findings & Status
    print("\n[Phase 3] Inspecting Agent Counts Post-Attack...")
    agent_status = get_agents_status(db)
    dash_summary = get_dashboard_summary(db)

    print("-" * 65)
    print(f"{'Agent Name':<32} | {'Findings':<10} | {'Status':<10} | {'Health'}")
    print("-" * 65)
    active_agent_count = 0
    for a in agent_status:
        print(f"{a.name:<32} | {a.total_findings:<10} | {a.status:<10} | {a.health}")
        if a.total_findings > 0:
            active_agent_count += 1
    print("-" * 65)

    total_agent_findings = sum(a.total_findings for a in agent_status)
    print(f"\nTotal Agent Findings: {total_agent_findings}")
    print(f"Agents with Findings: {active_agent_count} / {len(agent_status)}")
    print(f"Correlated Incidents: {dash_summary.metrics.unique_correlated_incidents}")
    print(f"AI Analyses Metric: {dash_summary.metrics.correlation_matches}")

    # Inspect each Agent Finding created
    all_findings = db.query(AgentFinding).all()
    print(f"\nBreakdown of {len(all_findings)} Individual Agent Findings in DB:")
    for f in all_findings[:15]:
        print(f"  [{f.agent_name}] {f.title} (Severity: {f.severity}, Conf: {f.confidence})")

    # Verify critical agents produced findings based on the attacks:
    auth_findings = db.query(AgentFinding).filter(AgentFinding.agent_name == "Authentication Agent").count()
    net_findings = db.query(AgentFinding).filter(AgentFinding.agent_name == "Network Monitoring Agent").count()
    ti_findings = db.query(AgentFinding).filter(AgentFinding.agent_name == "Threat Intelligence Agent").count()
    anom_findings = db.query(AgentFinding).filter(AgentFinding.agent_name == "Anomaly Detection Agent").count()
    corr_findings = db.query(AgentFinding).filter(AgentFinding.agent_name == "Correlation Agent").count()
    path_findings = db.query(AgentFinding).filter(AgentFinding.agent_name == "Attack-Path Analysis Agent").count()
    inv_findings = db.query(AgentFinding).filter(AgentFinding.agent_name == "Investigation Agent").count()
    resp_findings = db.query(AgentFinding).filter(AgentFinding.agent_name == "Response Agent").count()

    print("\nVerification Checks:")
    print(f"  Authentication Agent findings: {auth_findings} (Expected > 0): {'PASS' if auth_findings > 0 else 'FAIL'}")
    print(f"  Network Monitoring Agent findings: {net_findings} (Expected > 0): {'PASS' if net_findings > 0 else 'FAIL'}")
    print(f"  Threat Intelligence Agent findings: {ti_findings} (Expected > 0): {'PASS' if ti_findings > 0 else 'FAIL'}")
    print(f"  Anomaly Detection Agent findings: {anom_findings} (Expected > 0): {'PASS' if anom_findings > 0 else 'FAIL'}")
    print(f"  Correlation Agent findings: {corr_findings} (Expected > 0): {'PASS' if corr_findings > 0 else 'FAIL'}")
    print(f"  Attack-Path Agent findings: {path_findings} (Expected > 0): {'PASS' if path_findings > 0 else 'FAIL'}")
    print(f"  Investigation Agent findings: {inv_findings} (Expected > 0): {'PASS' if inv_findings > 0 else 'FAIL'}")
    print(f"  Response Agent findings: {resp_findings} (Expected > 0): {'PASS' if resp_findings > 0 else 'FAIL'}")

    assert auth_findings > 0, "Authentication Agent should have recorded findings for brute force attack!"
    assert net_findings > 0, "Network Monitoring Agent should have recorded findings for port sweep!"
    assert ti_findings > 0, "Threat Intelligence Agent should have recorded findings for known adversary IPs!"
    assert anom_findings > 0, "Anomaly Detection Agent should have flagged behavioral outlier!"
    assert corr_findings > 0, "Correlation Agent should have correlated multi-domain attack findings!"
    assert path_findings > 0, "Attack-Path Agent should have mapped the attack topology!"
    assert inv_findings > 0, "Investigation Agent should have answered the 8 questions!"
    assert resp_findings > 0, "Response Agent should have formulated containment actions!"

    # Clean up at the end so database remains in pristine zero-state
    print("\n[Phase 4] Resetting Database Back to Clean Initial Zero-State for Lab Use...")
    db.query(IncidentAudit).delete()
    db.query(IncidentFinding).delete()
    db.query(IncidentEvent).delete()
    db.query(ResponseAction).delete()
    db.query(VerificationResult).delete()
    db.query(DetectionFinding).delete()
    db.query(Incident).delete()
    db.query(AgentFinding).delete()
    db.query(AgentExecution).delete()
    db.query(SecurityEvent).delete()
    db.commit()
    print("Database cleanly reset: Events: 0, Findings: 0, Incidents: 0.")

    print("\n==================================================================")
    print(" ALL TESTS PASSED SUCCESSFULLY! AGENT COUNTS WORK END-TO-END! ")
    print("==================================================================")

if __name__ == '__main__':
    run_test()
