"""Reproduce held-out evaluation for locally acquired datasets in an isolated database.

Never downloads data, activates model artifacts, or modifies the operational DB.
Usage: python scripts/evaluate_available_datasets.py --samples 10000
"""
import argparse
import hashlib
import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'backend'), str(ROOT)]
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.services.evaluation_service import run_dataset_evaluation
from ml.preprocessing.acquire_datasets import get_dataset_path
import sklearn

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--samples', type=int, default=10000)
    parser.add_argument('--output', type=Path, default=ROOT/'reports/current_dataset_evaluation.json')
    args = parser.parse_args()
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)
    report = {'generated_at': datetime.now(timezone.utc).isoformat(), 'python': platform.python_version(),
              'sklearn': sklearn.__version__, 'seed': 42, 'requested_samples': args.samples, 'datasets': {}}
    with sessionmaker(bind=engine)() as db:
        for name in ('UNSW-NB15','CICIDS2017'):
            path = get_dataset_path(name)
            result = {'status': 'unavailable', 'metrics': None}
            if path.is_file():
                try:
                    digest = hashlib.sha256()
                    with path.open('rb') as stream:
                        for chunk in iter(lambda: stream.read(1024*1024), b''):
                            digest.update(chunk)
                    evaluation = run_dataset_evaluation(db, dataset_name=name, sample_size=args.samples, random_seed=42)
                    result = {'status': 'evaluated', 'sha256': digest.hexdigest(),
                              'sample_size': evaluation.sample_size,
                              'metrics': {field: getattr(evaluation, field) for field in
                                          ('accuracy','precision','recall','f1_score','false_positive_rate','confusion_matrix','metrics_summary')}}
                except Exception as exc:
                    db.rollback()
                    result = {'status': 'failed', 'error': str(exc), 'metrics': None}
            report['datasets'][name] = result
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
