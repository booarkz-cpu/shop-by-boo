"""NOT_TESTED batch: registry rules and payment boundaries that the code already decides.

These tests read the register, the release manifest and the payment models. They do not
call a payment provider and do not mark a live charge as verified.
"""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def register():
    spec = importlib.util.spec_from_file_location(
        "requirements_register", ROOT / "scripts/audit/requirements_register.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_prompt_requirement_has_one_stable_id_and_source_lines():
    module = register()
    items = module.parse()
    ids = [item["id"] for item in items]
    assert len(ids) == 657 and len(set(ids)) == 657
    for item in items:
        assert item["lines"][0] <= item["lines"][1]
        assert item["text"].strip()
        assert item["sha"]
    supplement = next(item for item in items if item["id"] == "REQ-GOV-0061")
    assert "version" in supplement["text"] and "3.0" in supplement["text"]


def test_acceptance_checklist_and_status_summary_match_the_register():
    module = register()
    items = module.parse()
    status = json.loads((ROOT / "docs/requirements/status.json").read_text(encoding="utf-8"))
    checklist = (ROOT / "docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md").read_text(encoding="utf-8")
    summary = (ROOT / "docs/IMPLEMENTATION_STATUS.md").read_text(encoding="utf-8")
    for item in items:
        assert f"| {item['id']} |" in checklist
    counts = {}
    for item in items:
        name = status.get(item["id"], {}).get("status", "NOT_TESTED")
        counts[name] = counts.get(name, 0) + 1
    for name, count in counts.items():
        assert f"| `{name}` | {count} |" in summary


def test_release_manifest_does_not_claim_the_queue_is_finished():
    manifest = json.loads((ROOT / "release-manifest.template.json").read_text(encoding="utf-8"))
    for flag in ("production_ready", "full_function_transfer", "production_e2e_verified", "signed"):
        assert manifest[flag] is False


def test_three_products_are_equal_in_the_planning_rules():
    text = (ROOT / "docs/PROJECT_BALANCED_DEVELOPMENT.md").read_text(encoding="utf-8")
    assert "равную продуктовую значимость" in text
    assert "P0–P5" in text


def test_state_documents_are_not_empty_placeholders():
    for name in ("IMPLEMENTATION_STATUS.md", "MASTER_ROADMAP.md", "KNOWN_LIMITATIONS.md"):
        text = (ROOT / "docs" / name).read_text(encoding="utf-8")
        assert len(text) > 400
        assert "TODO" not in text
        assert "ещё нет файла" not in text


def test_known_limitations_name_every_blocked_requirement():
    status = json.loads((ROOT / "docs/requirements/status.json").read_text(encoding="utf-8"))
    limits = (ROOT / "docs/KNOWN_LIMITATIONS.md").read_text(encoding="utf-8")
    blocked = [key for key, record in status.items() if str(record.get("status", "")).startswith("BLOCKED_")]
    assert blocked
    for key in blocked:
        assert f"`{key}`" in limits


def test_sandbox_payments_are_refused_when_the_process_is_production(monkeypatch):
    from services.backend.app import sandbox_mode

    monkeypatch.setattr(sandbox_mode.settings, "payments_sandbox", True, raising=False)
    monkeypatch.setattr(sandbox_mode.settings, "app_env", "production", raising=False)
    monkeypatch.setattr(sandbox_mode.settings, "yookassa_shop_id", "shop", raising=False)
    monkeypatch.setattr(sandbox_mode.settings, "yookassa_secret_key", "secret", raising=False)
    assert sandbox_mode.payments_sandbox_allowed() is False
    assert sandbox_mode.sandbox_checkout_requested("yookassa") is False
    monkeypatch.setattr(sandbox_mode.settings, "app_env", "test", raising=False)
    assert sandbox_mode.payments_sandbox_allowed() is True
    assert sandbox_mode.sandbox_checkout_requested("yookassa") is False
    assert sandbox_mode.sandbox_checkout_requested("sandbox") is True


def test_payment_tables_keep_amounts_and_do_not_keep_card_numbers():
    from services.backend.app import models

    payment = {column.name for column in models.Payment.__table__.columns}
    assert {"order_id", "idempotency_key", "amount", "currency", "provider", "status"} <= payment
    forbidden = {"pan", "cvv", "cvc", "card_number", "card_pan"}
    for model in (models.Payment, models.PaymentProviderEvent, models.RefundRequest, models.AutoRenewMethod):
        names = {column.name for column in model.__table__.columns}
        assert forbidden.isdisjoint(names)
    assert models.AutoRenewMethod.external_token_encrypted is not None
    for missing in ("Order", "PaymentAttempt", "ProviderTransaction", "SubscriptionEntitlement", "ReconciliationRecord", "OutboxMessage"):
        assert not hasattr(models, missing)
    assert hasattr(models, "PaymentProviderEvent")
    assert hasattr(models, "RefundRequest")
    assert "circuit_open_until" in {column.name for column in models.PaymentProviderHealth.__table__.columns}


def test_ordinary_logs_mask_tokens_keys_and_bearer_values():
    from services.backend.app.log_redact import redact_patterns

    token = redact_patterns("token=supersecretvalue")
    bearer = redact_patterns("Authorization: Bearer abcdefghijklmnop")
    bot = redact_patterns("bot 123456789:AAHexampletokenvalue123456789012345")
    assert "supersecretvalue" not in token and "***" in token
    assert "abcdefghijklmnop" not in bearer and "***" in bearer
    assert "AAHexampletokenvalue" not in bot and "***" in bot


def test_recurring_charge_does_not_start_a_second_attempt_while_the_first_is_open():
    text = (ROOT / "services/backend/app/schedulers.py").read_text(encoding="utf-8")
    guard = 'if existing.status not in {"failed","canceled","cancelled"}:'
    assert guard in text
    assert text.index("existing=attempts[0] if attempts else None") < text.index(guard)
    assert "Never create a second charge while the newest provider attempt" in text
    assert "creation_unknown" in text
    assert "operator reconciliation required" in text
