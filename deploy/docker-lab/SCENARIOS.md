# Scenario inventory

The inventory groups source entry points by evidence provenance. Expected analysis is based on code inspection unless a test result is given. Legacy definitions remain in their original files.

| Scenario or family | Existing source | Execution and telemetry | Expected analysis | Docker status |
| --- | --- | --- | --- | --- |
| Public, confidential and fictional credentials | Physical lab fixture server and collector | Actual response from an allowlisted fixture service. Victim access log and client response are independent observations. | File transfer. Endpoint Agent flags confidential and credential folders. Correlation may link the evidence to an incident. | Three fixed fixtures integrated. |
| Port scan and service enumeration | backend/app/services/simulation_service.py | Legacy remote VM runner. Evidence requires the VM services and network collectors. | Network rules and agent, with correlation where related evidence exists. | Source retained. Outside the browser portal. |
| Invalid SSH user | Same legacy VM runner | VM authentication service and guest authentication logs. | Authentication rules and agent, with correlation when thresholds and relationships match. | Source retained. No container authentication service. |
| HTTP and network traffic bursts | Same legacy VM runner | VM HTTP service or network collector observations. | Network and Endpoint analysis, rolling network rules, and correlation. | Source retained. Outside the browser portal. |
| Private-network data movement | Same legacy VM runner | Legacy workflow has separate telemetry and outcome fields. | Network, Endpoint and Correlation results depend on recorded evidence. | Source retained. The synthetic HTTP fixture comparison is a separate path. |
| Brute force, port scan, multi-stage | backend/app/api/virtual_lab.py and virtual-lab/attacker/attacker_toolkit.py | The API submits synthetic events. The separate toolkit has a legacy lab execution path. | Authentication, Network and Correlation based on observed or submitted fields. | Source retained. Outside the browser portal. |
| Authentication failure, network scan, account compromise, endpoint malware | backend/app/services/demo_service.py and the live demo stream collector | Synthetic event generation and submission. | Authentication, Network and Endpoint findings, with incident grouping where applicable. | Existing native demo retained. |
| DDoS, exfiltration, ransomware, scan, brute-force and single-event examples | scripts/simulate_attacks.py, scripts/send_live_events.py, scripts/run_fresh_attack_simulation.py | Scripted demonstrations and telemetry examples with different provenance. | Depends on evidence and selected rules and agents. | Source retained. No browser triggers. |
| Dataset replay and offline evaluation | scripts/replay/event_replay.py and evaluation APIs | Labelled dataset records and offline model evaluation. | Dataset metrics and any findings produced by the chosen pipeline route. | Existing functionality retained. Separate from live Docker evidence. |

Legacy scenarios were reviewed statically. They were outside the Docker end-to-end verification.

### Browser simulations

The attacker portal offers all six categories under **Attack simulations**. Each button submits a fixed set of synthetic collector records to Fedora's event ingestion pipeline. Search Events for the returned run ID. The victim monitor displays live collector observations and the file transfer controls exercise the Docker containers.
