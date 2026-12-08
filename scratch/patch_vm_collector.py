import sys

filepath = "virtual-lab/guest-agent/vm_telemetry_collector.py"

with open(filepath, "r", encoding="utf-8") as f:
    code = f.read()

# Replace monitor_network_connections with Windows & Linux cross-platform version
old_net_fn = """    def monitor_network_connections(self):
        \"\"\"Monitors inbound connections via ss/netstat across any lab subnet (192.168.x.x, 10.x.x.x, 172.16.x.x).\"\"\"
        seen_connections = set()
        while self.is_running:
            try:
                cmd = ["ss", "-tuan", "state", "connected", "state", "syn-recv"]
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
                if res.returncode == 0:
                    events = []
                    now = datetime.now(timezone.utc).isoformat()
                    for l in res.stdout.splitlines()[1:]:
                        parts = l.split()
                        if len(parts) >= 5:
                            peer = parts[4]
                            if ":" in peer:
                                p_ip, p_port = peer.rsplit(":", 1)
                                # Capture ANY non-local incoming connection (supports all private lab subnets)
                                if p_ip != self.local_ip and not p_ip.startswith("127.") and p_ip != "0.0.0.0":
                                    conn_key = (p_ip, p_port, int(time.time() // 5))
                                    if conn_key not in seen_connections:
                                        seen_connections.add(conn_key)
                                        loc = parts[3].rsplit(":", 1)[-1] if ":" in parts[3] else "80"
                                        events.append({
                                            "event_type": "network_connection",
                                            "severity": "MEDIUM",
                                            "source_ip": p_ip,
                                            "destination_ip": self.local_ip,
                                            "destination_port": int(loc) if loc.isdigit() else 80,
                                            "protocol": "TCP",
                                            "host": self.vm_id,
                                            "command_line": f"Inbound connection from {p_ip}:{p_port} -> port {loc}",
                                            "collector_source": "socket_tracker",
                                            "timestamp": now,
                                            "raw_payload": l
                                        })
                    if events:
                        res = self._post("/api/vm/telemetry", {
                            "vm_id": self.vm_id,
                            "api_key": self.api_key,
                            "events": events
                        })
                        if "error" not in res:
                            self.events_sent += len(events)
                        else:
                            self._buffer_events(events)
            except Exception:
                pass
            if len(seen_connections) > 500:
                seen_connections.clear()
            time.sleep(1.5)"""

new_net_fn = """    def monitor_network_connections(self):
        \"\"\"Monitors inbound connections via ss/netstat across any lab subnet (Windows & Linux).\"\"\"
        seen_connections = set()
        is_windows = sys.platform.startswith("win")
        while self.is_running:
            try:
                events = []
                now = datetime.now(timezone.utc).isoformat()
                if is_windows:
                    cmd = ["netstat", "-ano", "-p", "TCP"]
                    res = subprocess.run(cmd, capture_output=True, text=True, timeout=4)
                    if res.returncode == 0:
                        for l in res.stdout.splitlines():
                            parts = l.strip().split()
                            if len(parts) >= 4 and parts[0].upper() == "TCP":
                                local_addr = parts[1]
                                foreign_addr = parts[2]
                                state = parts[3].upper()
                                if state in ["ESTABLISHED", "SYN_RECEIVED", "CLOSE_WAIT"]:
                                    if ":" in foreign_addr:
                                        p_ip, p_port = foreign_addr.rsplit(":", 1)
                                        if p_ip != self.local_ip and not p_ip.startswith("127.") and p_ip not in ["0.0.0.0", "*"]:
                                            conn_key = (p_ip, p_port, int(time.time() // 5))
                                            if conn_key not in seen_connections:
                                                seen_connections.add(conn_key)
                                                loc_port = local_addr.rsplit(":", 1)[-1] if ":" in local_addr else "80"
                                                events.append({
                                                    "event_type": "network_connection",
                                                    "severity": "MEDIUM",
                                                    "source_ip": p_ip,
                                                    "destination_ip": self.local_ip,
                                                    "destination_port": int(loc_port) if loc_port.isdigit() else 80,
                                                    "protocol": "TCP",
                                                    "host": self.vm_id,
                                                    "command_line": f"Inbound connection from {p_ip}:{p_port} -> port {loc_port} ({state})",
                                                    "collector_source": "windows_netstat_tracker",
                                                    "timestamp": now,
                                                    "raw_payload": l
                                                })
                else:
                    cmd = ["ss", "-tuan", "state", "connected", "state", "syn-recv"]
                    res = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
                    if res.returncode == 0:
                        for l in res.stdout.splitlines()[1:]:
                            parts = l.split()
                            if len(parts) >= 5:
                                peer = parts[4]
                                if ":" in peer:
                                    p_ip, p_port = peer.rsplit(":", 1)
                                    if p_ip != self.local_ip and not p_ip.startswith("127.") and p_ip != "0.0.0.0":
                                        conn_key = (p_ip, p_port, int(time.time() // 5))
                                        if conn_key not in seen_connections:
                                            seen_connections.add(conn_key)
                                            loc = parts[3].rsplit(":", 1)[-1] if ":" in parts[3] else "80"
                                            events.append({
                                                "event_type": "network_connection",
                                                "severity": "MEDIUM",
                                                "source_ip": p_ip,
                                                "destination_ip": self.local_ip,
                                                "destination_port": int(loc) if loc.isdigit() else 80,
                                                "protocol": "TCP",
                                                "host": self.vm_id,
                                                "command_line": f"Inbound connection from {p_ip}:{p_port} -> port {loc}",
                                                "collector_source": "socket_tracker",
                                                "timestamp": now,
                                                "raw_payload": l
                                            })
                if events:
                    res = self._post("/api/vm/telemetry", {
                        "vm_id": self.vm_id,
                        "api_key": self.api_key,
                        "events": events
                    })
                    if "error" not in res:
                        self.events_sent += len(events)
                    else:
                        self._buffer_events(events)
            except Exception:
                pass
            if len(seen_connections) > 500:
                seen_connections.clear()
            time.sleep(1.5)"""

if old_net_fn in code:
    code = code.replace(old_net_fn, new_net_fn)
    print("Replaced monitor_network_connections successfully.")
else:
    print("Warning: old_net_fn not matched directly, attempting normalized replacement.")
    # Normalize line endings
    norm_code = code.replace("\r\n", "\n")
    norm_old = old_net_fn.replace("\r\n", "\n")
    if norm_old in norm_code:
        norm_code = norm_code.replace(norm_old, new_net_fn)
        code = norm_code
        print("Replaced with normalized line endings.")
    else:
        print("Error: Could not match monitor_network_connections in file.")

with open(filepath, "w", encoding="utf-8") as f:
    f.write(code)
print("Updated vm_telemetry_collector.py successfully.")
