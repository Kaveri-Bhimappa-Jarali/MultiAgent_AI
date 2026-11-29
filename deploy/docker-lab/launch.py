"""Supervise only the native SOC and isolated Compose project for this demo."""
import argparse
from datetime import datetime, timezone
import fcntl
import ipaddress
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "soc-frontend"
STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "multiagent-docker-lab"
OPENER = build_opener(ProxyHandler({}))
COMPOSE = ["docker", "compose", "-f", str(Path(__file__).with_name("compose.yaml"))]


def key(name, container=False):
    path = STATE / name
    try:
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444 if container else 0o600), "w") as stream:
            stream.write(secrets.token_hex(24))
    except FileExistsError:
        pass
    return path.read_text().strip()


def lan_address(supplied):
    if supplied:
        return str(ipaddress.IPv4Address(supplied))
    result = subprocess.run(["ip", "-json", "-4", "route", "get", "1.1.1.1"], check=True, capture_output=True, text=True)
    address = json.loads(result.stdout)[0].get("prefsrc")
    if not address:
        raise ValueError("Pass the Fedora Wi-Fi IPv4 address with --lan-ip.")
    return address


def browser_urls(lan):
    return {
        "attacker": f"http://{lan}:5180/lab/attacker",
        "victim": f"http://{lan}:5180/lab/victim",
    }


def show_access(supplied_ip=None):
    passwords = {}
    for role in ("attacker", "victim"):
        path = STATE / f"{role}-browser-key"
        if not path.is_file():
            raise RuntimeError("Run ./start-demo.sh first to create the browser passwords.")
        passwords[role] = path.read_text().strip()
    address_file = STATE / "portal-ip"
    lan = address_file.read_text().strip() if address_file.is_file() and not supplied_ip else lan_address(supplied_ip)
    for role, url in browser_urls(lan).items():
        print(f"{url}\n  Username: {role}\n  Password: {passwords[role]}")

def wait_for_lab(children, started_at, lan, timeout=90):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if any(child.poll() is not None for child in children):
            raise RuntimeError("A native service exited during startup. See its log above.")
        try:
            with OPENER.open("http://127.0.0.1:8000/api/vm/nodes", timeout=2) as reply:
                data = json.load(reply)
            nodes = data.get("nodes", [])
            if data.get("deployment_mode") == "docker" and len(nodes) == 2 and all(
                node.get("status") in {"CONNECTED", "RECEIVING_TELEMETRY"} and node.get("last_heartbeat_at")
                and datetime.fromisoformat(node["last_heartbeat_at"]) >= started_at
                for node in nodes
            ):
                for url in ("http://172.31.246.3:8080/victim-health", "http://127.0.0.1:5173/",
                            f"http://{lan}:5180/health"):
                    with OPENER.open(url, timeout=2):
                        pass
                return
        except (URLError, OSError, ValueError):
            pass
        time.sleep(1)
    raise RuntimeError("Timed out waiting for both collector heartbeats and services. Check Compose logs.")


def start(args):
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (STATE / "launcher.lock").open("a+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("The Docker lab launcher is already running.") from exc
        start_locked(args)


def start_locked(args):
    for program in ("docker", "node", "npm"):
        if not shutil.which(program):
            raise RuntimeError(f"{program} is required")
    subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], check=True)
    subprocess.run([*COMPOSE, "version"], check=True)
    lan = lan_address(args.lan_ip)
    for host, port in (("0.0.0.0", 8000), ("127.0.0.1", 5173), (lan, 5180)):
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind((host, port))
            except OSError as exc:
                raise RuntimeError(f"Port {port} is in use. Stop the earlier demo first.") from exc
    if not (FRONTEND / "node_modules/vite").is_dir():
        subprocess.run(["npm", "ci"], cwd=FRONTEND, check=True)
    dist = STATE / "frontend"
    subprocess.run(["node", "node_modules/vite/bin/vite.js", "build", "--mode", "docker-portal", "--outDir", str(dist), "--emptyOutDir"],
                   cwd=FRONTEND, check=True)
    env = dict(os.environ, LAB_STATE_DIR=str(STATE), SOC_PHYSICAL_LAB="1", SOC_DOCKER_LAB="1",
               SOC_PHYSICAL_VICTIM_IP="172.31.246.2", SOC_PHYSICAL_ATTACKER_IP="172.31.246.3",
               SOC_PHYSICAL_VICTIM_KEY=key("victim-key", True), SOC_PHYSICAL_ATTACKER_KEY=key("client-key", True),
               SOC_LAB_CONTROLLER_KEY=key("controller-key", True), SOC_LAB_LAN_IP=lan,
               SOC_LAB_DIST=str(dist), SOC_LAB_ATTACKER_BROWSER_KEY=key("attacker-browser-key"),
               SOC_LAB_VICTIM_BROWSER_KEY=key("victim-browser-key"), GEMINI_API_KEY="", OPENAI_API_KEY="",
               LLM_PROVIDER="local", SECRET_KEY=key("soc-signing-key"),
               DATABASE_URL=f"sqlite:///{STATE / 'demo.db'}")
    pid_file = STATE / "launcher.pid"
    pid_file.write_text(str(os.getpid()))
    children = []
    compose_attempted = False
    try:
        started_at = datetime.now(timezone.utc)
        children.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--app-dir", "backend",
                                          "--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers"], cwd=ROOT, env=env))
        children.append(subprocess.Popen(["node", "node_modules/vite/bin/vite.js", "--host", "127.0.0.1", "--strictPort"],
                                         cwd=FRONTEND, env=env))
        children.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "app.docker_lab_portal:from_environment",
                                          "--factory", "--app-dir", "backend", "--host", lan, "--port", "5180",
                                          "--no-proxy-headers"], cwd=ROOT, env=env))
        compose_attempted = True
        subprocess.run([*COMPOSE, "up", "-d", *(["--build"] if args.build else [])], env=env, check=True)
        wait_for_lab(children, started_at, lan)
        (STATE / "portal-ip").write_text(f"{lan}\n")
        print("Fedora SOC: http://127.0.0.1:5173", flush=True)
        for role, url in browser_urls(lan).items():
            print(f"{role}: {url}", flush=True)
        print("SOC admin: use ./start-demo.sh --init-admin or --recover-admin in a local terminal.", flush=True)
        print("Browser passwords: run ./start-demo.sh --show-access in a private terminal.", flush=True)
        while all(child.poll() is None for child in children):
            time.sleep(1)
        raise RuntimeError("A native service exited.")
    finally:
        try:
            for child in children:
                if child.poll() is None:
                    child.terminate()
            for child in children:
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
            if compose_attempted:
                cleanup = subprocess.run([*COMPOSE, "stop"], env=env)
                if cleanup.returncode:
                    print("Compose shutdown failed. Check the Docker daemon and lab services.", file=sys.stderr)
        finally:
            pid_file.unlink(missing_ok=True)


def stop():
    pid_file = STATE / "launcher.pid"
    if not pid_file.is_file():
        print("No running Docker lab launcher is recorded.")
        return
    pid = int(pid_file.read_text().strip())
    command = Path(f"/proc/{pid}/cmdline")
    if not command.is_file() or str(Path(__file__).resolve()).encode() not in command.read_bytes().split(b"\0"):
        raise RuntimeError("Recorded process is not the Docker lab launcher.")
    os.kill(pid, signal.SIGTERM)


def admin_account(recover):
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    env = dict(os.environ, DATABASE_URL=f"sqlite:///{STATE / 'demo.db'}",
               PYTHONPATH=os.pathsep.join(filter(None, [str(ROOT / "backend"), os.environ.get("PYTHONPATH")])))
    subprocess.run([sys.executable, "-m", "app.admin_cli", *(["--recover"] if recover else [])],
                   cwd=ROOT, env=env, check=True)

def interrupted(*_):
    raise KeyboardInterrupt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lan-ip")
    parser.add_argument("--build", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--stop", action="store_true")
    mode.add_argument("--init-admin", action="store_true")
    mode.add_argument("--recover-admin", action="store_true")
    mode.add_argument("--show-access", action="store_true", help="Print browser URLs and passwords without restarting")
    arguments = parser.parse_args()
    signal.signal(signal.SIGTERM, interrupted)
    try:
        if arguments.show_access:
            show_access(arguments.lan_ip)
        elif arguments.init_admin or arguments.recover_admin:
            admin_account(arguments.recover_admin)
        elif arguments.stop:
            stop()
        else:
            start(arguments)
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"{exc}\n")
