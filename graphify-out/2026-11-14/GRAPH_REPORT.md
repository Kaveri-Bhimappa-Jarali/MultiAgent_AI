# Graph Report - kaveri2  (2026-11-14)

## Corpus Check
- 264 files · ~171,973 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 42 file(s) not represented in the graph (top: .joblib 12, (none) 6, .csv 6)

## Summary
- 1756 nodes · 5031 edges · 108 communities (74 shown, 34 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 453 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0bd51973`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Agent Orchestration & Analysis
- run_realtime_flow_inference
- analytics_service.py
- log_audit_entry
- App.jsx
- SimulationService
- ResponseAction
- Frontend Dependencies
- get_dashboard_summary
- Frontend Dependencies (2)
- incidents.py
- time
- train_and_evaluate_model
- CollectorManager
- test_correlation_agent.py
- responses.py
- test_soc_core.py
- vm_service.py
- Agent Orchestration & Analysis (5)
- CorrelationAgent
- ref_react_router_dom
- LiveDemoStreamCollector
- Machine Learning & Telemetry Pipeline (4)
- Threat Detection & Rules (2)
- tsconfig.json / compilerOptions
- subprocess
- ref_react
- BroadcasterService / .broadcast()
- test_run_local_virtual_nodes.py / FakePr
- Multi-Agent AI Security Operations Center (SOC) for Real-Time Threat Detection
- 2. Step-by-Step Installation
- AnomalyDetectionEngine
- llm_service.py
- Security Event Pipeline
- test_realtime_pipeline.py
- start_vm_tunnel.sh / start_vm_tunnel.sh 
- datetime
- demo_service.py
- Project Context: Multi-Agent AI Security Operations Center (SOC)
- KNOWN LIMITATIONS & ENVIRONMENTAL CONSTRAINTS
- KNOWN LIMITATIONS & ENVIRONMENTAL CONSTRAINTS
- control_demo_stream
- api/evaluation.py
- main.py
- Correlation.jsx
- Running the Multi-Agent AI SOC Platform
- detections.py
- Cybersecurity Dataset and Training Audit: Multi-Agent AI SOC
- ref_lucide_react
- schemas/__init__.py
- SDMCET VII SEMESTER MAJOR PROJECT — FINAL SYNOPSIS COMPLIANCE & ACCEPTANCE REPORT
- Scenario A: SSH Authentication Brute-Force Attack
- 1. Synopsis Requirement Acceptance Checklist
- FINAL PROJECT ACCEPTANCE CHECKLIST
- get_system_and_data_sources_health
- intelligence.py
- SecurityEvent
- 3. Verified Implementations & Reproducibility
- SecurityEventCreate
- 2. Detailed Test Results & Outputs
- 2. Step-by-Step Deployment Runbook
- 2. Detailed Test Results & Outputs
- test_analytics_and_health.py
- MultiAgentPipeline.jsx
- 3. Useful Functionality Acquired from Reference Repository
- VirtualLab.jsx
- Guest Telemetry Collector Daemon Setup Guide
- DATA AND MODEL FLOW ARCHITECTURE
- os
- report_service.py
- test_virtual_lab.py
- config.py
- request
- 2. Detailed Verification Test Suites
- FINAL REAL-TIME IMPLEMENTATION VERIFICATION AND ACCEPTANCE REPORT
- FileWatcherCollector
- api/auth.py
- sys
- get_soc_analytics
- test_queue_processing_persists_distinct_processing_time
- get_agents_status
- Virtual Enterprise Network Architecture & Lab Topology
- get_audit_logs
- PROJECT STRUCTURE DOCUMENTATION
- typing
- SYNOPSIS_COMPLIANCE_MATRIX.md
- 2. In-Depth Cross-Questioning of Each Model
- NetworkFlowSniffer
- run_local_virtual_nodes.py
- update_policies

## God Nodes (most connected - your core abstractions)
1. `SecurityEvent` - 88 edges
2. `Incident` - 61 edges
3. `ResponseAction` - 50 edges
4. `SecurityEventCreate` - 41 edges
5. `MultiAgentSOCEngine` - 40 edges
6. `Button()` - 35 edges
7. `Badge()` - 34 edges
8. `normalize_and_ingest_events()` - 33 edges
9. `User` - 32 edges
10. `run_phase10_verification()` - 31 edges

## Surprising Connections (you probably didn't know these)
- `1.3 Multi-Agent SOC Architecture (All 10 Agents)` --references--> `MultiAgentSOCEngine`  [INFERRED]
  docs/FINAL_ACCEPTANCE_CHECKLIST.md → backend/app/agents/orchestrator.py
- `1.3 Multi-Agent SOC Architecture (All 10 Agents)` --references--> `MultiAgentSOCEngine`  [INFERRED]
  FINAL_ACCEPTANCE_CHECKLIST.md → backend/app/agents/orchestrator.py
- `3. Real-Time Telemetry & Collector Architecture` --references--> `CollectorManager`  [INFERRED]
  docs/DATA_AND_MODEL_FLOW.md → backend/app/services/collectors/collector_manager.py
- `5.2 Enterprise Production Upgrade Path` --references--> `RealtimeEventQueue`  [INFERRED]
  docs/KNOWN_LIMITATIONS.md → backend/app/services/event_queue.py
- `5.2 Enterprise Production Upgrade Path` --references--> `RealtimeEventQueue`  [INFERRED]
  KNOWN_LIMITATIONS.md → backend/app/services/event_queue.py

## Import Cycles
- None detected.

## Communities (108 total, 34 thin omitted)

### Community 0 - "Agent Orchestration & Analysis"
Cohesion: 0.05
Nodes (96): api, getAuthHeaders(), request(), App(), ProtectedRoute(), AttackPathGraph(), AttackPathGraphProps, MetricCardProps (+88 more)

### Community 1 - "run_realtime_flow_inference"
Cohesion: 0.14
Nodes (11): trigger_agent_execution(), extract_flow_features_from_event(), run_realtime_flow_inference(), evaluate_event_with_rolling_window(), 2.2 Real-Time Online Inference Flow, Live Ingestion Flow, 2. Requirement-by-Requirement Synopsis Compliance Matrix, 5. Bugs Found During Audit & Fixes Applied (+3 more)

### Community 2 - "analytics_service.py"
Cohesion: 0.19
Nodes (8): UTCDateTime, get_analytics_report(), get_ingestion_cumulative_stats(), get_system_and_sources_health(), ensure_utc(), format_ist(), utc_isoformat(), test_utc_timestamp_normalization_and_ist_format()

### Community 3 - "log_audit_entry"
Cohesion: 0.24
Nodes (8): log_audit_entry(), approve_response_action(), execute_response_action(), rollback_response_action(), simulate_response_action(), create_and_run_verification(), create_simulation_verification(), _new_verification()

### Community 4 - "App.jsx"
Cohesion: 0.18
Nodes (21): api, App(), AttackPathGraph(), DashboardLayout(), Badge(), Button(), Modal(), AGENT_METADATA (+13 more)

### Community 5 - "SimulationService"
Cohesion: 0.05
Nodes (19): get_simulation_execution(), get_simulation_status(), get_supported_scenarios(), launch_simulation(), list_simulation_executions(), stop_simulation(), AttackSimulationExecution, SimulationConnectivityStatus (+11 more)

### Community 6 - "ResponseAction"
Cohesion: 0.23
Nodes (15): AuditLog, ResponseAction, VerificationResult, VMAction, VMNode, _create_action(), soar_client(), test_admin_approval_only_changes_approval_state() (+7 more)

### Community 7 - "Frontend Dependencies"
Cohesion: 0.06
Nodes (43): dependencies, clsx@^2.1.1, framer-motion@^14.9.0, lucide-react@^0.469.0, react@^18.3.1, react-dom@^18.3.1, react-router-dom@^6.28.1, recharts@^2.15.0 (+35 more)

### Community 8 - "get_dashboard_summary"
Cohesion: 0.32
Nodes (11): get_dashboard_summary(), lab_activity(), AgentHealthCard, AgentSummary, AttentionItem, CategoryCount, DashboardSummaryResponse, MetricSummary (+3 more)

### Community 9 - "Frontend Dependencies (2)"
Cohesion: 0.07
Nodes (36): dependencies, clsx@^2.1.1, framer-motion@^11.5.4, lucide-react@^0.441.0, react@^18.3.1, react-dom@^18.3.1, react-router-dom@^6.26.2, recharts@^2.12.7 (+28 more)

### Community 10 - "incidents.py"
Cohesion: 0.17
Nodes (15): add_incident_note(), get_correlation_detail(), get_incident_detail(), list_correlations(), list_incidents(), trigger_incident_investigation(), update_incident_status(), AgentFinding (+7 more)

### Community 11 - "time"
Cohesion: 0.17
Nodes (10): frame(), test_observes_short_tcp_and_udp_but_excludes_other_peers(), download_file(), get_wheel_url(), main(), run_multi_stage_intrusion(), run_port_scan(), run_ssh_brute_force() (+2 more)

### Community 12 - "train_and_evaluate_model"
Cohesion: 0.10
Nodes (5): train_and_evaluate_pipeline(), B. Random Forest Classifier (Supervised Intrusion Classifier), CybersecurityPreprocessingPipeline, generate_visualizations(), train_and_evaluate_model()

### Community 14 - "test_correlation_agent.py"
Cohesion: 0.10
Nodes (6): _types_are_related(), _within_time_window(), _make_event(), _run_correlation(), TestCorrelationAgentScenarios, TestHelpers

### Community 15 - "responses.py"
Cohesion: 0.26
Nodes (15): allow_action(), approve_action(), deny_action(), execute_action(), get_response(), list_responses(), list_verifications(), _require_soc_admin() (+7 more)

### Community 16 - "test_soc_core.py"
Cohesion: 0.24
Nodes (6): create_access_token(), get_current_user(), get_password_hash(), seed_default_users(), verify_password(), db_session()

### Community 17 - "vm_service.py"
Cohesion: 0.15
Nodes (14): create_vm_action(), get_virtualization_diagnostics(), list_vm_nodes(), poll_pending_actions(), run_vm_scenario(), submit_action_result(), submit_vm_telemetry(), verify_vm_auth() (+6 more)

### Community 19 - "CorrelationAgent"
Cohesion: 0.14
Nodes (6): _cluster_events_by_entities(), find(), union(), CorrelationAgent, _determine_pivot_key(), _extract_entity_keys()

### Community 20 - "ref_react_router_dom"
Cohesion: 0.22
Nodes (10): ActivityChart(), CustomTooltip(), FILTERS, MetricCard(), RecentEvents(), makeSegmentPath(), polarToXY(), RiskGauge() (+2 more)

### Community 21 - "LiveDemoStreamCollector"
Cohesion: 0.17
Nodes (3): LiveDemoStreamCollector, test_stream_pause_resume_stop_and_duplicate_start(), test_stream_rejects_unknown_scenario_and_invalid_rate()

### Community 22 - "Machine Learning & Telemetry Pipeline (4)"
Cohesion: 0.19
Nodes (6): compute_file_sha256(), download_dataset(), get_dataset_path(), load_genuine_dataset(), validate_dataset_schema(), main()

### Community 23 - "Threat Detection & Rules (2)"
Cohesion: 0.16
Nodes (3): RealtimeEventQueue, 1.1 Backend Architecture & API Layer, 1.1 Backend Architecture & API Layer

### Community 24 - "tsconfig.json / compilerOptions"
Cohesion: 0.11
Nodes (17): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleResolution, noEmit (+9 more)

### Community 25 - "subprocess"
Cohesion: 0.29
Nodes (4): get_wheel_info(), main(), install(), install_portable_node()

### Community 26 - "ref_react"
Cohesion: 0.13
Nodes (17): mapBackendIncident(), LLMAnalysis(), DECISION_CARDS, RecommendedActions(), SEVERITY_LEVELS, SeverityCard(), SearchInput(), activityTimeSeries (+9 more)

### Community 28 - "test_run_local_virtual_nodes.py / FakePr"
Cohesion: 0.19
Nodes (5): FakeProcess, test_read_guest_output_reads_stdout_and_detects_real_ack(), test_runner_stops_started_process_when_later_start_fails(), test_start_guest_node_captures_text_output_and_merges_stderr(), fake_popen()

### Community 29 - "Multi-Agent AI Security Operations Center (SOC) for Real-Time Threat Detection"
Cohesion: 0.07
Nodes (28): 10. Contributors & Academic Defense Team, 1. Introduction & Overview, 1. Real-Time Command Center (`/dashboard`), 2. Key Features, 2. Live Threat Map & Dynamic Attack Graph (`/incidents/{id}`), 3. Forensic Investigation Console (`/incidents/{id}/investigation`), 3. System Architecture Overview, 4. SOAR Containment & Verification Center (`/responses`) (+20 more)

### Community 30 - "2. Step-by-Step Installation"
Cohesion: 0.07
Nodes (27): 1.1 Minimum & Recommended Hardware, 1.2 Required Software Packages, 1. System Requirements & Prerequisites, 2. Step-by-Step Installation, 3. Running the Application, 4. Default Login Credentials, 5. Post-Installation Verification & Testing, 6. Message Broker Configuration: In-Memory vs. Apache Kafka (+19 more)

### Community 32 - "llm_service.py"
Cohesion: 0.32
Nodes (3): analyze_threat_findings(), _call_gemini_api(), _local_cybersecurity_expert_reasoning()

### Community 33 - "Security Event Pipeline"
Cohesion: 0.36
Nodes (8): now_iso(), post_telemetry(), scenario_brute_force(), scenario_ddos(), scenario_exfiltration(), scenario_portscan(), scenario_ransomware(), send()

### Community 34 - "test_realtime_pipeline.py"
Cohesion: 0.17
Nodes (20): test_broadcaster_event_dispatch(), test_collector_manager_and_freshness_warnings(), test_duplicate_event_handling(), test_response_workflow_and_verification(), test_rolling_window_brute_force_detection(), test_anomaly_detection_model(), test_auth_and_seed_users(), test_multi_agent_pipeline_and_correlation() (+12 more)

### Community 44 - "datetime"
Cohesion: 0.15
Nodes (7): Settings, get_db(), set_sqlite_pragma(), AgentExecution, DetectionFinding, make_execution(), test_linkage_excludes_simulated_and_unrelated_traffic()

### Community 46 - "demo_service.py"
Cohesion: 0.19
Nodes (10): reset_lab(), trigger_scenario(), _queue_scenario_events(), reset_demo_lab(), run_scenario_1_brute_force(), run_scenario_2_network_scan(), run_scenario_3_account_compromise(), run_scenario_4_endpoint_malware() (+2 more)

### Community 47 - "Project Context: Multi-Agent AI Security Operations Center (SOC)"
Cohesion: 0.10
Nodes (20): 10. Automated Test Results & Verification, 11. Known Limitations & Environmental Constraints, 1. Project Identification & Metadata, 2. Problem Statement & System Purpose, 3. End-to-End Operational Lifecycle & Flow, 5.1 Dual-Layer Detection Model, 5.2 Authentic Dataset Provenance, 5.3 Leak-Free Preprocessing Pipeline (`ml/preprocessing/pipeline.py`) (+12 more)

### Community 48 - "KNOWN LIMITATIONS & ENVIRONMENTAL CONSTRAINTS"
Cohesion: 0.11
Nodes (18): 1.1 Technical Constraint Description, 1.2 Status & Academic Honesty Verdict, 1.3 Verified Workaround & Demonstration, 1.4 Workstation Requirements for Full Three-VM Lab, 1. Hardware Virtualization & Three-VM Virtual Lab Constraint, 2.1 Technical Constraint Description, 2.2 Mitigation, 2. Actual Guest Firewall Containment vs Simulated Dry-Run (+10 more)

### Community 49 - "KNOWN LIMITATIONS & ENVIRONMENTAL CONSTRAINTS"
Cohesion: 0.11
Nodes (18): 1.1 Technical Constraint Description, 1.2 Status & Academic Honesty Verdict, 1.3 Verified Workaround & Demonstration, 1.4 Workstation Requirements for Full Three-VM Lab, 1. Hardware Virtualization & Three-VM Virtual Lab Constraint, 2.1 Technical Constraint Description, 2.2 Mitigation, 2. Actual Guest Firewall Containment vs Simulated Dry-Run (+10 more)

### Community 50 - "control_demo_stream"
Cohesion: 0.33
Nodes (4): control_demo_stream(), toggle_collector(), test_stream_control_endpoint_lifecycle(), exercise_endpoint()

### Community 51 - "api/evaluation.py"
Cohesion: 0.21
Nodes (8): evaluate_dataset(), get_evaluation_run(), list_evaluation_runs(), EvaluationRun, DatasetEvaluationRequest, EvaluationRunResponse, Config, run_dataset_evaluation()

### Community 52 - "main.py"
Cohesion: 0.15
Nodes (9): websocket_endpoint(), global_websocket_endpoint(), healthcheck(), lifespan(), root(), ensure_event_processed_at_column(), ensure_incident_event_unique_constraint(), recalculate_incident_event_counts() (+1 more)

### Community 53 - "Correlation.jsx"
Cohesion: 0.24
Nodes (7): CorrelationGraph(), CorrelationResult(), Correlation(), deriveCorrelationData(), utcMilliseconds(), formatSocTimestamp(), formatter

### Community 54 - "Running the Multi-Agent AI SOC Platform"
Cohesion: 0.07
Nodes (28): Active dashboard, Command Centre graphs, Command Centre update stability, Connected cloud VM lab — 14 November 2026, Deployed files, Dynamic correlation evidence, Services, Simulation fixes and network collection (+20 more)

### Community 55 - "detections.py"
Cohesion: 0.17
Nodes (13): list_findings(), list_rules(), trigger_evaluation(), update_rule(), DetectionRule, DetectionFindingResponse, Config, DetectionRuleBase (+5 more)

### Community 56 - "Cybersecurity Dataset and Training Audit: Multi-Agent AI SOC"
Cohesion: 0.13
Nodes (14): 1. Required Benchmark Datasets Overview, 2. Dataset 1: UNSW-NB15 Provenance & Verification, 3. Dataset 2: CICIDS2017 Provenance & Verification, 4. Persisted Model Artifacts & Live Pipeline Integration, 5. Audit Conclusion, A. Official Metadata & Sources, A. Official Metadata & Sources, B. Local Authentic File Inspection (+6 more)

### Community 57 - "ref_lucide_react"
Cohesion: 0.29
Nodes (8): EventDetails(), CATEGORIES, EventTable(), STATUS_OPTIONS, mapBackendEvent(), useLiveEvents(), loadBackendEvents(), Events()

### Community 58 - "schemas/__init__.py"
Cohesion: 0.13
Nodes (18): AgentExecutionResponse, Config, AgentFindingResponse, Config, AgentRunRequest, AgentStatusItem, UTCBaseModel, IncidentBase (+10 more)

### Community 60 - "SDMCET VII SEMESTER MAJOR PROJECT — FINAL SYNOPSIS COMPLIANCE & ACCEPTANCE REPORT"
Cohesion: 0.14
Nodes (13): 1. Executive Summary & Verdict, 3. Dataset Provenance & Machine Learning Audit, 5. End-to-End Test Execution Summary, 6. How to Run the Application & Verify, 7. Faculty Presentation & Academic Defense Summary, A. Run Full Test Suites, Authentic Datasets Evaluated, B. Train Supervised ML Models on Authentic Datasets (+5 more)

### Community 61 - "Scenario A: SSH Authentication Brute-Force Attack"
Cohesion: 0.14
Nodes (13): 1. Goal, 1. Goal, 1. Goal, 2. Execution from Attacker VM (`192.168.56.20`):, 2. Execution from Attacker VM (`192.168.56.20`):, 2. Execution from Attacker VM (`192.168.56.20`):, 3. Expected Telemetry & SOC Detection:, 3. Expected Telemetry & SOC Detection: (+5 more)

### Community 62 - "1. Synopsis Requirement Acceptance Checklist"
Cohesion: 0.15
Nodes (12): 1.2 Machine Learning & Benchmark Datasets, 1.3 Multi-Agent SOC Architecture (All 10 Agents), 1.4 SOAR Response & Verification Engine, 1.5 Frontend Dashboard, 1.6 Three-VM Virtual Enterprise Lab, 1. Synopsis Requirement Acceptance Checklist, 2. Features Verified vs Features Still Pending, 3. Security & Repository Audit (+4 more)

### Community 63 - "FINAL PROJECT ACCEPTANCE CHECKLIST"
Cohesion: 0.15
Nodes (12): 1.2 Machine Learning & Benchmark Datasets, 1.3 Multi-Agent SOC Architecture (All 10 Agents), 1.4 SOAR Response & Verification Engine, 1.5 Frontend Dashboard, 1.6 Three-VM Virtual Enterprise Lab, 1. Synopsis Requirement Acceptance Checklist, 2. Features Verified vs Features Still Pending, 3. Security & Repository Audit (+4 more)

### Community 64 - "get_system_and_data_sources_health"
Cohesion: 0.18
Nodes (4): get_collectors_health(), get_pipeline_health(), get_system_and_data_sources_health(), stream_db()

### Community 65 - "intelligence.py"
Cohesion: 0.26
Nodes (8): list_indicators(), lookup_threat(), ThreatIndicator, ThreatIndicatorResponse, Config, ThreatLookupRequest, ThreatLookupResponse, lookup_indicator()

### Community 67 - "3. Verified Implementations & Reproducibility"
Cohesion: 0.17
Nodes (11): 1. Executive Summary & Academic Specification, 2. Host Environmental Audit, 3. Verified Implementations & Reproducibility, 3-VM Virtual Lab Acceptance & Environmental Audit Report, 4. Hardware Lab Deployment Guide, A. Vagrantfile Architecture, B. Guest Telemetry Collector Architecture, C. Controlled Attacker Toolkit Safety (+3 more)

### Community 68 - "SecurityEventCreate"
Cohesion: 0.13
Nodes (15): export_events_csv(), get_event(), import_batch_events(), ingest_single_event(), list_events(), EventBatchIngest, IngestionResult, SecurityEventBase (+7 more)

### Community 69 - "2. Detailed Test Results & Outputs"
Cohesion: 0.18
Nodes (10): 1. Test Execution Summary, 2.2 Frontend-Backend Integration Test Suite, 2.3 Phase 10 Acceptance Verification, 2.4 Final Acceptance Evidence Audit, 2.5 Dynamic Telemetry Audit, 2.6 Frontend Production Build, 2. Detailed Test Results & Outputs, 3. Real-Time Latency Benchmark Table (+2 more)

### Community 70 - "2. Step-by-Step Deployment Runbook"
Cohesion: 0.18
Nodes (10): 1. Executive Summary & Hardware Requirements, 2. Step-by-Step Deployment Runbook, GENUINE VIRTUAL ENTERPRISE NETWORK LAB — DEPLOYMENT & ACCEPTANCE GUIDE, Minimum Workstation Requirements for Hardware Kernel Virtualization, Step 1: Install Hypervisor & Tooling (PowerShell as Administrator), Step 2: Verify Host-Only Network Adapter, Step 3: Provision the 3 Isolated Guest VMs, Step 4: Start SOC Central Platform on Host (+2 more)

### Community 71 - "2. Detailed Test Results & Outputs"
Cohesion: 0.18
Nodes (10): 1. Test Execution Summary, 2.2 Frontend-Backend Integration Test Suite, 2.3 Phase 10 Acceptance Verification, 2.4 Final Acceptance Evidence Audit, 2.5 Dynamic Telemetry Audit, 2.6 Frontend Production Build, 2. Detailed Test Results & Outputs, 3. Real-Time Latency Benchmark Table (+2 more)

### Community 73 - "MultiAgentPipeline.jsx"
Cohesion: 0.33
Nodes (7): AGENT_METADATA, DEFAULT_AGENT_META, GLOSSARY_TERMS, MultiAgentPipeline(), SeverityBadge(), StatusBadge(), PipelinePage()

### Community 74 - "3. Useful Functionality Acquired from Reference Repository"
Cohesion: 0.20
Nodes (9): 1. Executive Summary, 2. Comprehensive Component Gap Matrix, 3. Useful Functionality Acquired from Reference Repository, 4. Features Preserved Exclusively from Kaveri's Implementation, A. Dataset Cleaning (`clean_dataset.py`), B. Preprocessing Metadata Extraction (`build_preprocessing_metadata.py`), C. Feature Importance Analysis (`feature_importance.py`), D. Continuous Event Stream Replay (`kafka/realtime_producer.py`, `realtime_wrapper.py`) (+1 more)

### Community 75 - "VirtualLab.jsx"
Cohesion: 0.71
Nodes (4): VMReporting(), isVMConnected(), useVMNodes(), VirtualLab()

### Community 76 - "Guest Telemetry Collector Daemon Setup Guide"
Cohesion: 0.22
Nodes (8): 1. Prerequisites on the Guest VM, 2. Quick-Start Execution, 3. Running as a Persistent Systemd Service (Optional), 4. How the Guest Daemon Works, Guest Telemetry Collector Daemon Setup Guide, On Endpoint VM (192.168.56.10):, On Server VM (192.168.56.15):, Running Local Guest-Agent Processes

### Community 77 - "DATA AND MODEL FLOW ARCHITECTURE"
Cohesion: 0.29
Nodes (6): 1. High-Level Data Lifecycle, 2.1 Zero-Leakage Preprocessing & Training, 2. Machine Learning Training & Inference Flow, 3. Real-Time Telemetry & Collector Architecture, 4. 0–100 Incident Risk Scoring Formula, DATA AND MODEL FLOW ARCHITECTURE

### Community 78 - "os"
Cohesion: 0.13
Nodes (6): load_or_create_reference_dataset(), load_persisted_classifier(), extract_feature_importance(), build_preprocessing_metadata(), clean_dataset(), stream_events_to_soc()

### Community 80 - "test_virtual_lab.py"
Cohesion: 0.27
Nodes (6): seed_detection_rules(), seed_threat_intelligence(), seed_default_vm_nodes(), db_session(), db_session(), setup_test_db()

### Community 81 - "config.py"
Cohesion: 0.24
Nodes (6): get_lab_activity(), db(), test_empty_window_returns_zeroes_without_sample_values(), test_lab_counts_real_events_by_received_time_and_bucket(), event(), test_ingestion_preserves_occurrence_and_broadcasts_utc_timestamps()

### Community 83 - "2. Detailed Verification Test Suites"
Cohesion: 0.25
Nodes (7): 1. Test Suite Summary, 2. Detailed Verification Test Suites, 3. Real-Time Latency Benchmarks, End-to-End Test and Verification Report: Multi-Agent AI SOC, Test Suite 2: Frontend-Backend Integration & WebSocket Acceptance, Test Suite 3: Phase 10 Acceptance Verification, Test Suite 4: Dynamic Telemetry & False-Positive Acceptance

### Community 84 - "FINAL REAL-TIME IMPLEMENTATION VERIFICATION AND ACCEPTANCE REPORT"
Cohesion: 0.25
Nodes (7): 1. Overall Acceptance Decision, 3.1 Genuine Dataset Provenance & Record Statistics, 3.2 Leak-Free Preprocessing Pipeline, 3.3 Live Real-Time Ingestion Integration, 3. Machine Learning Training & Inference Rigor, 4. Latency & Performance Measurements, FINAL REAL-TIME IMPLEMENTATION VERIFICATION AND ACCEPTANCE REPORT

### Community 86 - "api/auth.py"
Cohesion: 0.26
Nodes (8): get_current_user_profile(), login(), logout(), LoginRequest, TokenResponse, UserCreate, UserResponse, Config

### Community 89 - "sys"
Cohesion: 0.29
Nodes (3): get_scenario_events(), main(), run_integration_verification()

### Community 90 - "get_soc_analytics"
Cohesion: 0.47
Nodes (3): download_incident_report(), download_summary_report(), get_soc_analytics()

### Community 92 - "get_agents_status"
Cohesion: 0.60
Nodes (3): get_agent_findings(), get_agent_runs(), get_agents_status()

### Community 97 - "Virtual Enterprise Network Architecture & Lab Topology"
Cohesion: 0.40
Nodes (4): 1. Enterprise Network Lab Topology, 2. IP Addressing & Component Roles, 3. Network Isolation Guarantee, Virtual Enterprise Network Architecture & Lab Topology

### Community 104 - "typing"
Cohesion: 0.27
Nodes (17): AnomalyDetectionAgent, AttackPathAgent, AuthenticationAgent, EndpointAgent, InvestigationAgent, MaliciousBehaviourAgent, NetworkMonitoringAgent, MultiAgentSOCEngine (+9 more)

### Community 109 - "2. In-Depth Cross-Questioning of Each Model"
Cohesion: 0.12
Nodes (9): dfs(), 1. Summary of Evaluated Models & Algorithms, 2. In-Depth Cross-Questioning of Each Model, C. Decision Tree Classifier (Supervised Comparative Baseline), D. Multi-Agent Correlation Algorithm, E. Topological Attack-Path Analysis, F. Calibrated Multi-Factor Risk Engine, G. 8-Question Root Cause Analysis (Investigation Agent) (+1 more)

### Community 122 - "run_local_virtual_nodes.py"
Cohesion: 0.36
Nodes (7): main(), read_guest_output(), _read_guest_output_guarded(), resolve_soc_url(), start_guest_node(), stop_guest_processes(), wait_for_guest_readiness()

## Knowledge Gaps
- **34 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `SecurityEvent` connect `SecurityEvent` to `run_realtime_flow_inference`, `analytics_service.py`, `log_audit_entry`, `get_dashboard_summary`, `incidents.py`, `test_correlation_agent.py`, `test_soc_core.py`, `CorrelationAgent`, `LiveDemoStreamCollector`, `Threat Detection & Rules (2)`, `llm_service.py`, `datetime`, `demo_service.py`, `detections.py`, `get_system_and_data_sources_health`, `SecurityEventCreate`, `report_service.py`, `config.py`, `test_queue_processing_persists_distinct_processing_time`, `typing`?**
  _High betweenness centrality (0.098) - this node is a cross-community bridge._
- **Are the 36 inferred relationships involving `SecurityEvent` (e.g. with `AnomalyDetectionAgent` and `AuthenticationAgent`) actually correct?**
  _`SecurityEvent` has 36 INFERRED edges - model-reasoned connections that need verification._
- **Should `Agent Orchestration & Analysis` be split into smaller, more focused modules?**
  _Cohesion score 0.05274198381780042 - nodes in this community are weakly interconnected._
- **Why does `MultiAgentSOCEngine` connect `typing` to `run_realtime_flow_inference`, `SecurityEvent`, `analytics_service.py`, `test_realtime_pipeline.py`, `incidents.py`, `datetime`, `2. In-Depth Cross-Questioning of Each Model`, `os`, `test_soc_core.py`, `CorrelationAgent`, `Threat Detection & Rules (2)`, `1. Synopsis Requirement Acceptance Checklist`, `FINAL PROJECT ACCEPTANCE CHECKLIST`?**
  _High betweenness centrality (0.046) - this node is a cross-community bridge._
- **Are the 32 inferred relationships involving `Incident` (e.g. with `CorrelationAgent` and `MultiAgentSOCEngine`) actually correct?**
  _`Incident` has 32 INFERRED edges - model-reasoned connections that need verification._
- **Should `run_realtime_flow_inference` be split into smaller, more focused modules?**
  _Cohesion score 0.1368421052631579 - nodes in this community are weakly interconnected._
- **Why does `RealtimeEventQueue` connect `Threat Detection & Rules (2)` to `analytics_service.py`, `SecurityEvent`, `typing`, `KNOWN LIMITATIONS & ENVIRONMENTAL CONSTRAINTS`, `KNOWN LIMITATIONS & ENVIRONMENTAL CONSTRAINTS`, `test_queue_processing_persists_distinct_processing_time`?**
  _High betweenness centrality (0.039) - this node is a cross-community bridge._