"""Serve a fixed set of synthetic files from the designated victim."""
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from prepare_victim import FIXTURES, prepare


def create_demo_server(host, port, peer, root):
    root.mkdir(parents=True, exist_ok=True)
    if not (root / "demo-data").exists():
        prepare(root)

    files = {}
    for name, expected in FIXTURES.items():
        content = (root / "demo-data" / name).read_bytes()
        if content != expected.encode("utf-8"):
            raise ValueError(f"Unexpected contents in demo fixture {name}")
        files[f"/demo-data/{name}"] = content

    log_path = root / "access.log"
    log_path.touch(exist_ok=True)
    page = b"""<!doctype html>
<html lang="en"><meta charset="utf-8"><title>SOC file-transfer demo</title>
<main style="max-width:42rem;margin:4rem auto;padding:1rem;font:1.1rem system-ui">
<h1>SOC file-transfer demo</h1>
<p>Open a synthetic file, then compare the transfer events on the Fedora SOC.</p>
<ul>
<li><a href="/demo-data/public/product-brochure.txt" target="_blank">Public brochure</a></li>
<li><a href="/demo-data/confidential/quarterly-report.txt" target="_blank">Confidential report</a></li>
<li><a href="/demo-data/credentials/demo-passwords.txt" target="_blank">Fictional credential record</a></li>
</ul></main></html>"""

    class DemoHandler(BaseHTTPRequestHandler):
        timeout = 5

        def do_GET(self):
            requester = self.client_address[0]
            path = urlsplit(self.path).path
            if requester not in {peer, host}:
                self.send_error(403)
                return
            if path == "/":
                body = page
                media_type = "text/html; charset=utf-8"
            elif path in files:
                body = files[path]
                media_type = "text/plain; charset=utf-8"
            else:
                self.send_error(404)
                return

            self.send_response(200)
            self.send_header("Content-Type", media_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            self.wfile.flush()
            if path in files:
                timestamp = datetime.now().astimezone().strftime("%d/%b/%Y:%H:%M:%S %z")
                with log_path.open("a", encoding="utf-8") as log:
                    log.write(f'{requester} - - [{timestamp}] "GET {path} HTTP/1.1" 200 {len(body)} "-" "-"\n')

        def log_message(self, format, *args):
            pass

    return ThreadingHTTPServer((host, port), DemoHandler), log_path
