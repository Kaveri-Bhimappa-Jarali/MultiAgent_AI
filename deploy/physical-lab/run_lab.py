"""Launch one machine in the physical SOC demonstration."""
import argparse
import json
import os
from pathlib import Path
from ipaddress import IPv4Address
import secrets
import socket
import subprocess
import sys
import threading
import time
import webbrowser

from demo_web import create_demo_server
from workstation_ui import create_setup_server

REPO = Path(__file__).resolve().parents[2]
DEFAULT_IPS = {"soc": "10.177.83.173", "victim": "10.177.83.174", "attacker": "10.177.83.84"}
STATE = Path.home() / "soc-physical-lab"


def launch_soc(args):
    STATE.mkdir(mode=0o700, exist_ok=True)
    key_file = STATE / "collector-keys.json"
    try:
        with os.fdopen(os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as target:
            json.dump({role: secrets.token_hex(24) for role in ("victim", "attacker")}, target)
    except FileExistsError:
        pass
    keys = json.loads(key_file.read_text(encoding="utf-8"))
    env = dict(os.environ, SOC_PHYSICAL_LAB="1", SOC_PHYSICAL_VICTIM_IP=args.victim_ip,
               SOC_PHYSICAL_ATTACKER_IP=args.attacker_ip, SOC_PHYSICAL_VICTIM_KEY=keys["victim"],
               SOC_PHYSICAL_ATTACKER_KEY=keys["attacker"], LLM_PROVIDER="local",
               DATABASE_URL=f"sqlite:///{STATE / 'soc.db'}")
    frontend = REPO / "soc-frontend"
    if not (frontend / "node_modules" / "vite").is_dir():
        subprocess.run(["npm", "ci"], cwd=frontend, check=True)
    for host, port in (("0.0.0.0", 8000), ("127.0.0.1", 5173)):
        with socket.socket() as probe:
            try:
                probe.bind((host, port))
            except OSError as exc:
                raise RuntimeError(f"Port {port} is unavailable. Stop the previous SOC process first.") from exc
    children = []
    try:
        children.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app",
                                          "--app-dir", "backend", "--host", "0.0.0.0", "--port", "8000",
                                          "--no-proxy-headers"], cwd=REPO, env=env))
        children.append(subprocess.Popen(["node", "node_modules/vite/bin/vite.js", "--host", "127.0.0.1", "--strictPort"],
                                         cwd=frontend))
        print(f"Windows victim key: {keys['victim']}\nMac workstation key: {keys['attacker']}", flush=True)
        print("Fedora dashboard: http://127.0.0.1:5173", flush=True)
        while all(child.poll() is None for child in children):
            time.sleep(0.5)
        raise RuntimeError("A SOC process stopped. See its output above.")
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
        for child in children:
            child.wait()


def launch_workstation(args):
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    key_path = STATE / f"{args.role}-{args.soc_ip}.key"
    address = args.victim_ip if args.role == "victim" else args.attacker_ip
    os.environ.update(SOC_TELEMETRY_ONLY="1", SOC_NODE_IP=address)
    sys.path.insert(0, str(REPO / "virtual-lab" / "guest-agent"))
    from vm_telemetry_collector import VMGuestCollector

    victim_url = f"http://{args.victim_ip}:8080/"
    node_id = "vm-endpoint-01" if args.role == "victim" else "vm-attacker-01"
    soc_url = f"http://{args.soc_ip}:8000"
    collector = None
    victim_server = None
    lock = threading.Lock()
    startup_message = "Paste the collector key from Fedora."

    def connect(key, persist=True):
        nonlocal collector, victim_server
        with lock:
            if collector is not None:
                return True, "Collector is already running."
            candidate = VMGuestCollector(soc_url, node_id, key)
            response = candidate._post("/api/vm/heartbeat", {"vm_id": node_id, "ip_address": address})
            if response.get("status") != "ACK" or response.get("vm_id") != node_id:
                detail = response.get("error", "Fedora did not acknowledge this node.")
                return False, f"Could not connect to {soc_url}. Check the key and Fedora launcher. {detail}"
            candidate.buffer_file = str(STATE / f"physical-{args.role}-buffer.json")
            try:
                if persist:
                    with os.fdopen(os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as target:
                        target.write(key + "\n")
                if args.role == "victim":
                    victim_server, log_path = create_demo_server(address, 8080, args.attacker_ip, STATE / "victim")
                    candidate.web_log_path = str(log_path)
                    threading.Thread(target=victim_server.serve_forever, daemon=True).start()
            except (ValueError, OSError) as exc:
                return False, f"Could not start the workstation: {exc}"
            candidate.last_heartbeat_ack = time.monotonic()
            collector = candidate
            threading.Thread(target=collector.start, daemon=True).start()
            return True, "Connected to Fedora."

    def status():
        active = collector
        ack = active.last_heartbeat_ack if active else None
        connected = ack is not None and time.monotonic() - ack < 25
        if active is None:
            message = startup_message
        elif connected:
            message = f"Connected to Fedora at {args.soc_ip}."
            if args.role == "victim":
                message += f" Demo server listening at {victim_url}"
        else:
            message = "Waiting for Fedora to acknowledge the collector. Retrying…"
        victim_connected = None
        if connected and args.role == "attacker":
            victim_connected = active._get("/api/vm/victim-status").get("connected")
        return {"configured": active is not None, "connected": connected,
                "victim_connected": victim_connected, "message": message}

    setup = create_setup_server(args.role, victim_url, connect, status)
    try:
        if not args.replace_key:
            key = os.environ.get("SOC_VM_KEY")
            if not key and key_path.is_file():
                key = key_path.read_text(encoding="utf-8").strip()
            if key:
                _, startup_message = connect(key, persist=False)
        setup_url = f"http://127.0.0.1:{setup.server_port}/"
        print(f"Open workstation setup: {setup_url}", flush=True)
        threading.Thread(target=webbrowser.open, args=(setup_url,), daemon=True).start()
        setup.serve_forever()
    finally:
        if collector:
            collector.is_running = False
        setup.server_close()
        if victim_server:
            victim_server.shutdown()
            victim_server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=DEFAULT_IPS)
    for role, address in DEFAULT_IPS.items():
        parser.add_argument(f"--{role}-ip", default=address)
    parser.add_argument("--replace-key", action="store_true", help="Replace a saved workstation key")
    args = parser.parse_args()
    try:
        addresses = {IPv4Address(getattr(args, f"{role}_ip")) for role in DEFAULT_IPS}
        if len(addresses) != 3 or any(ip.is_loopback or ip.is_unspecified or ip.is_multicast for ip in addresses):
            raise ValueError("Enter three distinct LAN IPv4 addresses")
        (launch_soc if args.role == "soc" else launch_workstation)(args)
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"{exc}\n")
