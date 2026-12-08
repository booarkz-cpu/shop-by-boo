"""3.1.1 staging gate instructions and secret-preservation contracts."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_version_311_is_first():
    (ROOT / "scripts/build-release.sh").read_text()
    (ROOT / "infrastructure/deployment/install-vps.sh").read_text()


# Blank staging secrets, refusals and the redacted output: tests/test_behaviour_plans_privacy.py (BACKLOG A1).


def test_runner_prints_checkout_and_image_has_curl():
    host = (ROOT / "scripts/staging-e2e.sh").read_text()
    image = (ROOT / "services/backend/scripts/staging-e2e.sh").read_text()
    assert host == image
    for text in (host, image):
        assert "[CHECKOUT]" in text
        assert "[INCOMPLETE]" in text
        assert "startswith('https://')" in text
        assert "awaiting_checkout" in text
        assert "в контейнере backend нет curl" in text
    docker = (ROOT / "services/backend/Dockerfile").read_text()
    assert "curl" in docker
    assert "COPY scripts/staging-e2e.sh ./staging-e2e.sh" in docker


def test_admin_requires_sandbox_confirmation():
    ui = (ROOT / "apps/lucy-admin/web/src/main.tsx").read_text()
    i18n = (ROOT / "apps/lucy-admin/web/src/i18n.tsx").read_text()
    assert "Подтверждаю sandbox-ключи" in ui
    assert "staging_confirmed:!!cfg.staging_confirmed" in ui
    assert "staging_confirmed:true" not in ui
    assert "client-logo" not in ui
    assert "Подтвердите, что это sandbox-ключи" in ui
    assert i18n.count('"Подтверждаю sandbox-ключи"') == 1
    assert "I confirm these are sandbox keys" in i18n


def test_docs_explain_gate_and_install_in_both_languages():
    steps = (ROOT / "docs/archive/INSTALL_STEPS_BEFORE_ALPHA_6.md").read_text()
    instruction = (ROOT / "docs/archive/INSTRUCTION_BEFORE_ALPHA_6.md").read_text()
    readme = (ROOT / "docs/archive/README_BEFORE_WORKSPACE.md").read_text()
    security = (ROOT / "docs/archive/SECURITY_BEFORE_ALPHA_6.md").read_text()
    notes = (ROOT / "docs/archive/root/RELEASE_NOTES_V3_1_1.md").read_text()
    docs = (ROOT / "docs/archive/DOCUMENTATION_BEFORE_ALPHA_6.md").read_text()
    assert "## Русский" in steps and "## English" in steps
    assert "sudo bash install.sh" in steps
    assert "INSTALL_NONINTERACTIVE" in steps
    assert "BASE_DOMAIN" in steps and "CABINET_DOMAIN" in steps
    assert "Разрешить реальные платежи" in steps
    assert "Allow live payments" in steps
    assert instruction.count("## 9.15.") == 2
    assert "FULL_E2E_PASS" in instruction
    assert "Разрешить реальные платежи" in instruction
    assert "Allow live payments" in instruction
    assert "Сначала необходимо успешно завершить полный staging E2E" in instruction
    assert "Результат staging E2E устарел" in instruction
    assert "3.1.1" in readme and "3.1.0" in readme and "3.0.1" in readme
    assert "docs/INSTALL_STEPS.md" in readme and "9.15" in readme
    assert "личный кабинет" in readme and "Конструктор тарифов" in readme
    assert "3.1.1" in security and "[скрыто]" in security and "FULL_E2E_PASS" in security
    assert "3.1.0" in security
    assert "3.1.1" in notes and "Русский" in notes and "English" in notes
    assert "2.10.0" in notes and "2.12.0" in notes and "0038_v2_6_0_platform" in notes
    assert "docs/INSTALL_STEPS.md" in docs and "RELEASE_NOTES_V3_1_1.md" in docs
