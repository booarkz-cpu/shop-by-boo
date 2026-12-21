"""REQ-INFRA-0035. Keep the operator runbook aligned with the actual restore interfaces."""
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GUIDE = (ROOT / 'docs/ru/DISASTER_RECOVERY.md').read_text()
DRILL = (ROOT / 'scripts/ci/restore-drill.sh').read_text()


@pytest.mark.parametrize('service, role, archive', [
    ('db', 'vpnshop', 'shop.dump'), ('support_db', 'support', 'support.dump'),
])
def test_restore_commands_use_the_correct_service_and_database(service, role, archive):
    command = f'docker compose exec -T {service} pg_restore'
    select_db = f'-U {role} -d {role} < "$copy/{archive}"'
    assert f'{command} --list < "$copy/{archive}"' in GUIDE
    statement, = [line for line in GUIDE.splitlines() if line.startswith(command) and select_db in line]
    assert '--exit-on-error' in statement
    assert statement.replace('$copy/', '$work/restore/') in DRILL


@pytest.mark.parametrize('file', ['media.tar.gz', 'app-packages.tar.gz', 'support-uploads.tar.gz', 'environment.tar.gz'])
def test_all_file_sets_have_an_executable_restore_step(file):
    source, = [line for line in DRILL.splitlines() if 'tar ' in line and f'/restore/{file}' in line]
    assert source.replace('$work/restore/', '$copy/') in GUIDE


def test_separate_panel_backup_and_cutover_order():
    steps = (ROOT / 'services/backend/app/rw_steps.py').read_text()
    api = (ROOT / 'services/backend/app/rw_autoupdate.py').read_text()
    path = re.search(r'APIRouter\(prefix="([^"]+)"', api)[1] + '/panel-copies/{name}'
    assert path in GUIDE and '@router.get("/panel-copies/{name}")' in api
    assert 'backups.write' in GUIDE and 'require_stepup("backups.write")' in api
    for cmd in ('docker compose stop remnawave', 'docker exec -i remnawave-db pg_restore -U postgres -d postgres'):
        assert cmd in steps and cmd in GUIDE
    assert GUIDE.index('### Панель Remnawave') < GUIDE.index('### Ноды') < GUIDE.index('### Переключение DNS')
    for item in ('APP_SECRET', 'AAAA', 'TTL', 'curl --resolve', '/health/ready', 'UUID', 'CNAME'):
        assert item in GUIDE


def test_runbook_shell_examples_parse_without_execution():
    blocks = re.findall(r'^```bash\n(.*?)^```', GUIDE, re.M | re.S)
    assert len(blocks) >= 3
    for script in blocks:
        subprocess.run(['bash', '-n'], text=True, input=script, check=True)
