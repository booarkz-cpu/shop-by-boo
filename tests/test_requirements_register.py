"""The requirements register (docs/REQUIREMENTS_MASTER_REGISTER.md) is built from the owner's master prompt.
A requirement cannot be dropped or reworded silently, and a PASS cannot stand without evidence."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
FILES = ['scripts/audit/requirements_register.py', 'docs/prompts/MASTER_PROMPT_V6.md', 'docs/requirements/status.json',
         'docs/requirements/register.json', 'docs/REQUIREMENTS_MASTER_REGISTER.md', 'docs/REQUIREMENTS_CHANGELOG.md']


def copy(tmp_path: Path) -> Path:
    for name in FILES:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, tmp_path / name)
    return tmp_path


def run(root: Path, *args: str):
    return subprocess.run([sys.executable, str(root / FILES[0]), *args], text=True, capture_output=True)


def test_the_committed_register_matches_the_prompt_and_the_statuses():
    result = run(ROOT, '--check')
    assert result.returncode == 0, result.stderr
    entries = json.loads((ROOT / 'docs/requirements/register.json').read_text())
    assert len(entries) == len({entry['id'] for entry in entries}) >= 653
    assert all(entry['lines'][0] <= entry['lines'][1] for entry in entries)


def test_a_requirement_removed_from_the_prompt_is_refused(tmp_path):
    root = copy(tmp_path)
    prompt = root / 'docs/prompts/MASTER_PROMPT_V6.md'
    text = prompt.read_text()
    line = 'Ни одна кнопка не должна быть декоративной или фиктивной.'
    assert line in text
    prompt.write_text(text.replace(line, '', 1))
    assert run(root, '--check').returncode == 1
    result = run(root)  # rewriting does not help either: a requirement cannot disappear
    assert result.returncode == 1 and 'пропали' in result.stderr


def test_a_pass_without_evidence_or_with_a_missing_file_is_refused(tmp_path):
    root = copy(tmp_path)
    status = root / 'docs/requirements/status.json'
    data = json.loads(status.read_text())
    data['REQ-GOV-0001'] = {'status': 'PASS', 'evidence': []}
    status.write_text(json.dumps(data))
    assert 'без доказательства' in run(root, '--check').stderr
    data['REQ-GOV-0001'] = {'status': 'PASS', 'evidence': ['docs/NO_SUCH_FILE.md']}
    status.write_text(json.dumps(data))
    assert 'доказательство не найдено' in run(root, '--check').stderr
    data['REQ-GOV-0001'] = {'status': 'BLOCKED_EXTERNAL', 'evidence': []}
    status.write_text(json.dumps(data))
    assert 'нужно примечание' in run(root, '--check').stderr


def test_only_explicit_mappings_for_the_same_document_are_accepted(tmp_path):
    root = copy(tmp_path)
    path = root / 'docs/requirements/status.json'
    def check_mapping(source, target):
        path.write_text(json.dumps({source: {'status': 'NOT_TESTED', 'canonical_id': target}}))
        return run(root)

    # Both original source positions and independent statuses stay in the rendered register.
    assert check_mapping('REQ-DOC-0016', 'REQ-ARCH-0010').returncode == 0
    register = (root / 'docs/REQUIREMENTS_MASTER_REGISTER.md').read_text()
    assert '### REQ-DOC-0016 — `NOT_TESTED`' in register
    assert 'каноническое требование `REQ-ARCH-0010`' in register
    assert len(json.loads((root / 'docs/requirements/register.json').read_text())) == 657
    for source, target in (
        ('REQ-DOC-0016', 'REQ-DOC-0016'), ('REQ-DOC-0016', 'REQ-ARCH-9999'),
        ('REQ-DOC-0016', 'REQ-ARCH-0011'), ('REQ-PAY-0007', 'REQ-PAY-0014'),
    ):
        result = check_mapping(source, target)
        assert result.returncode == 1 and source in result.stderr
        assert (root / 'docs/REQUIREMENTS_MASTER_REGISTER.md').read_text() == register
    path.write_text(json.dumps({
        'REQ-DOC-0016': {'status': 'NOT_TESTED', 'canonical_id': 'REQ-ARCH-0010'},
        'REQ-ARCH-0010': {'status': 'NOT_TESTED', 'canonical_id': 'REQ-DOC-0016'},
    }))
    assert run(root).returncode == 1


def test_the_payment_inventory_matches_the_code_and_names_what_is_missing():
    script = ROOT / 'scripts/audit/check_payment_provider_registry.py'
    result = subprocess.run([sys.executable, str(script), '--check'], text=True, capture_output=True)
    assert result.returncode == 0, result.stderr
    text = (ROOT / 'docs/PAYMENT_PROVIDER_INVENTORY.md').read_text()
    # A gateway of the checkout queue is listed as implemented; one the code does not have is never shown as working.
    assert '| YooKassa | `yookassa` | `IMPLEMENTED` |' in text
    assert '| Heleket | `heleket` | — | **Нет в коде** |' in text
    assert 'настоящими деньгами не проверена ни для одной кассы' in text


def test_spelling_requirement_is_added_without_changing_the_legacy_653_entries():
    import hashlib

    entries = json.loads((ROOT / 'docs/requirements/register.json').read_text())
    legacy = [entry for entry in entries if entry['lines'][1] <= 2499]
    serialized = json.dumps(legacy, ensure_ascii=False, indent=1) + '\n'
    assert len(legacy) == 653
    assert hashlib.sha256(serialized.encode()).hexdigest() == 'bc5acb91ac449d994313958ec80d5e8fb8251e43f0d55a89a484e0e2708d9b46'
    spelling = next(entry for entry in entries if entry['id'] == 'REQ-UI-0011')
    source = (ROOT / 'docs/prompts/MASTER_PROMPT_V6.md').read_text().splitlines()
    first, last = spelling['lines']
    requirement = '\n'.join(source[first-1:last])
    assert spelling['path'] == 'Часть IV → 41. Орфография во всех продуктах и документации'
    assert 'орфографических ошибок' in requirement and 'RU/EN/UK' in requirement
    assert hashlib.sha256(requirement.encode()).hexdigest()[:12] == spelling['sha']


def test_tabular_changelog_requirement_preserves_all_prior_654_requirements():
    import hashlib

    entries = json.loads((ROOT / 'docs/requirements/register.json').read_text())
    legacy = [entry for entry in entries if entry['lines'][1] <= 2503]
    assert len(legacy) == 654
    assert hashlib.sha256((json.dumps(legacy, ensure_ascii=False, indent=1) + '\n').encode()).hexdigest() == 'f6ba5f4d80f709d8566dbff4b0e4f4450c6828774b5151e9b2b1bb8b190b6806'
    source = (ROOT / 'docs/prompts/MASTER_PROMPT_V6.md').read_text()
    prior_source = ''.join(source.splitlines(keepends=True)[:2503])
    assert hashlib.sha256(prior_source.encode()).hexdigest() == '78ff6abc6cacbc7e6ab0b13c2cd79a6e40f4ebbe6b6b38c58a411f7beb5c540e'
    entry = next(item for item in entries if item['id'] == 'REQ-DOC-0038')
    first, last = entry['lines']
    text = '\n'.join(source.splitlines()[first-1:last])
    assert 'каждого нового релиза' in entry['path']
    assert 'всех изменений' in text and 'табличном виде' in text
    assert 'грамматических' in text and 'орфографических' in text
    assert hashlib.sha256(text.encode()).hexdigest()[:12] == entry['sha']

def test_already_accepted_requirements_are_journaled_without_raising_pass():
    journal = (ROOT / 'docs/REQUIREMENTS_CHANGELOG.md').read_text()
    status = json.loads((ROOT / 'docs/requirements/status.json').read_text())
    accepted = (
        'REQ-QA-0007', 'REQ-QA-0031', 'REQ-QA-0034', 'REQ-QA-0035',
        'REQ-DOC-0001', 'REQ-DOC-0008',
    )
    assert 'Счётчик PASS не менялся: 225 из 657' in journal
    for requirement in accepted:
        assert requirement in journal
        assert status[requirement]['status'] == 'PASS'
    assert status['REQ-GOV-0007']['status'] == 'PASS'
    assert status['REQ-GOV-0008']['status'] == 'PASS'
    assert 'docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md' in status['REQ-GOV-0007']['evidence']
    header = next(line for line in (ROOT / 'docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md').read_text().splitlines()
                  if line.startswith('| ID |'))
    for label in ('ID', 'Original wording', 'Description / section', 'Criteria', 'Dependencies',
                  'Status', 'Code / evidence references', 'Test', 'Evidence note', 'Date', 'Version'):
        assert label in header
    assert status['REQ-DOC-0003']['status'] == 'PASS'
    assert 'docs/INDEX.md' in status['REQ-DOC-0003']['evidence']
    assert status['REQ-QA-0021']['status'] == 'PASS'
    assert 'docs/SCREENSHOT_COVERAGE.md' in status['REQ-QA-0021']['evidence']
    assert 'REQ-QA-0021' in journal
    assert status['REQ-GOV-0006']['status'] == 'PASS'
    assert 'docs/PROJECT_BALANCED_DEVELOPMENT.md' in status['REQ-GOV-0006']['evidence']
    assert 'REQ-GOV-0006' in journal
    for requirement in ('REQ-ADMIN-0004', 'REQ-ADMIN-0005'):
        assert status[requirement]['status'] == 'PASS'
        assert 'docs/ADMIN_FEATURE_PARITY_MATRIX.md' in status[requirement]['evidence']
        assert requirement in journal
    for requirement in ('REQ-ADMIN-0016', 'REQ-ADMIN-0017'):
        assert status[requirement]['status'] == 'PASS'
        assert 'tests/test_incident_workflow.py' in status[requirement]['evidence']
        assert requirement in journal
    assert status['REQ-BRAND-0006']['status'] == 'PASS'
    assert 'apps/lucy-admin/web/e2e/cabinet-stage8.spec.ts' in status['REQ-BRAND-0006']['evidence']
    assert 'REQ-BRAND-0006' in journal
    assert status['REQ-BRAND-0017']['status'] == 'PASS'
    assert 'apps/lucy-admin/web/e2e/cabinet-stage8.spec.ts' in status['REQ-BRAND-0017']['evidence']
    assert 'REQ-BRAND-0017' in journal
    assert status['REQ-DOC-0029']['status'] == 'PASS'
    assert 'docs/SLO_BASELINE.md' in status['REQ-DOC-0029']['evidence']
    assert 'REQ-DOC-0029' in journal
    assert status['REQ-ARCH-0006']['status'] == 'PARTIAL'
    assert 'scripts/audit/check_architecture.py' in status['REQ-ARCH-0006']['evidence']
    for requirement in ('REQ-GOV-0001', 'REQ-GOV-0004', 'REQ-GOV-0005', 'REQ-GOV-0012',
                        'REQ-GOV-0048', 'REQ-GOV-0052', 'REQ-GOV-0054', 'REQ-GOV-0055',
                        'REQ-GOV-0060', 'REQ-GOV-0061', 'REQ-GOV-0062', 'REQ-GOV-0065',
                        'REQ-GOV-0073', 'REQ-GOV-0075', 'REQ-GOV-0084', 'REQ-GOV-0090', 'REQ-GOV-0112',
                        'REQ-GOV-0122', 'REQ-GOV-0123',
                        'REQ-PAY-0040', 'REQ-PAY-0041', 'REQ-DOC-0037'):
        assert status[requirement]['status'] == 'PASS'
        assert requirement in journal
    for requirement in ('REQ-GOV-0053', 'REQ-GOV-0069', 'REQ-GOV-0082', 'REQ-GOV-0091'):
        assert status[requirement]['status'] == 'PARTIAL'
        assert requirement in journal
    assert 'docs/MASTER_ROADMAP.md' in status['REQ-GOV-0012']['evidence']
    new_batch = (
        'REQ-GOV-0011', 'REQ-GOV-0013', 'REQ-GOV-0038', 'REQ-GOV-0064', 'REQ-GOV-0072',
        'REQ-GOV-0086', 'REQ-DOC-0012', 'REQ-QA-0008', 'REQ-QA-0049', 'REQ-QA-0050',
    )
    assert all(status[key]['status'] == 'PASS' and key in journal for key in new_batch)
    assert status['REQ-SHOP-0023']['status'] == 'PASS'
    assert 'tests/test_subscription_commerce.py' in status['REQ-SHOP-0023']['evidence']
    assert 'REQ-SHOP-0023' in journal
    for requirement in ('REQ-BRAND-0007', 'REQ-BRAND-0008', 'REQ-BRAND-0018'):
        assert status[requirement]['status'] == 'PASS'
        assert '.env.example' in status[requirement]['evidence']
        assert 'apps/lucy-admin/web/e2e/shop-brand-copy.spec.ts' in status[requirement]['evidence']
        assert requirement in journal
    assert {'services/backend/app/bot.py', 'tests/test_bot_texts.py'} <= set(status['REQ-BRAND-0008']['evidence'])
    assert status['REQ-QA-0029']['status'] == 'PASS'
    assert 'REQ-QA-0029' in journal
    assert {f'apps/lucy-admin/web/e2e/{spec}.spec.ts'
            for spec in ('all-sections', 'cabinet-design', 'content-publishing')} <= set(status['REQ-QA-0029']['evidence'])
    assert status['REQ-BRAND-0015']['status'] == 'PASS'
    assert 'REQ-BRAND-0015' in journal
    assert {'tests/test_brand_copy.py', 'apps/lucy-admin/web/e2e/shop-brand-copy.spec.ts'} <= set(status['REQ-BRAND-0015']['evidence'])
    assert status['REQ-GOV-0114']['status'] == 'PASS'
    assert 'REQ-GOV-0114' in journal
    assert {'tests/test_full_audit.py', 'tests/test_state_tracking.py'} <= set(status['REQ-GOV-0114']['evidence'])
    assert status['REQ-QA-0068']['status'] == 'PASS'
    assert 'REQ-QA-0068' in journal
    assert {'tests/test_rw_installer.py', 'apps/lucy-admin/web/e2e/rw-installer.spec.ts'} <= set(status['REQ-QA-0068']['evidence'])
    assert status['REQ-QA-0011']['status'] == 'PASS'
    assert 'REQ-QA-0011' in journal
    assert {f'docs/screenshots/cabinet/{name}.png'
            for name in ('profile-form', 'profile-saved', 'renewal-selection', 'renewal-result')} <= set(status['REQ-QA-0011']['evidence'])
    assert status['REQ-ARCH-0008']['status'] == 'PASS'
    assert 'REQ-ARCH-0008' in journal
    assert {'docs/architecture/SERVICE_CONTRACTS.md', 'tests/test_architecture_docs.py'} <= set(status['REQ-ARCH-0008']['evidence'])
    assert status['REQ-GOV-0018']['status'] == 'PASS'
    assert 'REQ-GOV-0018' in journal
    assert {'docs/REPOSITORY_AUDIT.md', 'docs/MIGRATION_MAPPING.md', 'docs/OWNER_DECISIONS.md'} <= set(
        status['REQ-GOV-0018']['evidence']
    )
    assert status['REQ-SHOP-0012']['status'] == 'PASS'
    assert 'REQ-SHOP-0012' in journal
    assert {'tests/test_account_merge.py', 'tests/test_account_sync.py', 'tests/test_push.py',
            'apps/lucy-admin/web/e2e/cabinet-design.spec.ts'} <= set(status['REQ-SHOP-0012']['evidence'])
    for identity, test in {
        'REQ-QA-0023': 'tests/test_full_audit.py::test_green_consistency_keeps_unfinished_products_and_strict_release_gate',
        'REQ-QA-0025': 'tests/test_workflows_parse.py::test_autonomous_audit_checks_its_own_outputs_and_retains_failures',
        'REQ-QA-0026': 'tests/test_full_audit.py::test_saved_audit_detects_damage_without_replacing_evidence',
        'REQ-PERF-0004': 'tests/test_webhook_capacity.py::test_default_burst_handles_eight_now_and_eight_after_release',
        'REQ-PERF-0005': 'tests/test_admin_coverage_finance.py::test_external_costs_are_separate_from_variable_provider_fees',
        'REQ-ARCH-0020': 'tests/test_architecture_docs.py::test_every_decision_record_has_the_required_parts',
        'REQ-ARCH-0005': 'tests/test_architecture_docs.py::test_domain_contracts_cover_every_context_route_and_table',
        'REQ-GOV-0105': 'tests/test_full_audit.py::test_entire_register_has_explicit_decisions_and_verifiable_references',
        'REQ-GOV-0108': 'tests/test_requirement_batch_client_ops.py::test_operating_costs_identify_usage_sources_and_responsibilities',
        'REQ-GOV-0120': 'tests/test_project_matrices.py::test_every_open_item_names_the_reason_in_the_workload_report',
    }.items():
        assert status[identity]['status'] == 'PASS'
        assert identity in journal and test in status[identity]['evidence']
    vault = 'apps/vpn-client/android/app/src/test/java/shop/corgi/client/data/VaultFailureTest.kt'
    assert status['REQ-QA-0061']['status'] == 'PASS' and 'REQ-QA-0061' in journal
    assert vault in status['REQ-QA-0061']['evidence']
    assert 'fun rejectedImportsKeepAllSavedBytesAndTheManualServerAfterReopening(' in (ROOT / vault).read_text()
    journey = 'tests/test_e2e_v2.py::test_telegram_start_to_support_and_renewal'
    assert status['REQ-SHOP-0032']['status'] == 'PASS' and 'REQ-SHOP-0032' in journal
    assert journey in status['REQ-SHOP-0032']['evidence']
    polling = 'tests/test_telegram_bot.py::test_polling_replays_and_timeout_over_http'
    assert status['REQ-SHOP-0025']['status'] == 'PASS' and 'REQ-SHOP-0025' in journal
    assert {polling, 'services/backend/app/bot_polling.py'} <= set(status['REQ-SHOP-0025']['evidence'])
    assert status['REQ-GOV-0045']['status'] == 'PASS' and 'REQ-GOV-0045' in journal
    assert {'tests/live/test_telegram_live.py', 'apps/lucy-admin/web/e2e/cabinet-design.spec.ts',
            'apps/lucy-admin/web/e2e/miniapp-launch.ts'} <= set(status['REQ-GOV-0045']['evidence'])
    permission_ui = 'apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/ClientScreensTest.kt'
    assert status['REQ-CLIENT-0027']['status'] == 'PASS' and 'REQ-CLIENT-0027' in journal
    assert {permission_ui, 'apps/vpn-client/android/app/src/main/AndroidManifest.xml',
            'tests/test_requirement_batch_client_ops.py', 'docs/ru/new/CLIENT_PRIVACY.md'} <= set(
        status['REQ-CLIENT-0027']['evidence']
    )
    assert 'fun explainsVpnPermissionBeforeRequestAndAllowsCancellingInEachLanguage(' in (ROOT / permission_ui).read_text()
    for identity in ('REQ-DOC-0002', 'REQ-DOC-0009'):
        assert status[identity]['status'] == 'PASS'
        assert 'scripts/export_wiki.py' in status[identity]['evidence']
        assert 'tests/test_wiki_export.py' in status[identity]['evidence']
        assert f'{identity} переведено из `PARTIAL` в `PASS`' in journal
    recovery = status["REQ-INFRA-0035"]
    assert recovery["status"] == "PASS" and "REQ-INFRA-0035 переведено" in journal
    assert {"docs/ru/DISASTER_RECOVERY.md", "tests/test_recovery_runbook.py", "scripts/ci/restore-drill.sh"} <= set(recovery["evidence"])
    for number in (1, 2, 9, 14, 19):
        key = f"REQ-BRAND-{number:04d}"
        assert status[key]["status"] == "PASS" and key in journal
        assert {"tests/test_brand_copy.py", "apps/lucy-admin/web/e2e/shop-brand-copy.spec.ts"} <= set(status[key]["evidence"])
        if number in (9, 19):
            assert "tests/test_payment_methods.py" in status[key]["evidence"]
    assert sum(item.get('status') == 'PASS' for item in status.values()) >= 308


def test_owner_single_pr_and_release_readiness_keep_all_prior_655_entries():
    import hashlib

    entries = json.loads((ROOT / 'docs/requirements/register.json').read_text())
    old = [entry for entry in entries if entry['lines'][1] <= 2507]
    assert len(old) == 655
    assert hashlib.sha256((json.dumps(old, ensure_ascii=False, indent=1) + '\n').encode()).hexdigest() == '040873183f0be026c6df7cd68af4081f82cf5b43e68b5482d88598dca89d8d98'
    source = (ROOT / 'docs/prompts/MASTER_PROMPT_V6.md').read_text()
    assert hashlib.sha256(''.join(source.splitlines(keepends=True)[:2507]).encode()).hexdigest() == '0976b9b0428538a5953c0a55210f768cff900a0c4476db9a713877c39516e314'
    for identity in ('REQ-GOV-0124', 'REQ-GOV-0125'):
        entry = next(item for item in entries if item['id'] == identity)
        first, last = entry['lines']
        text = '\n'.join(source.splitlines()[first-1:last])
        assert hashlib.sha256(text.encode()).hexdigest()[:12] == entry['sha']


def test_duplicate_decision_is_rejected_before_rendering(tmp_path):
    root = copy(tmp_path)
    path = root / FILES[2]
    path.write_text('{"REQ-GOV-0001":{"status":"FAIL"},' + path.read_text()[1:])
    for args in [(), ("--check",)]:
        result = run(root, *args)
        assert result.returncode == 1 and "Duplicate" in result.stderr and "REQ-GOV-0001" in result.stderr
        assert "Traceback" not in result.stderr
