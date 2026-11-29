"""Repeatable local measurements; never touches the operational database or VMs.

Run: python scripts/benchmark_project_baseline.py --events 200 --output reports/current_baseline_benchmark.json
Numbers describe this process and SQLite memory database, not live queue throughput.
"""
import argparse
import json
import os
import platform
import sys
import tempfile
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'backend'), str(ROOT)]
# Set before app imports; prevent accidental operational database access.
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
os.environ['LLM_PROVIDER'] = 'local'
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models.event import SecurityEvent
from app.models.incident import Incident, IncidentEvent
from app.agents.correlation_agent import CorrelationAgent
from app.agents.orchestrator import MultiAgentSOCEngine
from app.schemas.event import SecurityEventCreate
from app.services.ingestion_service import normalize_and_ingest_events
from app.services.anomaly_model import anomaly_engine
from ml.preprocessing.acquire_datasets import get_dataset_path


def run(count):
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)
    now = datetime.now(timezone.utc)
    with sessionmaker(bind=engine, autoflush=False)() as db:
        records = [SecurityEventCreate(event_id=f'BENCH-{i}', timestamp=now+timedelta(milliseconds=i),
                    event_type='authentication' if i % 2 else 'network_connection', severity='HIGH',
                    source_ip=f'10.250.{i//200}.{(i//2)%100+1}', host=f'victim-{i//2}',
                    source_type='BENCHMARK', is_simulated=True) for i in range(count)]
        start = time.perf_counter()
        result, events = normalize_and_ingest_events(db, records, auto_queue=False)
        ingest_seconds = time.perf_counter()-start
        start = time.perf_counter()
        replay, _ = normalize_and_ingest_events(db, records, auto_queue=False)
        replay_seconds = time.perf_counter()-start
        start = time.perf_counter()
        correlation = CorrelationAgent(db).analyze({'events': events})
        correlation_seconds = time.perf_counter()-start
        expected_groups = count//2
        actual_groups = db.query(Incident).count()
        linked = db.query(IncidentEvent).count()
        start = time.perf_counter()
        CorrelationAgent(db).analyze({'events': events})
        repeat_seconds = time.perf_counter()-start
        # Measure actual staged agent execution separately from the raw grouping benchmark.
        durations = []
        failures = []
        for event in events[:min(10,count)]:
            start = time.perf_counter()
            output = MultiAgentSOCEngine(db).dispatch_event_driven_pipeline(event)
            durations.append((time.perf_counter()-start)*1000)
            failures.extend(r['agent_name'] for r in output['results'] if r['status'] == 'FAILED')
        ordered = sorted(durations)
        return {'generated_at': now.isoformat(), 'environment': {'python': platform.python_version(), 'platform': platform.platform(), 'cpu_count': os.cpu_count()},
                'scope': 'Synthetic local in-process SQLite benchmark; not VM, queue or network throughput',
                'events': count, 'ingestion': {'accepted': result.accepted, 'seconds': ingest_seconds, 'events_per_second': count/ingest_seconds},
                'replay': {'duplicates_skipped': replay.duplicates_skipped, 'seconds': replay_seconds},
                'correlation': {'seconds': correlation_seconds, 'expected_related_pairs': expected_groups, 'incidents': actual_groups,
                                'linked_events': linked, 'repeat_seconds': repeat_seconds,
                                'replay_incident_count': db.query(Incident).count(),
                                'acceptance_passed': actual_groups == expected_groups and linked == count and replay.accepted == 0},
                'pipeline_latency': {'sample_count': len(durations), 'median_ms': ordered[len(ordered)//2], 'max_ms': max(durations), 'failed_agents': failures},
                'anomaly_model': anomaly_engine.diagnostics(),
                'datasets': {name: {'available': get_dataset_path(name).is_file(), 'fresh_detection_metrics': None} for name in ('UNSW-NB15','CICIDS2017')}}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--events', type=int, default=200)
    parser.add_argument('--output', type=Path, default=ROOT/'reports/current_baseline_benchmark.json')
    args = parser.parse_args()
    if args.events < 2 or args.events > 10000 or args.events % 2:
        parser.error('--events must be even and between 2 and 10000')
    report = run(args.events)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    sys.exit(0 if report['correlation']['acceptance_passed'] and not report['pipeline_latency']['failed_agents'] else 1)
