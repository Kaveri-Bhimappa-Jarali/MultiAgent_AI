"""Fixed synthetic collector records for the six browser demonstrations."""

SCENARIO_NAMES = {
    "scan": "TCP port scan and sweep",
    "banners": "Service banner and version enumeration",
    "ssh": "Invalid SSH user attempts",
    "http": "HTTP request burst",
    "traffic": "TCP / UDP traffic burst",
    "movement": "Private-network data movement",
}


def scenario_events(scenario, run_id):
    severity = "MEDIUM"
    if scenario == "scan":
        records = [dict(protocol="TCP", destination_port=p) for p in range(20, 36)]
        severity = "MEDIUM"
    elif scenario == "banners":
        records = [dict(protocol="TCP", destination_port=p, normalized_fields={"banner": service})
                   for p, service in [(22, "SSH"), (80, "HTTP"), (25, "SMTP")]]
        severity = "MEDIUM"
    elif scenario == "ssh":
        records = [dict(event_type="authentication", username="demo-unknown", destination_port=22,
                        command_line="Failed password for invalid user demo-unknown") for _ in range(8)]
        severity = "HIGH"
    elif scenario == "http":
        records = [dict(protocol="HTTP", destination_port=80, normalized_fields={"method": "GET", "status": 200})
                   for _ in range(20)]
        severity = "HIGH"
    elif scenario == "traffic":
        records = [dict(protocol=protocol, destination_port=8080) for _ in range(10) for protocol in ("TCP", "UDP")]
        severity = "HIGH"
    elif scenario == "movement":
        records = [
            dict(event_type="file_access", protocol="HTTP", file_path="/demo-data/confidential/",
                 file_action="list", normalized_fields={"method": "GET", "status": 200}),
            dict(event_type="file_transfer", protocol="HTTP", file_path="/demo-data/confidential/quarterly-report.txt",
                 file_action="download", normalized_fields={"bytes_transferred": 37}),
        ]
        severity = "CRITICAL"
    else:
        raise KeyError(scenario)
    return [dict({"event_type": "network_connection", "severity": severity, "command_line": SCENARIO_NAMES[scenario]}, **record,
                 event_id=f"LAB-{scenario}-{run_id}-{index}", correlation_id=str(run_id), is_simulated=True,
                 host="demo-replay-victim", source_type="DEMO_STREAM", source_identifier=f"lab-replay/{scenario}",
                 source_ip="192.0.2.10", destination_ip="192.0.2.20") for index, record in enumerate(records)]
