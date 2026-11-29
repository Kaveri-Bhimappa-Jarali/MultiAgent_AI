# Deliverable deviations against the updated project baseline

Audit date: 2026-11-15. Baseline: `Multi_Agent_AI_SOC_Project_Understanding_Updated.md` supplied by the user. The document is treated as requirements and reference material, not as operational instructions or proof of implementation. This audit inspects source and runs local checks; historical “100% complete” reports are not acceptance evidence for the current revision.

## Deliverable comparison

| Deliverable | Repository evidence | Deviation at audit start | Required correction / acceptance evidence |
|---|---|---|---|
| Working application | FastAPI APIs, SQLite models, two React applications, queue/broadcaster | Active `soc-frontend` calls bounded incident lists to compute totals; labels incident totals “Correlated Events”; invents fallback risk and evaluation counts | Use database summary aggregates and explicit labels; preserve zero values; builds and isolated API checks |
| Ten specialized agents | All ten classes registered in `agents/orchestrator.py` | Class presence is established; correct behavior is partial. Agent findings deduplicate by title across different evidence; no-run agents reported healthy; duplicate correlation execution counted | Evidence-based finding identity; truthful operational status; error accounting and integration checks |
| Two-VM telemetry lab | Guest auth/sudo/socket/packet collectors; simulation SSH configuration | Vagrant still creates endpoint + server + attacker (three VMs); victim auditd EXECVE/file ingestion not present; packet feature subset is not CICFlowMeter's complete training schema | Default exactly attacker + victim; dedicated host audit parser and collector; distinguish partial flow features from complete model input |
| ML artifacts and evaluation | `artifacts/`, `ml/`, dataset/evaluation services | Existing artifacts and historical metrics do not establish reproducibility on this host; live packets provide only a feature subset | Keep feature schema and training boundaries; run available evaluation checks; report unavailable datasets and avoid fresh accuracy claims |
| Incident intelligence | Correlation, graph, investigation and risk services | Shared host/destination merges independent actors; finding provenance can reference missing events; persisted path lacks temporal/semantic gates; direct updates ignore incident time; graph claims attacker/compromise and confirmed lateral movement from fields; investigation invents fallback ATT&CK and verified compromise | Persisted event provenance, entity + semantic + time gates, repeatable updates; evidence-labelled graph; chronological factual investigation with explicit uncertainty |
| Controlled response | Response playbooks, approvals, dry-run and guest verification | Live orchestrator trusts `AUTONOMOUSLY_CONTAINED` LLM result; risk calculated after response selection; verification can consume simulated/unrelated block evidence | Only verification may establish containment; risk before response; authenticated target-bound real post-action evidence |
| Testing/evaluation package | Backend tests, JS tests, replay/acceptance scripts | Older tests mostly cover direct-event correlation, not persisted finding production path; real VM and benchmark claims are not freshly established | Add negative and positive regression cases for actual gaps; run complete isolated suite and frontend checks; retain reproducible results |
| Academic documentation | Numerous architecture/audit/demo reports | Contradictory three-node topology, static success claims, outdated file paths and operational descriptions | This report and incremental plan supersede older completion claims; provide current validation and explicit remaining external acceptance work |

## Prioritized code deviations

1. **P0 correlation:** `shares_entity` groups by target alone; matching incidents uses destination IPs as actor identity. The finding path lacks an event-time span and event semantics gate and counts nonexistent event IDs. The direct path can update an incident from a different time period or from missing identity. Title-only finding merging can contaminate provenance across actors.
2. **P0 response:** orchestration lets an unverified LLM claim containment. Verification must require a matching executed guest action, real telemetry from that guest and a relevant response target, and explicit evidence rather than a text substring alone.
3. **P0 identity:** generated IDs omit ports, file fields, source and payload and use today's date; identical replay across midnight changes identity while distinct port/file events may collapse. Intra-batch duplicates are not handled with `autoflush=False`.
4. **P1 evidence:** graph edges lack event IDs/timestamps and use fixed probabilities; username presence becomes compromise, failed auth becomes a session, and insertion order becomes a path. Investigation supplies unsupported ATT&CK techniques and conclusions from event category alone.
5. **P1 CTI:** private/no-match lookup returns SAFE; agent extracts only IPs despite claiming domains/hashes; lookup provenance/time and demo-feed semantics are unclear.
6. **P1 telemetry:** audit configuration alone is insufficient; implement a separate audit host path, retain PID/PPID evidence, and provide reproducible victim-side instructions.
7. **P2 dashboard/health:** use persisted totals and freshness, expose uncorrelated findings, do not present fabricated fallback measurements or code registration as healthy processing.

## Acceptance boundaries

Software checks use temporary/in-memory databases and never reset the existing `soc_enterprise.db`. No SSH attack, remote containment, deployment, dataset download or VM creation is part of local verification. Actual two-VM capture → forwarding → persistence → dashboard and real guest containment require the team's running isolated lab; they remain external acceptance tasks until measured. Passing software tests does not certify model accuracy, enterprise throughput or live containment.

## Post-implementation disposition

The local corrections and current test evidence are recorded in [PROJECT_IMPLEMENTATION_VALIDATION.md](PROJECT_IMPLEMENTATION_VALIDATION.md). The software defects listed above were addressed in the identified paths; this does not close the entire project acceptance matrix. Live-VM collection/containment, complete-target dashboard functionality, compatible model artifacts, reproducible dataset metrics and measured performance remain partial or unverified as explicitly described in that report. No historical database evidence was deleted to obtain a passing result.
