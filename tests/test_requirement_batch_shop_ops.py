"""NOT_TESTED batch: shop tariffs, Telegram initData, node diagnose, autoselect, health.

These tests call the functions that decide the behaviour. They do not start Docker, a panel, or a phone.
"""
import hashlib
import hmac
import importlib.util
import json
import time
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlencode

import pytest
from fastapi import HTTPException

ROOT = Path(__file__).resolve().parents[1]
HOST = "00000001-0000-4000-8000-000000000010"


def _script(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts/audit" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_lucy_prices_keep_mini_trial_and_a_cheaper_ultra():
    from app.lucy_plans import DEVICES, MAX, MINI, ULTRA, LucyIn, trial_days

    assert (DEVICES[MINI], DEVICES[MAX], DEVICES[ULTRA]) == (1, 2, 4)
    accepted = LucyIn(max_price=Decimal("300.00"), ultra_price=Decimal("400.00"), duration_days=30, trial_days=3)
    assert accepted.trial_days == 3 and accepted.duration_days == 30
    with pytest.raises(ValueError, match="выгоднее"):
        LucyIn(max_price=Decimal("100.00"), ultra_price=Decimal("400.00"))

    class Plan:
        def __init__(self, enabled, duration_days):
            self.enabled = enabled
            self.duration_days = duration_days

    assert trial_days(Plan(False, 3), requested=30, max_days=14) == 3
    assert trial_days(Plan(True, 30), requested=10, max_days=14) == 10


def _init_data(token: str, user_id: int, auth_date: int, secret_hash: str | None = None) -> str:
    user = json.dumps({"id": user_id, "username": "buyer"}, separators=(",", ":"))
    pairs = {"auth_date": str(auth_date), "user": user}
    check = "\n".join(f"{key}={pairs[key]}" for key in sorted(pairs))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    digest = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode({**pairs, "hash": secret_hash or digest})


def test_telegram_init_data_rejects_a_tampered_user_and_hides_the_token(monkeypatch):
    from app.auth_api import telegram_user_from_init_data
    from app.config import settings

    token = "123456789:telegram-test-token"
    monkeypatch.setattr(settings, "bot_token", token)
    now = int(time.time())
    parsed = telegram_user_from_init_data(_init_data(token, 42, now))
    assert parsed["id"] == 42 and parsed["username"] == "buyer"
    with pytest.raises(HTTPException) as bad:
        telegram_user_from_init_data(_init_data(token, 42, now, secret_hash="0" * 64))
    assert bad.value.status_code == 401 and token not in bad.value.detail
    with pytest.raises(HTTPException) as expired:
        telegram_user_from_init_data(_init_data(token, 42, now - 3600))
    assert expired.value.status_code == 401 and "Expired" in expired.value.detail


def test_every_autoselect_algorithm_keeps_a_proxy_fallback():
    from app.rw_autoselect import ALGORITHMS, build_template

    hosts = [HOST, "00000002-0000-4000-8000-000000000011"]
    for name in ALGORITHMS:
        built = build_template({}, hosts, name)
        balancer = built["routing"]["balancers"][0]
        assert balancer["strategy"]["type"] == name
        assert balancer["fallbackTag"] == "proxy"
        assert "direct" not in json.dumps(balancer)
        if name == "leastLoad":
            assert "burstObservatory" in built
        else:
            assert built["observatory"]["probeUrl"].startswith("https://")
    with pytest.raises(ValueError):
        build_template({}, hosts, "fastest")


def test_diagnose_plans_only_a_read_only_preflight():
    from app.rw_plan import PlanIn, build_action

    plan = PlanIn(mode="panel_node", panel_server_id=1, node_server_ids=[1], panel_domain="panel.example.com",
                  node_domain="node.example.com", acme_email="a@b.co")
    out = build_action("diagnose", plan, {1: {"name": "s", "host": "10.0.0.2"}})
    assert [(step["kind"], step["params"].get("report_only")) for step in out["steps"]] == [("preflight", True)]
    assert "compose_down" not in {step["kind"] for step in out["steps"]}


@pytest.mark.asyncio
async def test_gateway_dry_run_reorders_nothing(monkeypatch):
    from app import gateway_ops
    from app.payment_policy import PAYMENT_AGENTS

    first, second = list(PAYMENT_AGENTS)[:2]

    class Row:
        def __init__(self, provider, priority):
            self.provider = provider
            self.priority = priority
            self.updated_at = None

    class Result:
        def __init__(self, rows):
            self.rows = rows

        def scalars(self):
            return self

        def all(self):
            return self.rows

    rows = [Row(first, 10), Row(second, 20)]

    class Db:
        def __init__(self):
            self.commits = 0

        async def execute(self, *_args, **_kwargs):
            return Result(rows)

        async def commit(self):
            self.commits += 1

    async def load(_db, _key, default):
        return dict(default)

    async def report(_db, _days, _now):
        return {"providers": [
            {"provider": first, "conversion": 0.2, "orders": 20},
            {"provider": second, "conversion": 0.9, "orders": 20},
        ]}

    monkeypatch.setattr(gateway_ops, "_load", load)
    monkeypatch.setattr("app.provider_report.build_report", report)
    db = Db()
    done = await gateway_ops.auto_priority(db, datetime(2026, 12, 8, tzinfo=timezone.utc), dry_run=True, actor="test")
    assert done["changed"] is True and done["applied"] is False
    assert [row.priority for row in rows] == [10, 20]
    assert db.commits == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("available", [False, True])
async def test_database_readiness_with_a_reachable_redis(monkeypatch, tmp_path, available):
    from unittest.mock import AsyncMock

    from fastapi import HTTPException
    from sqlalchemy.ext.asyncio import create_async_engine

    from app import main as shop

    # SQLite cannot create a database in a missing directory. No machine-level service is assumed.
    path = (tmp_path if available else tmp_path / "missing") / "health.sqlite"
    engine = create_async_engine(f"sqlite+aiosqlite:///{path}")
    monkeypatch.setattr(shop, "engine", engine)
    monkeypatch.setattr(shop, "redis_client", AsyncMock())
    try:
        result = await shop.health()
        assert result["database"] is available and result["redis"] is True
        assert result["ok"] is available and result["version"]
        if available:
            assert (await shop.health_ready())["ok"] is True
        else:
            with pytest.raises(HTTPException) as failure:
                await shop.health_ready()
            assert failure.value.status_code == 503
    finally:
        await engine.dispose()


def test_compose_healthchecks_call_the_service_not_only_the_container():
    import yaml

    services = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))["services"]
    assert "pg_isready -U vpnshop -d vpnshop" in services["db"]["healthcheck"]["test"][1]
    assert "http://127.0.0.1:8000/health/ready" in services["backend"]["healthcheck"]["test"][-1]
    assert services["support_pro"]["environment"]["POSTGRES_HOST"] == "support_db"


def test_remnawave_client_uses_the_configured_panel(monkeypatch):
    from app.config import settings
    from app.remnawave import RemnawaveClient

    monkeypatch.setattr(settings, "remnawave_url", "https://panel.test")
    monkeypatch.setattr(settings, "remnawave_token", "panel-token")
    client = RemnawaveClient()
    assert client.base == "https://panel.test"
    assert client.headers["Authorization"] == "Bearer panel-token"
    assert "panel-token" not in client.base


def test_masque_is_not_described_as_a_native_panel_protocol():
    text = (ROOT / "docs/MASQUE_PANEL.md").read_text(encoding="utf-8")
    assert "Панель Remnawave этот протокол не знает" in text
    assert "магазин ведёт его сам" in text


def test_admin_role_covers_shop_operations_a_reader_does_not():
    from app.security import PERMISSIONS

    admin = PERMISSIONS["admin"]
    assert {"provision_nodes", "payments.refund", "backups.restore", "manage_users"} <= admin
    assert "payments.refund" not in PERMISSIONS["viewer"]


def test_register_keeps_every_wording_and_does_not_require_a_platform():
    module = _script("requirements_register")
    items = module.parse()
    assert len(items) == 657 and len({item["id"] for item in items}) == 657
    for item in items:
        assert item["text"].strip() and item["product"] and item["path"]
        assert item["lines"][0] <= item["lines"][1]
    assert "if record.get('platforms')" in (ROOT / "scripts/audit/requirements_register.py").read_text(encoding="utf-8")
    rendered = module.render(items[:1], {})
    assert "Платформы" not in rendered


def test_rollypay_signature_rejects_a_stale_or_altered_body(monkeypatch):
    from app.config import settings
    from app.payments import verify_rollypay

    monkeypatch.setattr(settings, "rollypay_signing_secret", "rolly-secret")
    body = b'{"amount":"100.00","order":"1"}'
    stamp = str(int(time.time()))
    sign = hmac.new(b"rolly-secret", stamp.encode() + b"." + body, hashlib.sha256).hexdigest()
    assert verify_rollypay(body, stamp, sign) is True
    assert verify_rollypay(b'{"amount":"1.00","order":"1"}', stamp, sign) is False
    assert verify_rollypay(body, str(int(time.time()) - 3600), sign) is False


def test_screenshot_checker_rejects_bytes_that_are_not_a_png():
    module = _script("check_screenshots")
    with pytest.raises(ValueError, match="Invalid PNG"):
        module.png_dimensions(b"not a png", "fake.png")


def test_status_documents_name_the_three_products_and_the_blockers():
    balanced = (ROOT / "docs/PROJECT_BALANCED_DEVELOPMENT.md").read_text(encoding="utf-8")
    assert "Корги Люси: Клиент" in balanced and "VPN Shop by Corgi Lucy" in balanced and "Lucy Admin" in balanced
    limits = (ROOT / "docs/KNOWN_LIMITATIONS.md").read_text(encoding="utf-8")
    assert "REQ-INFRA-0026" in limits and "REQ-PAY-0025" in limits
    workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "pull_request:" in workflow and "python -m pytest" in workflow
    inventory = (ROOT / "docs/PAYMENT_PROVIDER_INVENTORY.md").read_text(encoding="utf-8")
    assert "не дошла ни одна касса" in inventory and "| `PRODUCTION_VERIFIED` |" not in inventory
    manifest = json.loads((ROOT / "release-manifest.template.json").read_text(encoding="utf-8"))
    assert manifest["production_ready"] is False and manifest["signed"] is False
    assert not list((ROOT / "services").rglob("*chaos*"))
