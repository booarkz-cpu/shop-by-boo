"""NOT_TESTED batch: client node choice, node failure, lock, one-component removal, locales.

The tests exercise code that already ships. They do not start a VDS, a phone, or a payment provider.
"""
import hashlib
import inspect
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.etree import ElementTree

import pytest

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 8, 9, 0, tzinfo=timezone.utc)
BAD = "00000001-0000-4000-8000-000000000001"
GOOD = "00000002-0000-4000-8000-000000000002"
UNKNOWN = "00000003-0000-4000-8000-000000000003"

CATALOGUE = (
    "docs/REQUIREMENTS_MASTER_REGISTER.md",
    "docs/REQUIREMENTS_CHANGELOG.md",
    "docs/SOURCE_TRACEABILITY_MATRIX.md",
    "docs/architecture/SYSTEM_OVERVIEW.md",
    "docs/architecture/CONTEXT_MAP.md",
    "docs/architecture/CONTAINER_DIAGRAM.md",
    "docs/architecture/DATA_FLOW.md",
    "docs/architecture/DOMAIN_BOUNDARIES.md",
    "docs/architecture/API_CATALOG.md",
    "docs/architecture/EVENT_CATALOG.md",
    "docs/architecture/THREAT_MODEL.md",
    "docs/architecture/DEPLOYMENT_TOPOLOGY.md",
    "docs/SECURITY_BASELINE.md",
    "docs/PRIVACY_DATA_MAP.md",
    "docs/DISASTER_RECOVERY.md",
    "docs/INCIDENT_RESPONSE.md",
    "docs/OBSERVABILITY.md",
    "docs/SLO_BASELINE.md",
    "docs/RELEASE_PROCESS.md",
    "docs/UPGRADE_ROLLBACK.md",
    "docs/MOBILE_RELEASE_GUIDE.md",
    "docs/ACCESSIBILITY_AUDIT.md",
    "docs/PERFORMANCE_BASELINE.md",
    "docs/SBOM_AND_LICENSES.md",
)


def _between(text: str, start: str, end: str) -> str:
    begin = text.index(start)
    return text[begin:text.index(end, begin)]


def test_android_auto_choice_uses_least_ping_without_calling_the_shop():
    builder = (ROOT / "apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/ConfigBuilder.kt").read_text(encoding="utf-8")
    unit = (ROOT / "apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/ConfigBuilderTest.kt").read_text(encoding="utf-8")
    assert 'const val AUTO = "auto"' in builder
    assert '"type", "leastPing"' in builder and "probeURL" in builder
    assert "api/me" not in builder and "DATABASE_URL" not in builder
    assert "ConfigBuilder.AUTO" in unit and "leastPing" in unit


def test_app_lock_does_not_stop_the_vpn_service():
    activity = (ROOT / "apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/MainActivity.kt").read_text(encoding="utf-8")
    lock = (ROOT / "apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/AppLock.kt").read_text(encoding="utf-8")
    unit = (ROOT / "apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/AppLockTest.kt").read_text(encoding="utf-8")
    for start, end in (
        ("override fun onStop()", "override fun onPause()"),
        ("override fun onPause()", "/** The system prompt"),
        ("fun authenticate(", "private var pendingUnlock"),
        ("private fun unlock()", "/** v1.8.0"),
    ):
        assert "ClientVpnService.stop" not in _between(activity, start, end)
    assert "Vpn" not in lock and "fun locked(" in lock
    assert "AppLock.locked(" in unit


def test_standalone_client_documents_every_declared_android_permission():
    manifest_path = ROOT / "apps/vpn-client/android/app/src/main/AndroidManifest.xml"
    manifest = ElementTree.parse(manifest_path).getroot()
    namespace = "{http://schemas.android.com/apk/res/android}"
    declared = {permission.attrib[namespace + "name"] for permission in manifest.findall("uses-permission")}
    service = next(
        service for service in manifest.findall("./application/service")
        if service.get(namespace + "name") == ".vpn.ClientVpnService"
    )
    declared.add(service.attrib[namespace + "permission"])

    privacy = (ROOT / "docs/ru/new/CLIENT_PRIVACY.md").read_text(encoding="utf-8")
    permissions = _between(privacy, "## Разрешения", "## Как проверено")
    documented = set(re.findall(r"`(android\.permission\.[A-Z_]+)`", permissions))
    assert declared == documented


class _Rows:
    def __init__(self, rows):
        self.rows = rows

    def scalars(self):
        return self

    def all(self):
        return self.rows


class _Db:
    def __init__(self, rows=()):
        self.rows = list(rows)

    async def execute(self, *_args, **_kwargs):
        return _Rows(self.rows)

    async def commit(self):
        return None


class _Panel:
    def __init__(self):
        self.restarted = []

    async def restart_node(self, uuid):
        self.restarted.append(uuid)
        if uuid == BAD:
            raise RuntimeError("node agent refused")


def _stamp(moment: datetime) -> str:
    return moment.replace(microsecond=0).isoformat()


@pytest.mark.asyncio
async def test_one_node_restart_failure_leaves_the_other_nodes(monkeypatch):
    from app import node_health, observation_state

    saved = {}
    panel = _Panel()
    earlier = _stamp(NOW - timedelta(minutes=10))

    async def load(_db, key, default):
        if key == node_health.CONFIG_KEY:
            return dict(node_health.DEFAULT_CONFIG)
        return {"nodes": {
            BAD: {"name": "bad", "down_since": earlier},
            GOOD: {"name": "good", "down_since": earlier, "alerted_at": earlier},
        }, "agents": {}}

    async def save(_db, key, state):
        saved[key] = state

    async def snapshot(**_kwargs):
        return {"inventory_complete": True, "nodes": [
            {"uuid": BAD, "name": "bad", "status": "offline"},
            {"uuid": UNKNOWN, "name": "quiet", "status": "unknown"},
            {"uuid": GOOD, "name": "good", "status": "online"},
        ]}

    async def record(*_args, **_kwargs):
        return True

    monkeypatch.setattr(node_health, "_load", load)
    monkeypatch.setattr(node_health, "_save", save)
    monkeypatch.setattr(node_health, "node_snapshot", snapshot)
    monkeypatch.setattr(observation_state, "record", record)
    done = await node_health.monitor_pass(_Db(), NOW, panel=panel, sender=lambda _text: _async_none())
    assert panel.restarted == [BAD]
    assert done["restarted"] == []
    assert done["recovered"] == [GOOD]
    state = saved[node_health.STATE_KEY]["nodes"]
    assert state[BAD]["last_error"] == "node agent refused"
    assert "down_since" not in state[GOOD]
    assert UNKNOWN not in state


async def _async_none():
    return None


@pytest.mark.asyncio
async def test_a_failed_node_snapshot_does_not_restart_anyone(monkeypatch):
    from app import node_health, observation_state

    panel = _Panel()

    async def load(_db, key, default):
        if key == node_health.CONFIG_KEY:
            return dict(node_health.DEFAULT_CONFIG)
        return {"nodes": {}, "agents": {}}

    async def snapshot(**_kwargs):
        return {"error": "panel down", "inventory_complete": False, "nodes": [
            {"uuid": GOOD, "name": "good", "status": "online"}]}

    async def record(*_args, **_kwargs):
        return True

    monkeypatch.setattr(node_health, "_load", load)
    monkeypatch.setattr(node_health, "node_snapshot", snapshot)
    monkeypatch.setattr(observation_state, "record", record)
    done = await node_health.monitor_pass(_Db(), NOW, panel=panel, sender=lambda _text: _async_none())
    assert done["error"] == "panel down"
    assert panel.restarted == []


def test_removing_one_component_plans_only_that_component():
    from app.rw_plan import PlanIn, build_action

    servers = {1: {"name": "s", "host": "10.0.0.1"}}
    plan = PlanIn(mode="panel_node", panel_server_id=1, node_server_ids=[1], panel_domain="panel.example.com",
                  node_domain="node.example.com", acme_email="a@b.co", remove_component="node")
    out = build_action("remove_component", plan, servers)
    assert [(step["kind"], step["params"].get("component")) for step in out["steps"]] == [("compose_down", "node")]
    assert "/opt/remnanode" in out["title"]
    proxy = plan.model_copy(update={"remove_component": "proxy"})
    proxy_out = build_action("remove_component", proxy, servers)
    assert [(step["kind"], step["params"].get("component")) for step in proxy_out["steps"]] == [("compose_down", "proxy")]
    missing = plan.model_copy(update={"remove_component": "xray_checker"})
    with pytest.raises(ValueError, match="нет на серверах"):
        build_action("remove_component", missing, servers)


def test_locale_catalogues_have_the_same_keys_in_three_languages():
    for name in ("user.json", "admin.json"):
        data = json.loads((ROOT / "packages/localization" / name).read_text(encoding="utf-8"))
        assert set(data) == {"ru", "en", "uk"}
        assert set(data["en"]) == set(data["ru"]) == set(data["uk"])
        assert data["ru"]["app_name"] and data["en"]["app_name"] and data["uk"]["app_name"]


@pytest.mark.asyncio
async def test_a_second_dangerous_approval_sees_the_busy_server():
    from app import rw_api

    class Inst:
        def __init__(self, row_id, server_ids):
            self.id = row_id
            self.server_ids = server_ids

    rows = [Inst(1, [10, 11]), Inst(2, [11])]
    assert await rw_api._busy(_Db(rows), [10, 11]) == [10, 11]
    assert await rw_api._busy(_Db(rows), [10, 11], exclude=1) == [11]
    assert await rw_api._busy(_Db(rows), [12]) == []
    assert "уже идёт другая установка" in inspect.getsource(rw_api.approve)


def test_freekassa_notification_rejects_a_foreign_amount_and_address(monkeypatch):
    from app.config import settings
    from app.payments import FreekassaProvider, SignatureVerificationError

    monkeypatch.setattr(settings, "freekassa_secret2", "word-two")
    monkeypatch.setattr(settings, "freekassa_shop_id", "42")
    monkeypatch.setattr(settings, "freekassa_webhook_ip_allowlist", "203.0.113.9")
    sign = hashlib.md5(b"42:100.00:word-two:order-1", usedforsecurity=False).hexdigest()
    params = {"MERCHANT_ID": "42", "AMOUNT": "100.00", "MERCHANT_ORDER_ID": "order-1", "SIGN": sign}
    provider = FreekassaProvider()
    assert provider.verify_notification(dict(params), "203.0.113.9")["AMOUNT"] == "100.00"
    with pytest.raises(SignatureVerificationError):
        provider.verify_notification({**params, "AMOUNT": "1.00"}, "203.0.113.9")
    with pytest.raises(SignatureVerificationError):
        provider.verify_notification(dict(params), "198.51.100.4")


def test_postgres19_move_keeps_the_old_volume_when_restore_fails():
    script = (ROOT / "scripts/upgrade-postgres19.sh").read_text(encoding="utf-8")
    assert "docker volume rm" not in script
    assert "restore failed; PostgreSQL 18 volume" in script and "is untouched" in script
    assert "PG19_ROLLBACK" in script


def test_privacy_export_requires_the_user_and_does_not_sign_a_download():
    from app.operations_api import privacy_export

    source = inspect.getsource(privacy_export)
    assert "user_from_token" in source
    assert "UserSession.token" not in source and "password" not in source
    assert 'download_path":f"/api/me/support/attachments/' in source
    assert "signature" not in source and "ttl" not in source


def test_install_guide_names_the_vds_steps_without_claiming_a_live_run():
    text = (ROOT / "docs/INSTALL_STEPS.md").read_text(encoding="utf-8")
    assert "## 1." in text and "## 2. Подключитесь к VDS" in text
    assert "ssh root@SERVER_IP" in text and "scripts/test-up.sh" in text


def test_readmes_and_license_exist_and_the_release_is_not_marked_ready():
    for name in ("README.md", "README.en.md", "README.uk.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "VPN Shop by Corgi Lucy" in text
    assert "Corgi Lusi VPN Shop Source License" in (ROOT / "LICENSE").read_text(encoding="utf-8")
    manifest = json.loads((ROOT / "release-manifest.template.json").read_text(encoding="utf-8"))
    assert manifest["production_ready"] is False
    assert manifest["signed"] is False


def test_catalogue_covers_all_documents_required_by_the_master_prompt():
    import re

    prompt = (ROOT / "docs/prompts/MASTER_PROMPT_V6.md").read_text(encoding="utf-8")
    section = _between(prompt, "## 37. Полный каталог документов и артефактов", "## 38.")
    assert set(CATALOGUE) == set(re.findall(r"^- `(docs/[^`]+)`$", section, re.MULTILINE))
    for path in CATALOGUE:
        assert (ROOT / path).stat().st_size > 400, path


def test_shop_and_support_use_different_databases():
    from app.config import Settings

    url = Settings.model_fields["database_url"].default
    assert url.endswith("@db:5432/vpnshop")
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "POSTGRES_DB: vpnshop" in compose
    assert "POSTGRES_DB: support" in compose
    assert "POSTGRES_HOST: support_db" in compose
    assert "postgres19_data:/var/lib/postgresql" in compose
    assert "support_postgres19_data:/var/lib/postgresql" in compose
    support = (ROOT / "services/support-pro/app/db.py").read_text(encoding="utf-8")
    assert "POSTGRES_DB', 'support'" in support
    boundaries = (ROOT / "docs/architecture/DOMAIN_BOUNDARIES.md").read_text(encoding="utf-8")
    assert "Магазин и Support Pro" in boundaries and "Клиент VPN и магазин" in boundaries
    check = subprocess.run([sys.executable, "scripts/audit/check_architecture.py", "--check"], cwd=ROOT, capture_output=True, text=True)
    assert check.returncode == 0, check.stderr


def test_source_trace_covers_every_requirement_once():
    register = json.loads((ROOT / "docs/requirements/register.json").read_text(encoding="utf-8"))
    matrix = (ROOT / "docs/SOURCE_TRACEABILITY_MATRIX.md").read_text(encoding="utf-8")
    assert "Всего требований: **657**." in matrix
    assert "ровно один раз" in matrix
    found = {}
    for line in matrix.splitlines():
        if not line.startswith("| `REQ-"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        found[cells[0].strip("`")] = cells[1]
    assert set(found) == {item["id"] for item in register}
    for item in register:
        assert item["sha"] in found[item["id"]]


def test_playwright_specs_are_classified_as_test_evidence():
    matrix = (ROOT / "docs/SOURCE_TRACEABILITY_MATRIX.md").read_text(encoding="utf-8")
    expectations = {
        "REQ-UI-0007": "apps/lucy-admin/web/e2e/cabinet-design.spec.ts",
        "REQ-UI-0010": "apps/lucy-admin/web/e2e/rw-installer.spec.ts",
        "REQ-QA-0068": "apps/lucy-admin/web/e2e/rw-installer.spec.ts",
    }
    for requirement, path in expectations.items():
        row = next(line for line in matrix.splitlines() if line.startswith(f"| `{requirement}` |"))
        columns = row.removeprefix("| ").removesuffix(" |").split(" | ")
        assert f"`{path}`" in columns[4]
        assert f"`{path}`" not in columns[3]


def test_status_counts_match_the_register_and_untested_rows_have_no_evidence():
    register = json.loads((ROOT / "docs/requirements/register.json").read_text(encoding="utf-8"))
    status = json.loads((ROOT / "docs/requirements/status.json").read_text(encoding="utf-8"))
    summary = (ROOT / "docs/IMPLEMENTATION_STATUS.md").read_text(encoding="utf-8")
    counts = {}
    for item in register:
        record = status.get(item["id"])
        label = record["status"] if record else "NOT_TESTED"
        counts[label] = counts.get(label, 0) + 1
        if record is None:
            continue
        assert record["status"]
        if record["status"] != "PASS":
            assert record.get("note")
    for label in ("PASS", "PARTIAL", "NOT_IMPLEMENTED", "NOT_TESTED", "BLOCKED_EXTERNAL", "BLOCKED_SECRETS"):
        assert f"| `{label}` | {counts[label]} |" in summary
    assert counts["NOT_TESTED"] > 0
    limitations = (ROOT / "docs/KNOWN_LIMITATIONS.md").read_text(encoding="utf-8")
    assert "REQ-INFRA-0026" in limitations and "REQ-PAY-0025" in limitations
    assert (ROOT / "docs/EXTERNAL_DEPENDENCIES.md").is_file()


def test_requirements_are_still_657_and_deletion_is_refused_by_the_register_suite():
    register = json.loads((ROOT / "docs/requirements/register.json").read_text(encoding="utf-8"))
    assert len(register) == 657 and len({item["id"] for item in register}) == 657
    journal = (ROOT / "docs/REQUIREMENTS_CHANGELOG.md").read_text(encoding="utf-8")
    assert "Требования из реестра не удаляются" in journal
    suite = (ROOT / "tests/test_requirements_register.py").read_text(encoding="utf-8")
    assert "def test_a_requirement_removed_from_the_prompt_is_refused" in suite


def test_provider_inventory_keeps_every_named_provider():
    check = subprocess.run(
        [sys.executable, "scripts/audit/check_payment_provider_registry.py", "--check"],
        cwd=ROOT, capture_output=True, text=True)
    assert check.returncode == 0, check.stderr or check.stdout
    text = (ROOT / "docs/PAYMENT_PROVIDER_INVENTORY.md").read_text(encoding="utf-8")
    assert "| `PRODUCTION_VERIFIED` |" not in text
    assert "не дошла ни одна касса" in text
    assert "| Heleket |" in text and "**Нет в коде**" in text
    assert "| FreeKassa |" in text and "`IMPLEMENTED`" in text
    workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "image: postgres:19.0-alpine@" in workflow
    assert "python -m pytest" in workflow and "hunspell" in workflow


def test_operating_costs_identify_usage_sources_and_responsibilities():
    import re
    import yaml

    guide = (ROOT / "docs/EXTERNAL_DEPENDENCIES.md").read_text(encoding="utf-8")
    _, heading, remaining = guide.partition("## Расходы и эксплуатация")
    assert heading
    section = remaining.split("\n## ", 1)[0]
    rows = [line[2:-2].split(" | ") for line in section.splitlines() if line.startswith("| ")][2:]
    assert rows and all(len(row) == 4 and all(cell.strip() for cell in row) for row in rows)
    costs = {row[0]: row[1:] for row in rows}
    assert len(costs) == len(rows)
    config = (ROOT / "services/backend/app/config.py").read_text(encoding="utf-8")
    aliases = set(re.findall(r'alias="([A-Z0-9_]+)"', config))
    for name, keys in {
        "Внешние API": {"REMNAWAVE_URL", "BOT_TOKEN", "YANDEX_CLIENT_ID"},
        "Почта": {"SMTP_HOST"}, "Push": {"APNS_KEY_ID", "FCM_PROJECT_ID"},
        "Резервные копии": {"BACKUP_S3_ENABLED", "S3_BUCKET"},
        "Мониторинг": {"METRICS_ENABLED"},
    }.items():
        assert keys <= aliases
        assert keys <= set(re.findall(r"`([A-Z0-9_]+)`", costs[name][1]))
    assert "SMS" in costs and "услов" in costs["SMS"][0].lower()
    assert "PAYMENT_PROVIDER_INVENTORY.md" in costs["Платежи"][1]
    assert "node_autoscale.py" in costs["Серверы и трафик"][1]
    assert "MOBILE_RELEASE_GUIDE.md" in costs["Мобильные сборки"][1]
    workflow = yaml.safe_load((ROOT / ".github/workflows/autonomous-audit.yml").read_text(encoding="utf-8"))
    upload = next(step for step in workflow["jobs"]["audit"]["steps"] if "upload-artifact@" in step.get("uses", ""))
    assert f'{upload["with"]["retention-days"]} дней' in costs["GitHub Actions"][1]
