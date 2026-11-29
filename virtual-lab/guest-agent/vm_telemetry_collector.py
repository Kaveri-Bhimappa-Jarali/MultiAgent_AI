#!/usr/bin/env python3
"""
Virtual Machine Guest Telemetry Collector Daemon.
Runs inside guest VMs (Endpoint VM, Server VM) to capture authentic system logs,
SSH authentications, sudo executions, and active network connections.
Forwards normalized telemetry to the SOC Host via authenticated REST API,
sends heartbeats, maintains offline event buffer, and enforces SOAR containment commands.
"""

import os
import platform
import shutil
import sys
import time
import json
import re
import socket
import struct
import subprocess
import threading
import uuid
import urllib.parse
import urllib.request
import urllib.error
from datetime import datetime, timezone

class VMGuestCollector:
    def __init__(
        self,
        soc_host_url: str = "http://192.168.56.1:8000",
        vm_id: str = "vm-endpoint-01",
        api_key: str = "VM-KEY-ENDPOINT-SEC-2026",
        log_path: str = "/var/log/auth.log",
        heartbeat_interval: int = 10
    ):
        self.soc_host_url = soc_host_url.rstrip("/")
        self.vm_id = vm_id
        self.api_key = api_key
        self.log_path = log_path
        self.web_log_path = os.environ.get("SOC_WEB_ACCESS_LOG", "/var/log/nginx/access.log")
        self.heartbeat_interval = heartbeat_interval
        self.last_heartbeat_ack = None
        
        self.is_running = True
        self.telemetry_only = os.environ.get("SOC_TELEMETRY_ONLY") == "1"
        self.byte_offset = 0
        self.events_sent = 0
        self.actions_executed = 0
        self.actions_simulated = 0
        self.actions_failed = 0
        self.consecutive_failures = 0

        # Local offline buffer for network resilience
        self.buffer_file = os.path.join(os.path.dirname(__file__), f".offline_buffer_{self.vm_id}.json")
        self.buffer_lock = threading.Lock()

        # Local IP determination
        self.local_ip = os.environ.get("SOC_NODE_IP") or self._get_local_ip()

    def _get_local_ip(self) -> str:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

    def _get_system_metrics(self) -> dict:
        """Collects live system resource telemetry."""
        cpu = None
        mem_mb = None
        disk_free_gb = None

        try:
            # Memory and disk check
            disk_info = shutil.disk_usage(os.path.dirname(os.path.abspath(__file__)))
            disk_free_gb = round(disk_info.free / (1024**3), 1)
        except Exception:
            pass

        try:
            # Linux /proc/meminfo check
            if os.path.exists("/proc/meminfo"):
                with open("/proc/meminfo", "r") as f:
                    for line in f:
                        if line.startswith("MemAvailable:"):
                            mem_mb = int(line.split()[1]) // 1024
                            break
        except Exception:
            pass

        return {
            "cpu_percent": cpu,
            "memory_mb": mem_mb,
            "disk_gb_free": disk_free_gb,
            "local_ip": self.local_ip,
            "events_sent": self.events_sent,
            "actions_executed": self.actions_executed,
            "actions_simulated": self.actions_simulated,
            "actions_failed": self.actions_failed,
        }

    def _post(self, path: str, payload: dict) -> dict:
        url = f"{self.soc_host_url}{path}"
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Content-Type": "application/json",
                "X-VM-ID": self.vm_id,
                "X-VM-Key": self.api_key
            }
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                self.consecutive_failures = 0
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            self.consecutive_failures += 1
            return {"error": str(e)}

    def _get(self, path: str) -> dict:
        url = f"{self.soc_host_url}{path}"
        req = urllib.request.Request(
            url,
            headers={
                "Content-Type": "application/json",
                "X-VM-ID": self.vm_id,
                "X-VM-Key": self.api_key
            }
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            return {"error": str(e)}

    def _buffer_events(self, events: list):
        """Buffers events to disk when SOC host is unreachable."""
        with self.buffer_lock:
            existing = []
            if os.path.exists(self.buffer_file):
                try:
                    with open(self.buffer_file, "r") as f:
                        existing = json.load(f)
                except Exception:
                    existing = []
            existing.extend(events)
            # Cap buffer to 1000 events to prevent uncontrolled disk growth
            existing = existing[-1000:]
            with open(self.buffer_file, "w") as f:
                json.dump(existing, f)
            print(f"[{self.vm_id}] Buffered {len(events)} events offline (Total queued: {len(existing)})")

    def _flush_buffer_if_online(self):
        """Flushes buffered offline events once connectivity is restored."""
        if not os.path.exists(self.buffer_file):
            return
        with self.buffer_lock:
            try:
                with open(self.buffer_file, "r") as f:
                    buffered = json.load(f)
            except Exception:
                return

            if not buffered:
                return

            # Attempt to send buffered events in batch
            res = self._post("/api/vm/telemetry", {
                "vm_id": self.vm_id,
                "api_key": self.api_key,
                "events": buffered
            })
            if "error" not in res:
                print(f"[{self.vm_id}] Flushed {len(buffered)} buffered offline events to SOC Host.")
                self.events_sent += len(buffered)
                os.remove(self.buffer_file)

    def telemetry_sources(self):
        sources = {}
        if os.path.isfile(self.log_path):
            sources["auth_log"] = self.monitor_auth_logs
        if os.path.isfile(self.web_log_path):
            sources["nginx_access"] = self.monitor_nginx_logs
        linux = sys.platform.startswith("linux")
        if linux and shutil.which("ss"):
            sources["socket_monitor"] = self.monitor_network_connections
        if linux and hasattr(socket, "AF_PACKET") and (not self.telemetry_only or os.environ.get("SOC_NETWORK_PEER_IP")):
            sources["packet_monitor"] = self.monitor_network_packets
        return sources

    def send_heartbeat(self):
        startup_event = {
            "event_id": f"EVT-HOST-{uuid.uuid4().hex}",
            "event_type": "collector_started",
            "source_ip": self.local_ip,
            "host": socket.gethostname(),
            "collector_source": "host-heartbeat",
            "command_line": "Physical host collector connected",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        } if self.telemetry_only else None
        while self.is_running:
            metrics = self._get_system_metrics()
            res = self._post("/api/vm/heartbeat", {
                "vm_id": self.vm_id,
                "api_key": self.api_key,
                "ip_address": self.local_ip,
                "system_metrics": metrics,
                "os_info": f"{platform.system()} {platform.release()}"[:100],
                "active_collectors": ["heartbeat", *self.telemetry_sources()],
            })
            sleep_seconds = self.heartbeat_interval
            if res.get("status") == "ACK" and res.get("vm_id") == self.vm_id:
                self.last_heartbeat_ack = time.monotonic()
                print(f"[{self.vm_id}] Heartbeat acknowledged by SOC Host.")
                self._flush_buffer_if_online()
                if startup_event:
                    delivery = self._post("/api/vm/telemetry", {"vm_id": self.vm_id, "events": [startup_event]})
                    if delivery.get("status") == "INGESTED":
                        self.events_sent += 1
                        startup_event = None
            else:
                backoff = min(30, 2 ** min(self.consecutive_failures, 5))
                sleep_seconds = backoff
                print(
                    f"[{self.vm_id}] Heartbeat not acknowledged: "
                    f"{res.get('error', res.get('status', 'invalid response'))} "
                    f"(retrying in {backoff}s)"
                )

            time.sleep(sleep_seconds)

    def check_pending_soar_actions(self):
        while self.is_running:
            try:
                res = self._get(f"/api/vm/actions/pending?vm_id={self.vm_id}")
                actions = res.get("pending_actions", [])
                for act in actions:
                    self._execute_soar_action(act)
            except Exception:
                pass
            time.sleep(5)

    def _execute_soar_action(self, action: dict):
        act_id = action.get("action_id")
        act_type = action.get("action_type")
        cmd = action.get("command_to_run")
        target = action.get("target_value")

        print(f"\n[SOAR ENFORCEMENT] Received containment command: {cmd}")
        output = ""
        success = False
        actual_execution = False

        if sys.platform.startswith("linux") and os.geteuid() == 0:
            try:
                res = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
                output = res.stdout or res.stderr
                success = (res.returncode == 0)
                actual_execution = success
            except Exception as e:
                output = str(e)
                success = False
        else:
            output = (
                f"[SIMULATED ONLY] No host command was run for {act_type} on {target}; "
                "this guest is not a privileged Linux endpoint."
            )
            success = True

        if actual_execution:
            self.actions_executed += 1
        elif success:
            self.actions_simulated += 1
        else:
            self.actions_failed += 1
        self._post(f"/api/vm/actions/{act_id}/result", {
            "success": success,
            "actual_execution": actual_execution,
            "simulated": not actual_execution and success,
            "stdout": output,
            "executed_at": datetime.now(timezone.utc).isoformat(),
            "target": target,
            "action_type": act_type
        })
        result_label = "Execution reported" if actual_execution else "Simulation reported; no containment claimed"
        print(f"[SOAR ENFORCEMENT] {result_label} for {act_id}\n")

    def monitor_auth_logs(self):
        target_log = self.log_path
        if not os.path.exists(target_log):
            local_fallback = os.path.join(os.path.dirname(__file__), f"mock_{self.vm_id}.log")
            if not os.path.exists(local_fallback):
                with open(local_fallback, "w") as f:
                    f.write(f"# VM guest log buffer created for {self.vm_id}\n")
            target_log = local_fallback

        print(f"[{self.vm_id}] Monitoring authentic guest logs from: {target_log}")
        if os.path.exists(target_log):
            self.byte_offset = os.path.getsize(target_log)

        while self.is_running:
            if os.path.exists(target_log):
                cur_size = os.path.getsize(target_log)
                if cur_size < self.byte_offset:
                    self.byte_offset = 0  # Rotation

                if cur_size > self.byte_offset:
                    with open(target_log, "r", encoding="utf-8", errors="replace") as f:
                        f.seek(self.byte_offset)
                        new_data = f.read()
                        self.byte_offset = f.tell()

                    parsed_events = []
                    for line in new_data.splitlines():
                        evt = self._parse_log_line(line)
                        if evt:
                            parsed_events.append(evt)

                    if parsed_events:
                        res = self._post("/api/vm/telemetry", {
                            "vm_id": self.vm_id,
                            "api_key": self.api_key,
                            "events": parsed_events
                        })
                        if "error" not in res:
                            self.events_sent += len(parsed_events)
                            print(f"[{self.vm_id}] Forwarded {len(parsed_events)} authentic VM log events to SOC")
                        else:
                            # Save to offline buffer
                            self._buffer_events(parsed_events)

            time.sleep(1.0)

    def _parse_log_line(self, line: str) -> dict:
        line = line.strip()
        if not line or line.startswith("#"):
            return None

        # Redact raw passwords for privacy compliance
        sanitized_line = re.sub(r"(password[=:\s]+)\S+", r"\1[REDACTED]", line, flags=re.IGNORECASE)
        now = datetime.now(timezone.utc).isoformat()

        # Extract candidate remote IP from line
        all_ips = re.findall(r"\b(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\b", line)
        remote_ips = [ip for ip in all_ips if ip != self.local_ip and not ip.startswith("127.")]
        default_remote_ip = remote_ips[0] if remote_ips else "10.0.0.13"

        # Failed SSH Login / Invalid User Attempts
        if "failed password" in line.lower() or "authentication failure" in line.lower() or "invalid user" in line.lower():
            if "connection closed by invalid user" in line.lower():
                return None
            ip_m = re.search(r"from\s+(\d+\.\d+\.\d+\.\d+)", line)
            user_m = re.search(r"(?:for|user)\s+(?:invalid\s+user\s+)?([a-zA-Z0-9_\-\.]+)", line)
            port_m = re.search(r"port\s+(\d+)", line)
            return {
                "event_type": "authentication",
                "severity": "HIGH",
                "source_ip": default_remote_ip if not ip_m else ip_m.group(1),
                "destination_ip": self.local_ip,
                "destination_port": 22,
                "source_port": int(port_m.group(1)) if port_m else 49152,
                "username": user_m.group(1) if user_m else "unknown",
                "host": self.vm_id,
                "file_action": "FAILED",
                "command_line": sanitized_line,
                "collector_source": "auth.log",
                "timestamp": now,
                "raw_payload": sanitized_line
            }

        # Successful SSH Login
        elif "accepted password" in line.lower() or "session opened" in line.lower():
            ip_m = re.search(r"from\s+(\d+\.\d+\.\d+\.\d+)", line)
            user_m = re.search(r"for\s+([a-zA-Z0-9_\-\.]+)", line)
            return {
                "event_type": "authentication",
                "severity": "INFO",
                "source_ip": default_remote_ip if not ip_m else ip_m.group(1),
                "destination_ip": self.local_ip,
                "destination_port": 22,
                "username": user_m.group(1) if user_m else "ubuntu",
                "host": self.vm_id,
                "file_action": "SUCCESS",
                "command_line": sanitized_line,
                "collector_source": "auth.log",
                "timestamp": now,
                "raw_payload": sanitized_line
            }

        # Sudo Privilege Escalation
        elif "sudo:" in line.lower():
            user_m = re.search(r"sudo:\s+([a-zA-Z0-9_\-\.]+)", line)
            cmd_m = re.search(r"COMMAND=(.*)$", line)
            user = user_m.group(1) if user_m else "ubuntu"
            cmd = cmd_m.group(1) if cmd_m else line
            is_root = "root" in line.lower() or "bash" in cmd.lower()
            return {
                "event_type": "privilege_escalation" if is_root else "process_execution",
                "severity": "CRITICAL" if is_root else "MEDIUM",
                "username": user,
                "host": self.vm_id,
                "command_line": sanitized_line,
                "collector_source": "sudo_audit",
                "timestamp": now,
                "raw_payload": sanitized_line
            }

        # Network Probe or Port Connection
        elif "connection from" in line.lower() or "syn" in line.lower():
            ip_m = re.search(r"from\s+(\d+\.\d+\.\d+\.\d+)", line)
            port_m = re.search(r"port\s+(\d+)", line)
            return {
                "event_type": "network_connection",
                "severity": "MEDIUM",
                "source_ip": ip_m.group(1) if ip_m else "10.0.0.15",
                "destination_ip": self.local_ip,
                "destination_port": int(port_m.group(1)) if port_m else 80,
                "host": self.vm_id,
                "command_line": sanitized_line,
                "collector_source": "socket_tracker",
                "timestamp": now,
                "raw_payload": sanitized_line
            }

        return None

    def monitor_nginx_logs(self):
        target_log = self.web_log_path
        if not os.path.exists(target_log):
            return
        offset = os.path.getsize(target_log)
        while self.is_running:
            try:
                if os.path.exists(target_log):
                    cur_size = os.path.getsize(target_log)
                    if cur_size < offset:
                        offset = 0
                    if cur_size > offset:
                        with open(target_log, "r", encoding="utf-8", errors="replace") as f:
                            f.seek(offset)
                            new_data = f.read()
                            offset = f.tell()
                        events = []
                        for line in new_data.splitlines():
                            evt = self._parse_nginx_line(line)
                            if evt:
                                events.append(evt)
                        if events:
                            res = self._post("/api/vm/telemetry", {
                                "vm_id": self.vm_id,
                                "api_key": self.api_key,
                                "events": events
                            })
                            if "error" in res:
                                self._buffer_events(events)
                            else:
                                self.events_sent += len(events)
            except Exception as e:
                pass
            time.sleep(1.0)

    def _parse_nginx_line(self, line: str) -> dict:
        line = line.strip()
        if not line:
            return None
        m = re.match(r'^(\d+\.\d+\.\d+\.\d+)\s+\S+\s+\S+\s+\[([^\]]+)\]\s+"([A-Z]+)\s+([^\s]+)\s+HTTP/[0-9\.]+"\s+(\d+)\s+(\d+)', line)
        if not m:
            return None
        src_ip, log_time, method, path, status_code, b_sent = m.groups()
        code = int(status_code)
        now = datetime.now(timezone.utc).isoformat()
        # Only a successful response with body bytes is evidence of a transfer.
        uri = urllib.parse.unquote(path.partition("?")[0])
        match = re.fullmatch(r"/demo-data/(confidential|credentials|public)/([\w.-][\w. -]*)", uri)
        if (self.vm_id == "vm-endpoint-01" and match and match[2] not in {".", ".."}
                and method == "GET" and code in {200, 206} and int(b_sent) > 0):
            classification = match[1]
            try:
                observed_at = datetime.strptime(log_time, "%d/%b/%Y:%H:%M:%S %z").isoformat()
            except ValueError:
                observed_at = now
            return {
                "event_id": f"EVT-FILE-{uuid.uuid4().hex}",
                "event_type": "file_transfer", "host": self.vm_id,
                "severity": "LOW" if classification == "public" else "HIGH",
                "source_ip": self.local_ip, "destination_ip": src_ip, "protocol": "HTTP",
                "file_path": uri, "file_action": "HTTP_RESPONSE_SENT",
                "command_line": f"Victim served {b_sent} body bytes (HTTP {code}, {classification})",
                "timestamp": observed_at, "collector_source": "nginx_access.log",
                "raw_payload": json.dumps({"http_status": code, "bytes_sent": int(b_sent),
                                           "classification": classification, "requester": src_ip}),
            }
        is_probe = any(x in path.lower() for x in ["admin", ".env", "login", "config", "backup", "sql", "shell", "passwd"]) or code in [401, 403, 404]
        return {
            "event_type": "network_connection",
            "severity": "HIGH" if is_probe else "LOW",
            "source_ip": src_ip,
            "destination_ip": self.local_ip,
            "destination_port": 80,
            "protocol": "TCP",
            "host": self.vm_id,
            "file_action": "WEB_PROBE" if is_probe else "WEB_REQUEST",
            "command_line": f"Nginx {method} {path} HTTP/1.1 -> {code} ({b_sent} bytes)",
            "collector_source": "nginx_access.log",
            "timestamp": now,
            "raw_payload": line
        }

    def _parse_network_packet(self, frame: bytes):
        """Parse inbound IPv4 TCP SYN / UDP metadata, never packet payloads."""
        if len(frame) < 34 or frame[12:14] != b'\x08\x00':
            return None
        header = (frame[14] & 15) * 4
        if header < 20 or len(frame) < 14 + header + 8:
            return None
        source = socket.inet_ntoa(frame[26:30])
        destination = socket.inet_ntoa(frame[30:34])
        if source == self.local_ip or destination != self.local_ip:
            return None
        peer_ip = os.environ.get('SOC_NETWORK_PEER_IP')
        # If peer_ip is specified and distinct from local_ip, require match
        if peer_ip and peer_ip != self.local_ip:
            if source != peer_ip:
                return None
        elif not source.startswith("10.0."):
            return None
        # Ignore noninitial IPv4 fragments, which do not carry transport ports.
        if struct.unpack('!H', frame[20:22])[0] & 0x1fff:
            return None
        protocol = frame[23]
        offset = 14 + header
        if protocol == 6:
            if len(frame) < offset + 20 or frame[offset + 13] & 0x12 != 0x02:
                return None
            name = 'TCP'
        elif protocol == 17:
            name = 'UDP'
        else:
            return None
        source_port, destination_port = struct.unpack('!HH', frame[offset:offset+4])
        length = struct.unpack('!H', frame[16:18])[0]
        return source, destination, source_port, destination_port, name, length

    def monitor_network_packets(self):
        """Observe brief lab connections that periodic ss snapshots cannot see."""
        if not os.environ.get('SOC_NETWORK_PEER_IP'):
            return
        try:
            capture = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(0x0800))
            capture.bind((os.environ.get('SOC_NETWORK_INTERFACE', 'eth0'), 0))
            capture.settimeout(0.2)
        except (OSError, AttributeError) as exc:
            print(f'[{self.vm_id}] Packet capture unavailable: {exc}', flush=True)
            return
        print(f'[{self.vm_id}] Lab packet capture enabled for {os.environ["SOC_NETWORK_PEER_IP"]}', flush=True)
        flows = {}
        flush_at = time.monotonic() + 1
        with capture:
            while self.is_running:
                try:
                    packet = self._parse_network_packet(capture.recv(65535))
                    if packet:
                        source, destination, source_port, port, protocol, length = packet
                        key = (source, destination, port, protocol)
                        flow = flows.setdefault(key, {'packets': 0, 'bytes': 0, 'source_port': source_port})
                        flow['packets'] += 1
                        flow['bytes'] += length
                except socket.timeout:
                    pass
                except OSError as exc:
                    print(f'[{self.vm_id}] Packet capture failed: {exc}', flush=True)
                    return
                if time.monotonic() < flush_at:
                    continue
                events = []
                for (source, destination, port, protocol), flow in flows.items():
                    events.append({
                        'event_type': 'network_connection', 'severity': 'LOW',
                        'source_ip': source, 'destination_ip': destination,
                        'source_port': flow['source_port'], 'destination_port': port,
                        'protocol': protocol, 'host': self.vm_id,
                        'collector_source': 'packet_monitor',
                        'timestamp': datetime.now(timezone.utc).isoformat(),
                        'command_line': f'Observed {flow["packets"]} inbound {protocol} packets from {source} to {destination}:{port}',
                        'raw_payload': json.dumps({'spkts': flow['packets'], 'sbytes': flow['bytes'], 'dur': 1.0, 'proto': protocol.lower(), 'dsport': port}),
                    })
                flows.clear()
                flush_at = time.monotonic() + 1
                if events:
                    response = self._post('/api/vm/telemetry', {'vm_id': self.vm_id, 'events': events})
                    if 'error' in response:
                        self._buffer_events(events)
                    else:
                        self.events_sent += len(events)

    def monitor_network_connections(self):
        """Monitors inbound connections via ss/netstat to capture port sweeps and active connections"""
        seen_connections = set()
        while self.is_running:
            try:
                # Read established or syn-received connections from 10.0.0.0/16
                res = subprocess.run(
                    ["ss", "-tuan", "state", "connected", "state", "syn-recv"],
                    capture_output=True, text=True, timeout=3
                )
                if res.returncode == 0:
                    events = []
                    now = datetime.now(timezone.utc).isoformat()
                    for l in res.stdout.splitlines()[1:]:
                        parts = l.split()
                        if len(parts) >= 5:
                            peer = parts[4]
                            if ":" in peer:
                                p_ip, p_port = peer.rsplit(":", 1)
                                if p_ip.startswith("10.0.") and p_ip != self.local_ip:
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
                                            "command_line": f"Inbound socket connection from {p_ip}:{p_port} -> port {loc}",
                                            "collector_source": "socket_tracker",
                                            "timestamp": now,
                                            "raw_payload": l
                                        })
                    if events:
                        self._post("/api/vm/telemetry", {
                            "vm_id": self.vm_id,
                            "api_key": self.api_key,
                            "events": events
                        })
            except Exception:
                pass
            # Prune old keys
            if len(seen_connections) > 500:
                seen_connections.clear()
            time.sleep(1.5)

    def start(self):
        print("=" * 65)
        print(f"   SOC GUEST TELEMETRY AGENT: {self.vm_id}")
        print("=" * 65)
        print(f"SOC Host Target:   {self.soc_host_url}")
        print(f"Guest Node IP:     {self.local_ip}")
        print(f"Heartbeat Cadence: {self.heartbeat_interval}s")
        print("=" * 65)

        workers = [self.send_heartbeat, *self.telemetry_sources().values()]
        if not self.telemetry_only and sys.platform.startswith("linux"):
            workers.append(self.check_pending_soar_actions)
        for worker in workers:
            threading.Thread(target=worker, daemon=True).start()

        try:
            while self.is_running:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nShutting down guest collector...")
            self.is_running = False

if __name__ == "__main__":
    host = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    vm = sys.argv[2] if len(sys.argv) > 2 else "vm-endpoint-01"
    key = os.environ.get("SOC_VM_KEY") or (sys.argv[3] if len(sys.argv) > 3 else "VM-KEY-ENDPOINT-SEC-2026")
    log = os.environ.get("SOC_AUTH_LOG") or (sys.argv[4] if len(sys.argv) > 4 else "/var/log/auth.log")

    agent = VMGuestCollector(
        soc_host_url=host,
        vm_id=vm,
        api_key=key,
        log_path=log
    )
    agent.start()
