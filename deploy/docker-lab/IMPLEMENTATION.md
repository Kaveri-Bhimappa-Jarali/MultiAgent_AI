# SOC improvements and demonstration report

## Architecture

The native Fedora SOC handles authentication, persistence, event processing, detection, correlation, investigation, reporting, and response decisions. The two unprivileged lab containers use a private Docker network. A separate role-authenticated browser portal accepts only the fixture transfer controls and read-only status requests. The victim's web service writes access records, and the existing guest collector sends them through the authenticated ingestion endpoint. The portal's execution history is independent of the detection pipeline.

Local administrator setup uses the selected demo database and a terminal passphrase prompt. The previous dashboard silently fell back to the seeded analyst after a 401, while the navigation showed a hard-coded title. The response table could send a database row ID in place of the public action ID. The legacy Allow route also wrote EXECUTED without dispatch. The new path uses the authenticated account, stable action ID, an atomic decision transition and an audit record. Logout revokes the active token. Browser login sessions made before administrator password recovery are invalidated by a credential signature check. The Docker launcher persists a randomly generated JWT signing key in its private state directory. Older built-in Docker credentials require local initialization or recovery.

## Coverage matrix

See [scenario provenance and original entry points](SCENARIOS.md) for the full legacy scenario inventory. The following matrix states what the updated presentation actually demonstrates.

| Capability | Result | Evidence and boundary |
| --- | --- | --- |
| Public, confidential, and fictional credential fixture reads | Live verified | Real HTTP response, victim access log, collector delivery, persisted event, existing Endpoint Agent, and correlation where conditions match. Public was the negative comparison. |
| Independent benign activity | Live verified | A direct read of the synthetic confidential fixture from the local Docker terminal produced a sensitive finding while the portal history was empty. |
| Administrator approval and denial | Verified | Workflow tests exercised both states, duplicate decisions, analyst rejection, history, logout, password recovery, and the legacy Allow alias. An actual recommendation generated during the Docker run reached APPROVED with no dispatched action. |
| Response simulation and verification | Simulation verified | Existing simulation tests verify the simulation record and require separate evidence before claiming actual execution. Docker response dispatch is disabled for telemetry-only collectors. |
| Existing six VM scenario families | Preserved in original environment | Existing VM sources and separate detection paths remain. The Docker portal lists the scenarios for reference and launches the three safe fixture transfers. |
| Controlled simulation and replay | Preserved | Existing test and dataset inputs remain separate from live Docker evidence. Full scenario-by-scenario replay on a fresh Docker deployment remains pending. |
| Endpoint and file telemetry | Live verified for fixture service | Actual path, client address, response bytes and timestamps. Process IDs and normalized metadata can be persisted when a collector actually supplies them. Kernel packet capture and full endpoint auditing remain outside the minimal container. |
| Host authentication and general network flow | Preserved where collected | Original virtual/physical monitoring paths remain. The Docker demo reports HTTP peer observations and collector health. It has no full host authentication source or general packet capture. |
| ML evaluation and reporting | Backend and frontend paths retained | Evaluation UI presents saved measured runs, confusion matrices, and available provenance instead of fabricated fallback runs. Live inference requires at least half of the model features to be observed. PDF reporting remains covered by SOC regression tests. |

## Agent coverage

The full ten-agent registry remains available with selective live dispatch. Recorded executions and findings are shown separately from registration and readiness.

| Agent | Demo evidence and remaining limit |
| --- | --- |
| Network Monitoring | Existing network telemetry pipeline and regression coverage. The file server contributes HTTP endpoint evidence, not a general network-flow or packet capture feed. |
| Authentication | Existing controlled authentication tests. Minimal Docker victim lacks a host authentication log source. |
| Endpoint | Live verified from both portal and independent fixture reads. |
| Malicious Behaviour | Existing heuristics and pipeline remain. No standalone live Docker workload was verified for this agent. |
| Anomaly Detection | Existing Isolation Forest and model checks remain. Sparse records are not suitable supervised flow input. |
| Threat Intelligence | Existing indicator and enrichment paths remain. Unmatched indicators now have unknown reputation. |
| Correlation | Live Docker incident shown and related/unrelated evidence tested. Matching requires linked records, meaningful event relationships, and a time window. |
| Attack-Path Analysis | Related regression checks and linked-incident flow. Graph nodes describe observed entities. Edges retain the originating event IDs and timestamps. |
| Investigation | Existing incident processing with chronological, linked evidence. Missing MITRE evidence remains unavailable instead of choosing a default technique. |
| Response | Live recommendation approval verified with no dispatch. Denial, simulation, and verification tested separately. |

## UI and evidence

The dashboard shows persisted event trends, recent incidents and findings, a severity breakdown of the recent findings, and actual agent execution states. The navigation groups operations, investigation, and administration. The response workbench links to evidence, shows decision history, and reports operation errors. The Events page distinguishes processing status from correlation and displays reporting host and origin. Settings uses persisted audit records. The redesigned Docker client and victim pages retain separate roles and live polling.

## Measured on Fedora

In one temporary Docker run, both collectors became ready in approximately **8 seconds**. The three browser-controller API transfers returned **31, 37, and 55 bytes**. An independent confidential read added another processed event. The run produced **four processed transfers, three sensitive findings, and one incident**. The victim service correctly showed unavailable during a container stop and recovered after restart. An immediate cached-image restart preserved the database. One Docker stats sample showed **32.19 MiB** victim and **17.99 MiB** client usage, each on a 128 MiB limit. CPU in that same sample was **17.41%** and **0.01%**, respectively. These are point-in-time demo measurements.

See the [startup and presentation walkthrough](README.md). Remote-device browser reachability must still be checked on the presentation Wi-Fi.

## Regression and model measurements

The full isolated backend and virtual-lab suite passed **121 tests**. The committed starting point reproduced 14 failures with the same dependency environment and a fresh database. The active frontend built, the alternate frontend type check passed, and the frontend correlation utility test passed.

A fresh Random Forest evaluation sampled 3,000 source records per dataset using the existing preprocessing pipeline. These are held-out measurements of the sampled data, separate from live Docker detections.

| Dataset | Held-out records | Accuracy | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| UNSW-NB15 | 529 | 96.41% | 94.68% | 98.96% | 96.77% |
| CICIDS2017 Friday afternoon subset | 593 | 99.83% | 100% | 50.00% | 66.67% |

The CICIDS2017 sample contained only 12 attack records before the split. Its high accuracy must be read alongside its low recall and class imbalance. The live Isolation Forest initialized as v1.2.0.

Headless Chrome verified administrator sign-in, approval and denial through the UI, and no document-level horizontal overflow at 390 pixels on Dashboard, Events, Detections, Agents, Correlation, Responses, Evaluation, and Settings. The browser workflow used a disposable administrator and explicitly seeded sample response records. The separate live Docker verification supplied the measured telemetry and the actual pipeline recommendation.
