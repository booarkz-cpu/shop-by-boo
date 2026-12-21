"""v28.78.0 (stage 18): «Доступ к панели → Вход через магазин» with the real Caddy image and the wizard's Caddyfile
(scripts/ci/panel-gate-live.sh, CI job «panel-gate»). The shop's panel_gate router runs here over SQLite on
a loopback port (the panel's Caddy calls it as it would call https://<API_DOMAIN>); a stub answers for the panel.

* a browser without the cookie is sent to the shop's admin panel, other clients get 401;
* the shop's bearer API calls and subscriptions reach the panel without a login;
* the one-time link sets the panel domain's cookie through the panel's own Caddy, and the panel opens;
* the link works once. Skipped unless GATE_LIVE=1."""
import asyncio
import json
import os
import socket
import threading
import time
import urllib.request
from functools import partial
from pathlib import Path

import pytest

from panel_proxy_fixture import curl, panel_stub, running_proxy, wait_ready

pytestmark = pytest.mark.skipif(os.environ.get("GATE_LIVE") != "1", reason="no Docker Caddy for the panel gate test")
PANEL = "panel.corgi-ci.example.com"


class FakeRedis:
    def __init__(self):
        self.data = {}

    async def set(self, key, value, ex=None, nx=False):
        self.data[key] = value
        return True

    async def getdel(self, key):
        return self.data.pop(key, None)


def shop_app(database_path):
    from fastapi import FastAPI
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

    from app import main, panel_gate
    from app.db import get_db
    from app.models import AdminUser, Base, RemnawaveInstallation

    engine = create_async_engine(f"sqlite+aiosqlite:///{database_path}")
    main.redis_client = FakeRedis()
    panel_gate.settings.admin_domain = "admin.corgi-ci.example.com"

    async def prepare():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        async with AsyncSession(engine) as db:
            db.add(AdminUser(id=1, email="ops@corgi.test", password_hash="x", role="admin"))
            db.add(RemnawaveInstallation(id=1, created_by="ci", action="install", mode="panel", server_ids=[1], status="succeeded", plan={}, plan_sha256="0" * 64,
                                         params={"panel_server_id": 1, "panel_domain": PANEL, "panel_access": "gate"}))
            await db.commit()
    asyncio.run(prepare())
    app = FastAPI()
    app.include_router(panel_gate.router)

    @app.post("/test/ticket")
    async def ticket():
        async with AsyncSession(engine) as db:
            admin = await db.get(AdminUser, 1)
            return await panel_gate.open_ticket(db, 1, admin)

    async def database():
        async with AsyncSession(engine) as db:
            yield db
    app.dependency_overrides[get_db] = database
    return app


@pytest.fixture(scope="module")
def stack(tmp_path_factory):
    import uvicorn

    from app import rw_plan

    directory = tmp_path_factory.mktemp("panel-gate")
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        shop_port = listener.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(shop_app(directory / "shop.sqlite3"), log_level="warning"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 30
            while not server.started and thread.is_alive() and time.monotonic() < deadline:
                time.sleep(0.1)
            assert server.started, "Panel Gate backend did not start"
            files = {
                "Caddyfile": rw_plan.caddyfile({PANEL: 3000}, "internal", None, gate={PANEL: f"http://127.0.0.1:{shop_port}"}),
                "docker-compose.yml": rw_plan.caddy_compose(),
            }
            with panel_stub() as panel_port:
                with running_proxy(directory, files, panel_port) as (https_port, root_ca):
                    wait_ready(https_port, root_ca, f"https://{PANEL}/api/sub/x")
                    yield partial(curl, https_port, root_ca), shop_port
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            assert not thread.is_alive(), "Panel Gate backend did not stop"


def ticket_url(shop_port):
    url = f"http://127.0.0.1:{shop_port}/test/ticket"
    with urllib.request.urlopen(urllib.request.Request(url, method="POST"), timeout=3) as response:
        return json.load(response)["url"]


def test_pages_ask_the_shop(stack):
    request, _ = stack
    code, location, body = request(f"https://{PANEL}/")
    assert (code, location) == ("302", "https://admin.corgi-ci.example.com/#rwInstaller") and "PANEL" not in body
    assert request(f"https://{PANEL}/api/auth/status", "-A", "curl/8")[0] == "401"


def test_shop_api_and_subscriptions_pass(stack):
    request, _ = stack
    assert request(f"https://{PANEL}/api/users", "-H", "Authorization: Bearer shop-token")[2] == "PANEL GET /api/users"
    assert request(f"https://{PANEL}/api/sub/AbCdEf123456")[2] == "PANEL GET /api/sub/AbCdEf123456"


def test_one_time_link_opens_the_panel(stack, tmp_path):
    request, shop_port = stack
    jar = str(tmp_path / "jar")
    url = ticket_url(shop_port)
    assert url.startswith(f"https://{PANEL}/__corgi_gate?t=")
    code, location, body = request(url, "-c", jar)
    assert (code, location) == ("302", f"https://{PANEL}/"), body[:300]
    assert "corgi_gate" in Path(jar).read_text() and PANEL in Path(jar).read_text()
    code, _, body = request(f"https://{PANEL}/api/auth/status", "-b", jar)
    assert (code, body) == ("200", "PANEL GET /api/auth/status")
    assert request(url, "-c", str(tmp_path / "jar2"))[0] == "401", "the link works once"
