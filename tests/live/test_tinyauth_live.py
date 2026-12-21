"""v28.78.0 (stage 18): the wizard's files for «Доступ к панели → Вход через TinyAuth» with the real TinyAuth and Caddy
images (scripts/ci/tinyauth-live.sh, CI job «tinyauth»). A stub answers for the panel on an isolated loopback port.

* the panel's pages send a browser without a session to the login page on the TinyAuth domain (other clients get
  401 with the login address in ``x-tinyauth-location``);
* requests with a bearer token to /api/ (the shop) and subscriptions /api/sub/ reach the panel without a login;
* after logging in with the generated password the same browser opens the panel's pages; a wrong password does not.

Caddy uses its internal CA (no public DNS in CI). curl verifies TLS using the fixture's root certificate
and connects to the loopback port with the original HTTPS host and port. Skipped unless TINYAUTH_LIVE=1.
"""
import asyncio
import json
import os
from functools import partial

import pytest

from app import rw_plan, rw_steps
from panel_proxy_fixture import curl, panel_stub, running_proxy, wait_ready

pytestmark = pytest.mark.skipif(os.environ.get("TINYAUTH_LIVE") != "1", reason="no Docker for the TinyAuth test")
PANEL, AUTH = "panel.corgi-ci.example.com", "auth.corgi-ci.example.com"


@pytest.fixture(scope="module")
def stack(tmp_path_factory):
    plan = rw_plan.PlanIn(mode="panel", panel_server_id=1, panel_domain=PANEL, tls="internal", panel_access="tinyauth", auth_domain=AUTH)
    ctx = rw_steps.Context(plan=plan, servers={1: {"name": "ci", "host": "127.0.0.1"}}, secrets=rw_steps.new_secrets(), state={})
    files = asyncio.run(rw_steps.files_for(ctx, "proxy", 1))
    with panel_stub() as panel_port:
        directory = tmp_path_factory.mktemp("tinyauth")
        with running_proxy(directory, files, panel_port, tinyauth=True) as (https_port, root_ca):
            wait_ready(https_port, root_ca, f"https://{AUTH}/api/healthz")
            yield partial(curl, https_port, root_ca), ctx.secrets


def test_portal_answers(stack):
    request, _ = stack
    assert request(f"https://{AUTH}/api/healthz")[0] == "200"


def test_pages_need_a_login(stack):
    request, _ = stack
    for path in ("/", "/api/auth/status", "/api/users"):
        code, location, body = request(f"https://{PANEL}{path}")
        assert code in ("302", "307"), (path, code, body[:200])
        assert location.startswith(f"https://{AUTH}/"), location
        assert "PANEL" not in body
    code, _, body = request(f"https://{PANEL}/", "-A", "curl/8")
    assert code == "401" and "PANEL" not in body


def test_shop_api_and_subscriptions_pass(stack):
    request, _ = stack
    code, _, body = request(f"https://{PANEL}/api/users", "-H", "Authorization: Bearer shop-token")
    assert (code, body) == ("200", "PANEL GET /api/users")
    code, _, body = request(f"https://{PANEL}/api/sub/AbCdEf123456")
    assert (code, body) == ("200", "PANEL GET /api/sub/AbCdEf123456")


def test_login_opens_the_panel(stack, tmp_path):
    request, secrets = stack
    jar = str(tmp_path / "jar")
    wrong = json.dumps({"username": secrets["tinyauth_username"], "password": "not-the-password"})
    code, _, _ = request(f"https://{AUTH}/api/user/login", "-c", jar, "-H", "Content-Type: application/json", "-d", wrong)
    assert code in ("401", "403", "429"), code
    assert request(f"https://{PANEL}/", "-b", jar)[0] in ("302", "307")
    good = json.dumps({"username": secrets["tinyauth_username"], "password": secrets["tinyauth_password"]})
    code, _, body = request(f"https://{AUTH}/api/user/login", "-c", jar, "-H", "Content-Type: application/json", "-d", good)
    assert code == "200", body[:300]
    code, _, body = request(f"https://{PANEL}/api/auth/status", "-b", jar)
    assert (code, body) == ("200", "PANEL GET /api/auth/status"), "the session cookie is set for the common parent domain"
