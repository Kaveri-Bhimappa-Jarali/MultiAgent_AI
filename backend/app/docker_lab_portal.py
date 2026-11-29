"""Role-restricted browser entry point for the Docker fixture demo."""
import asyncio
from datetime import datetime, timezone
import hmac
import os
from pathlib import Path
import uuid

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
import httpx
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.lab_scenarios import SCENARIO_NAMES, scenario_events

SOC = "http://127.0.0.1:8000"
VICTIM = "172.31.246.2"
CLIENT = "172.31.246.3"
SCENARIOS = {"public": "Public brochure", "confidential": "Confidential report", "credentials": "Fictional credentials"}


def create_portal(dist, lan_ip, role_keys, controller_key):
    if len({*role_keys.values(), controller_key}) != 3 or min(map(len, [*role_keys.values(), controller_key])) < 32:
        raise ValueError("The portal and controller require distinct keys")
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=[lan_ip, "localhost", "127.0.0.1"])
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")
    roles = HTTPBasic(auto_error=False)
    executions = {}
    execution_lock = asyncio.Lock()

    def authorize(role, credentials):
        if role not in role_keys or credentials is None or credentials.username != role or not hmac.compare_digest(
            credentials.password.encode(), role_keys[role].encode()
        ):
            raise HTTPException(401, "Enter the credentials for this lab view", headers={
                "WWW-Authenticate": f'Basic realm="Docker lab {role if role in role_keys else "portal"}"'
            })

    async def read_soc(http, path, default):
        try:
            response = await http.get(f"{SOC}{path}")
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError):
            return default

    async def check_attacker_blocked(http):
        blocked_data = await read_soc(http, "/api/responses/blocked-ips", {"blocked_ips": []})
        blocked_ips = set(blocked_data.get("blocked_ips") or [])
        if not blocked_ips:
            return None
        candidate_ips = {"192.0.2.10", CLIENT}
        inventory = await read_soc(http, "/api/vm/nodes", None)
        if inventory:
            for node in inventory.get("nodes", []):
                if node.get("vm_id") == "vm-attacker-01" or node.get("role") == "ATTACKER":
                    if node.get("ip_address"):
                        candidate_ips.add(node["ip_address"])
        matched = sorted(candidate_ips & blocked_ips)
        return matched[0] if matched else None

    @app.get("/health")
    async def health():
        return {"status": "ready"}

    @app.get("/lab/{role}")
    async def page(role: str, credentials: HTTPBasicCredentials = Depends(roles)):
        authorize(role, credentials)
        return FileResponse(dist / "lab.html", headers={
            "Cache-Control": "no-store",
            "X-Frame-Options": "DENY",
            "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'",
        })

    @app.get("/lab/{role}/api/status")
    async def status(role: str, credentials: HTTPBasicCredentials = Depends(roles)):
        authorize(role, credentials)
        async with httpx.AsyncClient(timeout=3, trust_env=False) as http:
            inventory = await read_soc(http, "/api/vm/nodes", None)
            nodes = [] if inventory is None else [
                {field: node.get(field) for field in (
                    "vm_id", "name", "ip_address", "status", "last_heartbeat_at", "last_telemetry_at",
                    "active_collectors", "events_count"
                )}
                for node in inventory.get("nodes", [])
            ]
            response = {"backend_available": inventory is not None, "nodes": nodes}
            if role == "victim":
                data = await read_soc(http, "/api/events?source_type=VM_ENDPOINT&limit=30&is_simulated=false", None)
                response["events"] = [] if data is None else [
                    {key: event.get(key) for key in (
                        "event_id", "event_type", "file_path", "command_line",
                        "source_ip", "destination_ip", "timestamp", "processing_status"
                    )}
                    for event in data.get("events", []) if event.get("host") == "vm-endpoint-01"
                ]
                response["events_available"] = data is not None
                sample = await read_soc(http, "/api/events?source_type=DEMO_STREAM&is_simulated=true&search=demo-replay-victim&limit=100", None)
                runs = {}
                for event in (sample or {}).get("events", []):
                    scenario = (event.get("source_identifier") or "").removeprefix("lab-replay/")
                    run_id = event.get("correlation_id")
                    if event.get("host") == "demo-replay-victim" and scenario in SCENARIO_NAMES and run_id:
                        runs.setdefault(run_id, {"id": run_id, "scenario": scenario,
                                                 "timestamp": event.get("timestamp")})
                response.update(simulations=list(runs.values()), simulations_available=sample is not None)
            else:
                blocked_data = await read_soc(http, "/api/responses/blocked-ips", {"blocked_ips": []})
                response.update(
                    replays=SCENARIO_NAMES,
                    scenarios=SCENARIOS,
                    executions=list(executions.values())[::-1],
                    blocked_ips=blocked_data.get("blocked_ips", []),
                )
            # Probe only the fixed service from the native host. The victim listener accepts
            # its own and client requests, so the client checks victim availability in-container.
            for node in nodes:
                address = node.get("ip_address")
                if address not in {VICTIM, CLIENT}:
                    continue
                try:
                    health = await http.get(f"http://{CLIENT}:8080/{'victim-health' if address == VICTIM else ''}")
                    node["service_available"] = health.status_code == 200
                except httpx.HTTPError:
                    node["service_available"] = False
            return response

    @app.post("/lab/attacker/api/replay/{scenario}")
    async def replay(scenario: str, request: Request, x_lab_request: uuid.UUID = Header(...),
                     credentials: HTTPBasicCredentials = Depends(roles)):
        authorize("attacker", credentials)
        if request.headers.get("origin") != str(request.base_url).rstrip("/"):
            raise HTTPException(403, "Open the lab page on this origin")
        if scenario not in SCENARIO_NAMES:
            raise HTTPException(404, "Unknown simulation")
        async with httpx.AsyncClient(timeout=10, trust_env=False) as http:
            blocked_ip = await check_attacker_blocked(http)
            if blocked_ip:
                raise HTTPException(403, f"Unable to reach target: Attacker IP ({blocked_ip}) is blocked by SOC firewall policy.")
            events = scenario_events(scenario, x_lab_request)
            try:
                reply = await http.post(f"{SOC}/api/events/import", json={"events": events})
                reply.raise_for_status()
                result = reply.json()
            except (httpx.HTTPError, ValueError):
                raise HTTPException(502, "Could not confirm ingestion with the SOC")
        if result.get("accepted", 0) + result.get("duplicates_skipped", 0) != len(events):
            raise HTTPException(502, "The SOC could not confirm every simulation record")
        return {"records": len(events), "run_id": str(x_lab_request)}

    @app.post("/lab/attacker/api/transfer/{scenario}")
    async def transfer(scenario: str, request: Request, x_lab_request: str = Header(...),
                       credentials: HTTPBasicCredentials = Depends(roles)):
        authorize("attacker", credentials)
        if request.headers.get("origin") != str(request.base_url).rstrip("/"):
            raise HTTPException(403, "Open the lab page on this origin")
        if scenario not in SCENARIOS:
            raise HTTPException(404, "Unknown synthetic fixture")
        try:
            request_id = str(uuid.UUID(x_lab_request))
        except ValueError:
            raise HTTPException(400, "Invalid request ID")
        if request_id in executions:
            previous = executions[request_id]
            if previous["scenario"] != scenario:
                raise HTTPException(409, "Request ID already used for a different fixture")
            return previous
        if execution_lock.locked():
            raise HTTPException(409, "A transfer is already running")
        async with execution_lock:
            row = {"id": request_id, "scenario": scenario, "state": "running",
                   "started_at": datetime.now(timezone.utc).isoformat()}
            executions[request_id] = row
            if len(executions) > 40:
                del executions[next(iter(executions))]
            try:
                async with httpx.AsyncClient(timeout=6, trust_env=False) as http:
                    blocked_ip = await check_attacker_blocked(http)
                    if blocked_ip:
                        row.update(state="blocked", result=f"Unable to reach target: Attacker IP ({blocked_ip}) is blocked by SOC firewall policy.")
                        raise HTTPException(403, row["result"])
                    result = await http.post(f"http://{CLIENT}:8080/{scenario}", headers={"X-Lab-Key": controller_key})
                    result.raise_for_status()
                    row.update(state="received", result=result.json())
            except HTTPException:
                raise
            except (httpx.HTTPError, ValueError):
                row.update(state="failed", result="The client or victim fixture did not respond successfully.")
            row["finished_at"] = datetime.now(timezone.utc).isoformat()
            return row
    return app


def from_environment():
    return create_portal(
        Path(os.environ["SOC_LAB_DIST"]), os.environ["SOC_LAB_LAN_IP"],
        {role: os.environ[f"SOC_LAB_{role.upper()}_BROWSER_KEY"] for role in ("attacker", "victim")},
        os.environ["SOC_LAB_CONTROLLER_KEY"],
    )
