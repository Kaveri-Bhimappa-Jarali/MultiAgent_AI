"""Regression checks for the supplied updated deliverables baseline."""
import importlib.util
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models.event import SecurityEvent
from app.models.agent import AgentFinding
from app.models.incident import Incident, IncidentEvent
from app.agents.base import BaseAgent
from app.agents.correlation_agent import CorrelationAgent
from app.agents.attack_path_agent import AttackPathAgent
from app.agents.investigation_agent import InvestigationAgent
from app.schemas.event import SecurityEventCreate
from app.services.ingestion_service import generate_event_id, normalize_and_ingest_events
from app.services.threat_intel_service import lookup_indicator


@pytest.fixture
def db():
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, autoflush=False)() as session:
        yield session
    engine.dispose()


def test_event_identity_preserves_ports_files_and_source(db):
    base = SecurityEventCreate(event_type='network_connection', source_ip='10.0.0.1',
                               timestamp=datetime(2026, 11, 15, tzinfo=timezone.utc))
    identity = generate_event_id(base)
    assert identity == generate_event_id(base.model_copy())
    for update in ({'destination_port': 22}, {'file_path': '/tmp/a'}, {'source_identifier': 'victim:audit'}):
        assert generate_event_id(base.model_copy(update=update)) != identity
    result, saved = normalize_and_ingest_events(db, [base, base], auto_queue=False)
    assert (result.accepted, result.duplicates_skipped, len(saved)) == (1, 1, 1)


def test_same_title_different_evidence_is_not_deduplicated(db):
    agent = BaseAgent(db)
    kwargs = dict(title='Shared title', severity='HIGH', confidence=.5,
                  description='test', evidence={}, recommendations=[])
    first = agent.record_finding(**kwargs, source_event_ids=['E1'])
    second = agent.record_finding(**kwargs, source_event_ids=['E2'])
    replay = agent.record_finding(**kwargs, source_event_ids=['E1'])
    assert first.finding_id != second.finding_id
    assert replay.finding_id == first.finding_id


@pytest.mark.parametrize('case', ['different_actors', 'old_events', 'missing_events', 'unrelated_types'])
def test_persisted_findings_require_related_real_evidence(db, case):
    now = datetime.now(timezone.utc)
    for i in range(2):
        eid = f'E{i}'
        source = f'10.0.0.{i+1}' if case == 'different_actors' else '10.0.0.1'
        if case != 'missing_events':
            db.add(SecurityEvent(event_id=eid, timestamp=now - timedelta(seconds=600*i if case == 'old_events' else i),
                                 event_type='dns_query' if case == 'unrelated_types' else ('authentication' if i else 'network_connection'),
                                 host='victim', source_ip=source, severity='HIGH'))
        db.add(AgentFinding(finding_id=f'F{i}', run_id='R', agent_name='Authentication Agent' if i else 'Network Monitoring Agent',
                            title=f'Finding {i}', description='test', severity='HIGH', confidence=.5,
                            evidence={'host': 'victim', 'source_ip': source}, source_event_ids=[eid]))
    db.commit()
    result = CorrelationAgent(db).analyze({})
    assert result['incidents_created'] == 0
    assert db.query(Incident).count() == 0


def test_failed_auth_graph_and_report_do_not_invent_compromise(db):
    now = datetime.now(timezone.utc)
    incident = Incident(incident_id='I1', title='Review', first_seen=now, last_seen=now)
    db.add(incident)
    for i in range(2):
        db.add(SecurityEvent(event_id=f'E{i}', timestamp=now+timedelta(seconds=i), event_type='authentication',
                             host='victim', username='dummy', source_ip='10.0.0.1', file_action='FAILED'))
    db.commit()
    for i in range(2):
        db.add(IncidentEvent(incident_id='I1', event_id=f'E{i}', sequence_order=i))
    db.commit()
    graph = AttackPathAgent(db).analyze({'incident_id': 'I1'})['graph']
    assert all(n['status'] == 'observed' for n in graph['nodes'])
    assert all(e['event_ids'] and e['timestamps'] and e['confidence'] is None for e in graph['edges'])
    assert not any(e['relation'] == 'controls_session' for e in graph['edges'])
    report = InvestigationAgent(db).analyze({'incident_id': 'I1'})['ai_summary']
    assert report['which_techniques_were_observed'] == []
    assert [e['event_id'] for e in report['timeline']] == ['E0', 'E1']
    assert report['inferences'] == []


def test_private_no_match_is_unknown(db):
    lookup = lookup_indicator(db, '172.24.0.5')
    assert lookup.risk_level == 'UNKNOWN'
    assert lookup.reputation_score is None
    assert lookup.lookup_time is not None


def test_audit_execve_preserves_process_evidence():
    path = Path(__file__).resolve().parents[2] / 'virtual-lab/guest-agent/audit_parser.py'
    spec = importlib.util.spec_from_file_location('soc_audit_parser', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    parser = module.AuditParser('victim')
    assert parser.feed('type=SYSCALL msg=audit(1794700000.123:42): pid=12 ppid=2 auid=1000 exe="/usr/bin/id" success=yes') == []
    assert parser.feed('type=EXECVE msg=audit(1794700000.123:42): argc=1 a0="id"') == []
    event = parser.feed('type=EOE msg=audit(1794700000.123:42):')[0]
    assert event['event_type'] == 'process_execution'
    assert event['command_line'] == 'id'
    assert json.loads(event['raw_payload'])['ppid'] == '2'
    assert parser.flush() == []


def test_verification_rejects_demo_and_other_guest_block_evidence(db):
    from app.models.response import ResponseAction
    from app.models.vm_node import VMAction
    from app.services.verification_service import create_and_run_verification
    now = datetime.now(timezone.utc)
    db.add(Incident(incident_id='VERIFY-I', title='Review', first_seen=now, last_seen=now))
    db.commit()
    db.add(VMAction(action_id='VM-A', incident_id='VERIFY-I', vm_id='victim',
                    action_type='BLOCK_IP', target_value='10.0.0.2', command_to_run='lab action',
                    status='EXECUTED_ON_VM', executed_at=now))
    db.add(ResponseAction(action_id='A', incident_id='VERIFY-I', action_type='BLOCK_IP',
                          target_type='IP', target_value='10.0.0.2', reason='Test', expected_effect='Block',
                          is_dry_run=False, status='EXECUTED', execution_result={'vm_action_id': 'VM-A'}))
    db.add(SecurityEvent(event_id='DEMO-DROP', timestamp=now+timedelta(seconds=1),
                          event_type='network_connection', source_ip='10.0.0.2', file_action='DROP',
                          is_simulated=True, source_type='VM_ENDPOINT', source_identifier='victim:packet'))
    db.add(SecurityEvent(event_id='OTHER-DROP', timestamp=now+timedelta(seconds=1),
                          event_type='network_connection', source_ip='10.0.0.2', file_action='DROP',
                          is_simulated=False, source_type='VM_ENDPOINT', source_identifier='other:packet'))
    db.commit()
    result = create_and_run_verification(db, 'A', 'VERIFY-I')
    assert result.verification_status == 'PENDING_VERIFICATION'
    db.add(SecurityEvent(event_id='REAL-DROP', timestamp=now+timedelta(seconds=2),
                          event_type='network_connection', source_ip='10.0.0.2', file_action='DROP',
                          is_simulated=False, source_type='VM_ENDPOINT', source_identifier='victim:packet'))
    db.commit()
    assert create_and_run_verification(db, 'A', 'VERIFY-I').verification_status == 'VERIFIED'


def test_llm_cannot_execute_or_contain(db, monkeypatch):
    from app.services import llm_service
    from app.models.response import ResponseAction
    from app.config import settings
    now = datetime.now(timezone.utc)
    incident = Incident(incident_id='LLM-I', title='Review', risk_score=99, severity='CRITICAL', first_seen=now, last_seen=now)
    event = SecurityEvent(event_id='LLM-E', timestamp=now, event_type='authentication', source_ip='10.0.0.2')
    db.add_all([incident, event])
    db.commit()
    monkeypatch.setattr(settings, 'LLM_PROVIDER', 'gemini')
    monkeypatch.setattr(llm_service, '_call_gemini_api', lambda _: {
        'verdict': 'CONFIRMED_ATTACK', 'confidence': 1.0, 'severity': 'CRITICAL',
        'attack_type': 'test', 'summary': 'test', 'recommended_action': 'BLOCK_IP',
        'target_value': '10.0.0.2', 'autonomous_action_recommended': True})
    result = llm_service.analyze_threat_findings(db, [], event, incident)
    action = db.query(ResponseAction).one()
    assert action.status == 'PENDING_APPROVAL'
    assert action.requires_approval and action.is_dry_run
    assert result['response_status'] == 'AWAITING_ANALYST_APPROVAL'
    assert incident.status != 'CONTAINED'


def test_process_contract_migration_is_additive_and_repeatable():
    from sqlalchemy import text, inspect
    from app.services.database_migrations import ensure_schema_migrations
    engine = create_engine('sqlite:///:memory:')
    with engine.begin() as conn:
        conn.execute(text('CREATE TABLE security_events (id INTEGER PRIMARY KEY, event_id VARCHAR(64))'))
        conn.execute(text("INSERT INTO security_events (event_id) VALUES ('KEEP')"))
    ensure_schema_migrations(engine)
    ensure_schema_migrations(engine)
    assert {'process_id', 'parent_process_id', 'normalized_fields'} <= {c['name'] for c in inspect(engine).get_columns('security_events')}
    with engine.connect() as conn:
        assert conn.execute(text('SELECT event_id FROM security_events')).scalar_one() == 'KEEP'
    engine.dispose()


def test_live_ml_rejects_mostly_imputed_flow(monkeypatch):
    from app.services import dataset_pipeline
    monkeypatch.setattr(dataset_pipeline, 'load_persisted_classifier', lambda: (
        object(), object(), ['one','two','three','four'], {}, {'model_version':'test'}))
    result = dataset_pipeline.run_realtime_flow_inference({'one': 1})
    assert result['ml_evaluated'] is False
    assert result['observed_feature_fraction'] == .25
