"""Restrict LAN access to authenticated collector endpoints in physical lab mode."""

from ipaddress import IPv4Address, ip_address


def physical_nodes(settings):
    nodes = {}
    for node_id, address, key in (
        ("vm-endpoint-01", settings.SOC_PHYSICAL_VICTIM_IP, settings.SOC_PHYSICAL_VICTIM_KEY),
        ("vm-attacker-01", settings.SOC_PHYSICAL_ATTACKER_IP, settings.SOC_PHYSICAL_ATTACKER_KEY),
    ):
        ip = ip_address(address)
        if not isinstance(ip, IPv4Address) or ip.is_loopback or ip.is_unspecified or ip.is_multicast:
            raise ValueError("Each physical collector requires a LAN IPv4 address")
        if not 32 <= len(key) <= 64:
            raise ValueError("Each physical collector requires a 32–64 character key")
        nodes[node_id] = (str(ip), key)
    if len({ip for ip, _ in nodes.values()}) != 2 or len({key for _, key in nodes.values()}) != 2:
        raise ValueError("Physical collectors require distinct IP addresses and keys")
    return nodes


class PhysicalLabIngress:
    def __init__(self, app, api_prefix, addresses):
        self.app = app
        self.addresses = set(addresses)
        self.collector_routes = {
            ("POST", f"{api_prefix}/vm/heartbeat"),
            ("POST", f"{api_prefix}/vm/telemetry"),
            ("GET", f"{api_prefix}/vm/victim-status"),
        }

    async def __call__(self, scope, receive, send):
        kind = scope["type"]
        if kind not in {"http", "websocket"}:
            await self.app(scope, receive, send)
            return
        client = scope.get("client")
        peer = client[0] if client else ""
        if peer in {"127.0.0.1", "::1"} or (
            kind == "http" and peer in self.addresses
            and (scope["method"], scope["path"]) in self.collector_routes
        ):
            await self.app(scope, receive, send)
        elif kind == "websocket":
            await send({"type": "websocket.close", "code": 1008})
        else:
            await send({"type": "http.response.start", "status": 403, "headers": []})
            await send({"type": "http.response.body", "body": b"Collector ingress only"})
