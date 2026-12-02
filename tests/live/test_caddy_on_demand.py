"""The built production image, real Domain Manager/SQLite, and verified on-demand TLS.

Only the test copy of the Caddyfile uses local certificates and high loopback ports.
No external ACME or production ingress acceptance is implied. Requires CADDY_LIVE=1.
"""
from contextlib import asynccontextmanager, contextmanager
import http.client
import json
import os
import re
import socket
import ssl
import subprocess
import threading
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(os.environ.get("CADDY_LIVE") != "1", reason="no Docker Caddy for the on-demand test")
ROOT = Path(__file__).resolve().parents[2]
HTTP_PORT = 18080
TLS_PORT = 18443


def docker(*args, check=True):
    try:
        return subprocess.run(["docker", *args], check=check, capture_output=True, text=True, timeout=30)
    except subprocess.CalledProcessError as exc:
        if exc.stderr:
            exc.add_note(f"Docker stderr: {exc.stderr.strip()}")
        raise


@contextmanager
def domain_manager(tmp_path):
    """Run the production ask router over an isolated real database; stop its server on every exit."""
    import uvicorn
    from fastapi import FastAPI, Request
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

    from app import rw_domains
    from app.db import get_db
    from app.models import Base, RemnawaveDomain

    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'domains.sqlite3'}")
    asks = []

    @asynccontextmanager
    async def lifespan(app):
        try:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            async with AsyncSession(engine) as db:
                db.add(RemnawaveDomain(domain="sub.ci.test", purpose="subscription", served_by="shop", created_by="ci"))
                db.add(RemnawaveDomain(domain="off.ci.test", purpose="subscription", served_by="shop", created_by="ci", enabled=False))
                await db.commit()
            yield
        finally:
            await engine.dispose()

    app = FastAPI(lifespan=lifespan)
    app.include_router(rw_domains.router)
    # The daily domain checker is outside this isolated /caddy/ask integration.
    app.router.lifespan_context = lifespan

    @app.middleware("http")
    async def observe_ask(request: Request, call_next):
        response = await call_next(request)
        if request.url.path == "/caddy/ask":
            asks.append({"domain": request.query_params.get("domain"), "status": response.status_code})
        return response

    @app.get("/health/live")
    async def live():
        return {"ok": True}

    @app.get("/sub/probe")
    async def probe(request: Request):
        return {"path": request.url.path, "forwarded_proto": request.headers.get("x-forwarded-proto")}

    async def database():
        async with AsyncSession(engine) as db:
            yield db

    app.dependency_overrides[get_db] = database
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(128)
    port = listener.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning", timeout_graceful_shutdown=5))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
    thread.start()
    try:
        deadline = time.monotonic() + 20
        while not server.started and thread.is_alive() and time.monotonic() < deadline:
            time.sleep(0.1)
        assert server.started, "Domain Manager backend did not start"
        yield port, asks
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        listener.close()
        assert not thread.is_alive(), "Domain Manager backend failed to stop"


def https_get(name, path, context):
    with socket.create_connection(("127.0.0.1", TLS_PORT), timeout=10) as raw:
        with context.wrap_socket(raw, server_hostname=name) as tls:
            certificate = tls.getpeercert()
            tls.sendall(f"GET {path} HTTP/1.1\r\nHost: {name}:{TLS_PORT}\r\nConnection: close\r\n\r\n".encode("ascii"))
            response = http.client.HTTPResponse(tls)
            response.begin()
            return certificate, response.status, response.read()


def wait_for_tls_port():
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", TLS_PORT), timeout=1):
                return
        except OSError:
            time.sleep(0.25)
    raise AssertionError("Caddy did not listen on the high TLS port")


def test_portal_domain_gets_a_certificate_on_demand(tmp_path):
    image = os.environ["CADDY_CANDIDATE_IMAGE"]
    assert re.fullmatch(r"sha256:[0-9a-f]{64}", image), "use the built image ID"
    name = os.environ["CADDY_TEST_CONTAINER"]
    assert re.fullmatch(r"caddy-live-[A-Za-z0-9-]+", name)
    evidence = Path(os.environ["CADDY_EVIDENCE_DIR"])
    evidence.mkdir(parents=True, exist_ok=True)
    result = {"image_id": image, "status": "failed", "tls_port": TLS_PORT, "http_port": HTTP_PORT}
    text = (ROOT / "infrastructure/reverse-proxy/Caddyfile").read_text()
    assert text.count("    on_demand_tls {") == 1
    options = ("    admin off\n    default_bind 127.0.0.1\n    local_certs\n    skip_install_trust\n"
               f"    http_port {HTTP_PORT}\n    https_port {TLS_PORT}\n    on_demand_tls {{")
    caddyfile = tmp_path / "Caddyfile"
    caddyfile.write_text(text.replace("    on_demand_tls {", options, 1))
    caddyfile.chmod(0o644)
    try:
        with domain_manager(tmp_path) as (port, asks):
            env = {"CADDY_ASK_URL": f"http://127.0.0.1:{port}/caddy/ask", "BACKEND_UPSTREAM": f"127.0.0.1:{port}",
                   "API_DOMAIN": "api.ci.test", "ADMIN_DOMAIN": "admin.ci.test", "APP_DOMAIN": "app.ci.test",
                   "CABINET_DOMAIN": "cabinet.ci.test", "SUPPORT_PRO_DOMAIN": "support.ci.test",
                   "SUPPORT_UPSTREAM": "127.0.0.1:1", "API_MIRROR_DOMAINS": "", "SUB_PROXY_DOMAINS": ""}
            args = ["run", "-d", "--name", name, "--network", "host", "--read-only", "--cap-drop", "ALL",
                    "--security-opt", "no-new-privileges", "--tmpfs", "/data:rw,uid=10001,gid=10001,mode=0700",
                    "--tmpfs", "/config:rw,uid=10001,gid=10001,mode=0700", "-v", f"{caddyfile}:/etc/caddy/Caddyfile:ro"]
            for key, value in env.items():
                args += ["-e", f"{key}={value}"]
            started = False
            try:
                docker(*args, image)
                started = True
                wait_for_tls_port()
                details = json.loads(docker("inspect", name).stdout)[0]
                assert details["Image"] == image
                assert details["Config"]["User"] == "10001:10001"
                status = dict(line.split(":", 1) for line in docker("exec", name, "cat", "/proc/1/status").stdout.splitlines())
                assert status["Uid"].split() == ["10001"] * 4
                assert int(status["CapEff"].strip(), 16) == 0
                assert status["NoNewPrivs"].strip() == "1"
                result["privileges"] = {key: status[key].strip() for key in ("Uid", "CapEff", "NoNewPrivs")}
                root_ca = tmp_path / "root.crt"
                # docker cp cannot read tmpfs mounts. Read only the public CA as the
                # configured container user; private keys remain in the disposable tmpfs.
                root_ca.write_text(docker("exec", name, "cat", "/data/caddy/pki/authorities/local/root.crt").stdout)
                trusted = ssl.create_default_context(cafile=str(root_ca))
                assert trusted.verify_mode == ssl.CERT_REQUIRED and trusted.check_hostname
                cert, code, body = https_get("sub.ci.test", "/probe", trusted)
                assert ("DNS", "sub.ci.test") in cert["subjectAltName"]
                assert code == 200
                assert json.loads(body) == {"path": "/sub/probe", "forwarded_proto": "https"}
                assert {"domain": "sub.ci.test", "status": 200} in asks
                result["allowed_domain_and_proxy"] = "passed"
                for refused in ("other.ci.test", "off.ci.test"):
                    with pytest.raises(ssl.SSLError):
                        https_get(refused, "/probe", trusted)
                    assert {"domain": refused, "status": 404} in asks, "the real Domain Manager must deny the name"
                result["unknown_and_disabled_domains"] = "passed"
                with pytest.raises(ssl.SSLCertVerificationError):
                    https_get("sub.ci.test", "/probe", ssl.create_default_context())
                result["untrusted_ca"] = "rejected"
                _, code, _ = https_get("sub.ci.test", "/caddy/ask?domain=sub.ci.test", trusted)
                assert code == 404, "the on-demand question is not reachable through the public proxy"
                result["public_ask"] = "blocked"
            finally:
                logs = docker("logs", "--tail", "100", name, check=False)
                (evidence / "caddy.log").write_text(logs.stdout + logs.stderr)
                result["ask_requests"] = list(asks)
                docker("rm", "-fv", name, check=started)
        result["status"] = "passed"
    finally:
        (evidence / "runtime-result.json").write_text(json.dumps(result, indent=2) + "\n")
