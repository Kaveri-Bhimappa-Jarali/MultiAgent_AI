"""Run the monitored fixture service or its fixed synthetic-file client."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import hmac
import json
import os
from pathlib import Path
import sys
from threading import Thread
from urllib.error import URLError
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler

from demo_web import create_demo_server
from vm_telemetry_collector import VMGuestCollector

FILES = {
    "/public": "/demo-data/public/product-brochure.txt",
    "/confidential": "/demo-data/confidential/quarterly-report.txt",
    "/credentials": "/demo-data/credentials/demo-passwords.txt",
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def read_key(name):
    return Path(f"/run/secrets/{name}").read_text().strip()


def create_client(address, victim, gateway, key):
    opener = build_opener(ProxyHandler({}), NoRedirect())

    class ClientHandler(BaseHTTPRequestHandler):
        timeout = 5

        def do_GET(self):
            if self.path not in {"/", "/victim-health"} or self.client_address[0] not in {address, gateway}:
                self.send_error(404)
                return
            if self.path == "/victim-health":
                try:
                    with opener.open(f"http://{victim}:8080/", timeout=2) as response:
                        if response.status != 200:
                            raise ValueError("Unexpected health response")
                except (OSError, URLError, ValueError):
                    self.send_error(503)
                    return
            self.send_response(200)
            self.end_headers()

        def do_POST(self):
            if self.client_address[0] != gateway or not hmac.compare_digest(
                self.headers.get("X-Lab-Key", "").encode(), key.encode()
            ):
                self.send_error(403)
                return
            path = FILES.get(self.path)
            if path is None:
                self.send_error(404)
                return
            try:
                with opener.open(f"http://{victim}:8080{path}", timeout=4) as response:
                    content = response.read(4097)
                    if response.status != 200 or not 0 < len(content) <= 4096:
                        raise ValueError("Unexpected fixture response")
            except (OSError, URLError, ValueError):
                self.send_error(502, "Victim fixture unavailable")
                return
            body = json.dumps({"path": path, "bytes_received": len(content), "status": "received"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return HTTPServer((address, 8080), ClientHandler)


def main(role):
    address = os.environ["SOC_NODE_IP"]
    if role == "victim":
        server, log = create_demo_server(address, 8080, os.environ["LAB_CLIENT_IP"], Path("/tmp/victim"))
        os.environ["SOC_WEB_ACCESS_LOG"] = str(log)
        node = VMGuestCollector(os.environ["SOC_URL"], "vm-endpoint-01", read_key("victim_key"))
    else:
        server = create_client(address, os.environ["LAB_VICTIM_IP"], os.environ["LAB_GATEWAY_IP"], read_key("controller_key"))
        node = VMGuestCollector(os.environ["SOC_URL"], "vm-attacker-01", read_key("client_key"))
    node.buffer_file = f"/tmp/{role}-buffer.json"
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        node.start()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main(sys.argv[1])
