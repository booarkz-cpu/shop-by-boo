"""Loopback transport for tests of the installer's generated panel proxies."""

import http.server
import re
import socket
import subprocess
import threading
import time
import uuid
from contextlib import ExitStack, contextmanager
from urllib.parse import urlsplit

import yaml

from app.rw_plan import TINYAUTH_PORT


BROWSER = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"
CADDY_ROOT_CERT = "/data/caddy/pki/authorities/local/root.crt"


@contextmanager
def panel_stub():
    class Stub(http.server.BaseHTTPRequestHandler):
        def answer(self):
            body = f"PANEL {self.command} {self.path}".encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        do_GET = do_POST = answer

        def log_message(self, *args):
            pass

    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Stub) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join()


def fixture_files(files, *, http_port, https_port, panel_port, tinyauth_port=None):
    """Change listener addresses and Compose names without changing the generated routes."""
    compose = yaml.safe_load(files["docker-compose.yml"])
    for service in compose["services"].values():
        service.pop("container_name", None)
        service.pop("restart", None)
    if tinyauth_port is not None:
        compose["services"]["tinyauth"]["ports"] = [f"127.0.0.1:{tinyauth_port}:3000"]
    ports = {3000: panel_port}
    if tinyauth_port is not None:
        ports[TINYAUTH_PORT] = tinyauth_port
    options = (
        "{\n\tadmin off\n\tdefault_bind 127.0.0.1\n\tskip_install_trust\n"
        f"\thttp_port {http_port}\n\thttps_port {https_port}\n}}\n\n"
    )
    config = re.sub(
        r"127\.0\.0\.1:(" + "|".join(map(str, ports)) + r")(?![0-9])",
        lambda match: f"127.0.0.1:{ports[int(match[1])]}",
        files["Caddyfile"],
    )
    return {**files, "Caddyfile": options + config, "docker-compose.yml": yaml.safe_dump(compose)}


@contextmanager
def running_proxy(directory, files, panel_port, *, tinyauth=False):
    project = f"panel-live-{uuid.uuid4().hex[:12]}"

    def compose(*args, timeout=120):
        return subprocess.run(
            ["docker", "compose", "--project-name", project, *args],
            cwd=directory, capture_output=True, text=True, timeout=timeout,
        )

    with ExitStack() as reservations:
        ports = []
        for _ in range(3 if tinyauth else 2):
            listener = reservations.enter_context(socket.socket())
            listener.bind(("127.0.0.1", 0))
            ports.append(listener.getsockname()[1])
        http_port, https_port, *auth_port = ports
        isolated = fixture_files(
            files, http_port=http_port, https_port=https_port,
            panel_port=panel_port, tinyauth_port=auth_port[0] if auth_port else None,
        )
        for name, content in isolated.items():
            (directory / name).write_text(content)

    try:
        up = compose("up", "-d", "--quiet-pull")
        assert up.returncode == 0, up.stderr[-2000:]
        deadline = time.monotonic() + 30
        while True:
            certificate = compose("exec", "-T", "caddy", "cat", CADDY_ROOT_CERT, timeout=5)
            if certificate.returncode == 0 and certificate.stdout.startswith("-----BEGIN CERTIFICATE-----"):
                break
            if time.monotonic() >= deadline:
                raise AssertionError(f"Caddy test root certificate not available: {certificate.stderr[-1000:]}")
            time.sleep(0.5)
        root_ca = directory / "caddy-root.crt"
        root_ca.write_text(certificate.stdout)
        yield https_port, root_ca
    finally:
        try:
            logs = compose("logs", "--no-color", "--tail", "60")
            print(logs.stdout[-6000:])
        finally:
            down = compose("down", "-v")
            assert down.returncode == 0, down.stderr[-2000:]


def curl(https_port, root_ca, url, *extra):
    host = urlsplit(url).hostname
    assert host
    # Change only the TCP destination. Host, TLS name, cookies and redirect URLs stay realistic.
    response = subprocess.run(
        ["curl", "--silent", "--show-error", "--cacert", str(root_ca), "--max-time", "15", "--noproxy", "*", "-A", BROWSER,
         "--connect-to", f"{host}:443:127.0.0.1:{https_port}",
         "-w", "\n%{http_code} %{redirect_url}", *extra, url],
        capture_output=True, text=True, timeout=16,
    )
    body, _, outcome = response.stdout.rpartition("\n")
    code, _, location = outcome.partition(" ")
    return code, location.strip(), body


def wait_ready(https_port, root_ca, url):
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        if curl(https_port, root_ca, url)[0] == "200":
            return
        time.sleep(1)
    raise AssertionError(f"Panel proxy did not answer at {url} on loopback TCP {https_port}")
