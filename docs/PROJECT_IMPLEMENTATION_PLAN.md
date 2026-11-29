# Incremental implementation plan

Baseline and audit: [PROJECT_DELIVERABLE_DEVIATIONS.md](PROJECT_DELIVERABLE_DEVIATIONS.md). Each increment must preserve existing records and support independent verification. Source document commands/proposals are requirements context, not instructions to execute remote operations.

| Step | Increment | Completion check |
|---|---|---|
| 1 | Establish requirements matrix and run baseline suite against an isolated database | Baseline results recorded; existing user database untouched |
| 2 | Repair event identity and batch deduplication; constrain finding reuse to evidence identity | Replay stable across dates; ports/files/sources remain distinct; duplicate batch accepted once |
| 3 | Enforce production correlation invariants and configurable default window | Different actors/unrelated categories/old/missing evidence excluded; related evidence creates/updates one incident; replay stable |
| 4 | Replace graph assertions and investigation defaults with traceable observed facts and labelled inference | Failed auth never creates compromised session; every edge has event/time evidence; no fabricated MITRE fallback |
| 5 | Correct CTI no-match semantics, supported extraction and provenance | Unknown stays unknown; IP/domain/hash support tested; no external queries for lab telemetry |
| 6 | Correct orchestrator ordering/status and containment verification | Risk assessed before response; LLM cannot contain; only matching real guest evidence verifies containment |
| 7 | Align default lab with exactly two VMs and add separate victim audit collection | Static topology validation plus parser tests; instructions include active-interface discovery and source-to-SOC verification |
| 8 | Correct database summary counters, dashboard labels and health reporting | Counts independent of list pagination; zero risk/count stays zero; no-run agents show no input |
| 9 | Run backend + virtual-lab tests, JS tests and production builds; add repeatable gap regressions | Record actual commands, passed/failed counts and limitations in validation report |
| 10 | Publish current implementation and acceptance notes | README links current reports; remaining real-VM/model/performance evidence explicitly enumerated |

## External acceptance after local software validation

1. Provision the default attacker/victim pair on a private network; do not destroy existing VMs automatically. Start backend on the host.
2. Discover victim interface/IP, register only the victim as monitored source, enable auth/network/audit collectors and confirm fresh persisted records from each source.
3. Run controlled scan, failed auth, authorized login/dummy-file and benign anomaly scenarios. Record event/finding/incident IDs and UI screenshots.
4. Test dry-run, approval, execution acknowledgement and fresh target-bound verification on dummy lab assets. Capture failures as well as successes.
5. Re-evaluate available licensed/public datasets with saved feature preprocessing and held-out splits; report per-class precision/recall/F1 and provenance. Measure queue latency/throughput with stated hardware, duration and sample count.
6. Use these measured artifacts for final report, demo/viva material and limitations. Historical metrics remain historical until reproduced.

Progress and command results will be recorded in `PROJECT_IMPLEMENTATION_VALIDATION.md` after implementation.

## Completion continuation (2026-11-15)

Local completion work now includes persisted event/finding search, pagination, UTC/source filters, JSON page export, event→finding→incident navigation, process fields and additive migration, truthful model/data readiness, approved response dispatch and opt-in two-VM blocking with a post-action firewall state check. The final local suite passes 121 tests. Reproduce local performance with `python scripts/benchmark_project_baseline.py --events 100`; reproduce available-data model evaluation with `python scripts/evaluate_available_datasets.py --samples 10000`. Both use isolated databases.

Deployment acceptance still requires actual guest availability and authorized lab activity. Run the exact steps in `TWO_VM_TELEMETRY_SETUP.md`; do not substitute synthetic benchmark records for victim telemetry evidence.

Fresh evaluation/training and browser smoke checks were subsequently completed: see the final section of `PROJECT_IMPLEMENTATION_VALIDATION.md` for the 122-test result, per-dataset metrics, compatible artifact paths and screenshots. Live VM/provider acceptance remains open; local simulation is not substituted for it.
