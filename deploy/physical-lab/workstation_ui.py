"""Loopback setup and status UI for the physical workstation launchers."""
import hmac
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import secrets


def create_setup_server(role, victim_url, connect, status):
    token = secrets.token_urlsafe(32)
    label = "Windows victim" if role == "victim" else "Mac workstation"
    options = ""
    if role == "attacker":
        options = f"""
        <p id="victim" role="status"></p><section id="demo" hidden><h2>File transfer demo</h2>
        <p>Open a bundled synthetic file and check Events on Fedora.</p>
        <ul><li><a href="{escape(victim_url)}demo-data/public/product-brochure.txt" target="_blank" rel="noopener">Public brochure</a></li>
        <li><a href="{escape(victim_url)}demo-data/confidential/quarterly-report.txt" target="_blank" rel="noopener">Confidential report</a></li>
        <li><a href="{escape(victim_url)}demo-data/credentials/demo-passwords.txt" target="_blank" rel="noopener">Fictional credential record</a></li></ul></section>
        """
    page = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Physical SOC lab</title>
<style>
body{max-width:38rem;margin:4rem auto;padding:0 1rem;font:1rem system-ui;color:#e8eef9;background:#0f172a}
section,form{background:#17233c;border-radius:1rem;padding:1.25rem;margin-block:1rem}
input,button{font:inherit;padding:.65rem;border-radius:.4rem;margin-top:.5rem}
input{width:min(90%,25rem)}button{cursor:pointer}a{color:#8bd9ff}li{margin-block:.7rem}
[hidden]{display:none!important}
</style>
<main><h1>LABEL</h1><p id="status" role="status">Checking connection…</p>
<form id="setup"><label for="key">Collector key from Fedora</label><br>
<input id="key" type="password" autocomplete="off" required minlength="32" maxlength="64">
<button type="submit">Connect</button><p id="error" role="alert"></p></form>
OPTIONS
</main>
<script>
const form = document.getElementById('setup');
const key = document.getElementById('key');
const error = document.getElementById('error');
const button = form.querySelector('button');
async function refresh() {
    try {
        const state = await (await fetch('/status', {cache:'no-store'})).json();
        document.getElementById('status').textContent = state.message;
        form.hidden = state.configured;
        const demo = document.getElementById('demo');
        if (demo) {
            const victim = document.getElementById('victim');
            victim.textContent = state.victim_connected === true ? 'Windows victim connected.'
                : state.victim_connected === false ? 'Waiting for the Windows victim.'
                : '';
            demo.hidden = !state.connected || state.victim_connected !== true;
        }
    } catch {
        document.getElementById('status').textContent = 'Launcher is stopped or unreachable.';
    }
}
form.addEventListener('submit', async event => {
    event.preventDefault();
    error.textContent = '';
    button.disabled = true;
    try {
        const result = await (await fetch('/connect', {
            method:'POST',
            headers:{'Content-Type':'application/json','X-Setup-Token':'TOKEN'},
            body:JSON.stringify({key:key.value.trim()})
        })).json();
        if (result.ok) key.value = '';
        else error.textContent = result.message;
    } catch {
        error.textContent = 'Could not reach the local launcher.';
    } finally {
        button.disabled = false;
        await refresh();
    }
});
async function poll() {
    await refresh();
    setTimeout(poll, 2000);
}
poll();
</script></html>"""
    page = page.replace("LABEL", label).replace("OPTIONS", options).replace("TOKEN", token).encode()

    class SetupHandler(BaseHTTPRequestHandler):
        timeout = 8

        def reply(self, code, body, content_type="application/json"):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(body)

        def json_reply(self, code, result):
            self.reply(code, json.dumps(result).encode())

        def local_host(self):
            return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

        def do_GET(self):
            if not self.local_host():
                self.send_error(403)
            elif self.path == "/":
                self.reply(200, page, "text/html; charset=utf-8")
            elif self.path == "/status":
                self.json_reply(200, status())
            else:
                self.send_error(404)

        def do_POST(self):
            if self.path != "/connect":
                self.send_error(404)
                return
            if not self.local_host() or not hmac.compare_digest(
                self.headers.get("X-Setup-Token", "").encode(), token.encode()
            ):
                self.send_error(403)
                return
            try:
                length = int(self.headers.get("Content-Length", ""))
                if not 0 < length <= 512:
                    raise ValueError
                payload = json.loads(self.rfile.read(length))
                key = payload["key"]
                if not isinstance(key, str) or not 32 <= len(key) <= 64 or not key.isascii() or not key.isalnum():
                    raise ValueError
            except (KeyError, TypeError, ValueError):
                self.json_reply(400, {"ok": False, "message": "Paste the collector key printed on Fedora."})
                return
            ok, message = connect(key)
            self.json_reply(200 if ok else 400, {"ok": ok, "message": message})

        def log_message(self, format, *args):
            pass

    return ThreadingHTTPServer(("127.0.0.1", 0), SetupHandler)
