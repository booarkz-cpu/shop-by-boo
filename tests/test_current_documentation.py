"""Current operator entrypoints must link to available guides."""
import re
import json
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
GUIDES = json.loads((ROOT/'docs/current-guides.json').read_text())['guides']
RECOVERY_GUIDES = ["docs/ru/BACKUP_CURRENT.md", "docs/wiki/en/Backup.md", "docs/wiki/uk/Backup.md"]


@pytest.mark.parametrize(('service', 'data_label'), [('db', 'Клиенты, подписки'), ('support_db', 'Обращения и переписка')])
def test_recovery_guide_identifies_each_active_database_volume(service, data_label):
    import yaml

    compose = yaml.safe_load((ROOT / 'docker-compose.yml').read_text())
    volume, = [mount.split(':')[0] for mount in compose['services'][service]['volumes']
               if mount.split(':')[1] == '/var/lib/postgresql']
    guide = (ROOT / 'docs/ru/DISASTER_RECOVERY.md').read_text()
    location, = [row.split('|')[3] for row in guide.splitlines()
                 if row.startswith('|') and data_label in row.split('|')[2]]
    assert f'`{volume}`' in location


@pytest.mark.parametrize(("page", "locale"), [("README.md", "ru"), ("README.en.md", "en"), ("README.uk.md", "uk")])
def test_readme_has_operator_guides_for_its_language(page, locale):
    links = {target.partition("#")[0] for target in re.findall(r"\]\(([^)\s]+)\)", (ROOT / page).read_text())}
    topics = ("Admin", "Backup", "Installation", "Mobile", "Payments", "Remnawave", "Security", "Troubleshooting", "Updates")
    expected = {f"docs/wiki/{locale}/{topic}.md" for topic in topics}
    expected.update({"docs/architecture/README.md", "docs/architecture/CONTAINER_DIAGRAM.md", "docs/ru/new/TERMUX_GUIDE.md"})
    assert expected <= links, (page, sorted(expected - links))


@pytest.mark.parametrize(("page", "preflight"), [
    ("docs/INSTALLATION.md", "POSTGRES19_MIGRATION_PREFLIGHT.md"),
    ("docs/modules/zero_downtime.md", "../POSTGRES19_MIGRATION_PREFLIGHT.md"),
    ("docs/wiki/ru/Updates.md", "../../POSTGRES19_MIGRATION_PREFLIGHT.md"),
    ("docs/wiki/en/Updates.md", "../../POSTGRES19_MIGRATION_PREFLIGHT.md"),
    ("docs/wiki/uk/Updates.md", "../../POSTGRES19_MIGRATION_PREFLIGHT.md"),
])
def test_upgrade_guides_bound_standby_to_the_backend_switch(page, preflight):
    introduction = (ROOT / page).read_text().split("backend_standby", 1)
    assert len(introduction) == 2, page
    switch = introduction[1].split("\n\n", 1)[0]
    assert "/health/ready" in switch, page
    assert "PostgreSQL 19" in switch and f"]({preflight})" in switch, page
    upgrade = (ROOT / "scripts/upgrade-postgres19.sh").read_text()
    assert "docker compose down --remove-orphans" in upgrade
    rollout = (ROOT / "infrastructure/deployment/build-production.sh").read_text()
    assert rollout.index("scripts/zero-downtime-backend.sh; fi") < rollout.index("docker compose up -d --remove-orphans")


@pytest.mark.parametrize(("page", "mobile"), [
    ("docs/INSTALLATION.md", "MOBILE.md"),
    ("docs/ru/modules/16-mobile-apps.md", "../../MOBILE.md"),
])
def test_installation_guides_describe_the_published_mobile_packages(page, mobile):
    content = (ROOT / page).read_text()
    assert "подписанные APK" in content and "IPA без подписи" in content, page
    assert f"]({mobile})" in content, page


@pytest.mark.parametrize(("backup_status", "attempts"), [(7, ["backup"]), (0, ["backup", "update"])])
def test_installation_manual_update_requires_a_successful_backup(tmp_path, backup_status, attempts):
    import os
    from shlex import quote
    import subprocess

    content = (ROOT / "docs/INSTALLATION.md").read_text()
    commands = next(block for block in re.findall(r"```bash\n([\s\S]*?)```", content)
                    if "scripts/backup.sh" in block and "scripts/update-from-github.sh" in block)
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    log = tmp_path / "commands"
    (scripts / "backup.sh").write_text(f'echo backup >> "$ATTEMPTS"\nexit {backup_status}\n')
    (scripts / "update-from-github.sh").write_text('echo update >> "$ATTEMPTS"\n')
    sudo = tmp_path / "sudo"
    sudo.write_text('#!/bin/sh\nexec "$@"\n')
    sudo.chmod(0o755)
    result = subprocess.run(
        ["bash", "-c", commands.replace("/opt/vpn-shop", quote(str(tmp_path)))],
        env={**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "ATTEMPTS": str(log)},
        check=False,
    )
    assert log.read_text().splitlines() == attempts
    assert result.returncode == backup_status


def test_readme_main_version_column_matches_apps_and_compose():
    gradle = "android/app/build.gradle.kts"

    def android_version(product):
        text = (ROOT / "apps" / product / gradle).read_text()
        return re.search(r'^\s*versionName = "([^"]+)"', text, re.M)[1]

    shop_versions = {android_version(product) for product in ("vpn-shop", "lucy-admin")}
    for product in ("vpn-shop", "lucy-admin"):
        project, = (ROOT / "apps" / product / "ios").glob("*.xcodeproj/project.pbxproj")
        shop_versions.update(re.findall(r"MARKETING_VERSION = ([\d.]+)", project.read_text()))
    compose = (ROOT / "docker-compose.yml").read_text()
    python = re.search(r"PYTHON_BASE_IMAGE:-python:([\d.]+)-", compose)[1]
    postgres = re.search(r"POSTGRES_IMAGE:-postgres:([\d.]+)-", compose)[1]
    for filename in ("README.md", "README.en.md", "README.uk.md"):
        rows = [line.split("|")[1:-1] for line in (ROOT / filename).read_text().splitlines()
                if line.startswith("|") and line.count("|") == 4]
        suite, = [cells for cells in rows if "Lucy Admin" in cells[0] and "Android" in cells[0]]
        client, = [cells for cells in rows if "Android" in cells[0] and "iOS" not in cells[0]]
        backend, = [cells for cells in rows if "Python / PostgreSQL" in cells[0]]
        assert {suite[-1].strip()} == shop_versions, filename
        assert client[-1].strip() == android_version("vpn-client"), filename
        assert backend[-1].strip() == f"{python} / {postgres}", filename


def test_first_ssh_login_checks_server_fingerprints(tmp_path):
    import base64
    import hashlib
    import subprocess

    command = 'ssh-keygen -l -E sha256 -f "$key"'
    public_keys = "/etc/ssh/ssh_host_*_key.pub"
    example = f"for key in {public_keys}; do\n  {command}\ndone"
    for name in ("README.md", "README.en.md", "README.uk.md"):
        guide = (ROOT / name).read_text(encoding="utf-8")
        step = guide.split("ssh root@", 1)[1].split("\n### ", 1)[0]
        assert f"```bash\n{example}\n```" in step, name
        assert step.index(example) < step.index("`yes`"), name
        assert "Ctrl+C" in step, name

    expected = set()
    for key_type in ("ed25519", "ecdsa"):
        private = tmp_path / f"ssh_host_{key_type}_key"
        subprocess.run(["ssh-keygen", "-q", "-t", key_type, "-N", "", "-f", str(private)], check=True)
        public = private.with_suffix(".pub").read_text().split()[1]
        digest = hashlib.sha256(base64.b64decode(public, validate=True)).digest()
        expected.add("SHA256:" + base64.b64encode(digest).decode().rstrip("="))

    result = subprocess.run(["bash", "-eu", "-c", example.replace("/etc/ssh/", "./")],
                            cwd=tmp_path, capture_output=True, text=True, check=True)
    assert {line.split()[1] for line in result.stdout.splitlines()} == expected


@pytest.mark.parametrize("filename", [
    "README.md", "README.en.md", "README.uk.md",
    "docs/wiki/ru/Backup.md", "docs/wiki/en/Backup.md", "docs/wiki/uk/Backup.md",
])
def test_recovery_entrypoints_match_the_cli_bundle(filename):
    guide = (ROOT / filename).read_text(encoding="utf-8")
    assert not re.search(r"\bpsql\b[^\n]*<\s*\S*backup\.sql\b", guide), filename
    assert ".vpb" in guide and "BACKUP_CURRENT.md" in guide


@pytest.mark.parametrize("locale", ("ru", "en", "uk"))
def test_wiki_backup_inventory_matches_the_cli_bundle(locale):
    guide = (ROOT / f"docs/wiki/{locale}/Backup.md").read_text(encoding="utf-8")
    overview = guide.split("\n## ", 2)[1]
    archive_members = {
        "shop.dump", "support.dump", "media.tar.gz", "app-packages.tar.gz",
        "support-uploads.tar.gz", "environment.tar.gz",
    }
    assert set(re.findall(r"^\| `([^`\n]+)` \|", overview, re.M)) == archive_members


def test_backup_module_documents_the_default_schedule_and_retention():
    from app.backups_api import BACKUP_INTERVALS, BackupConfigIn

    guide = (ROOT / "docs/ru/modules/30-backups-recovery.md").read_text(encoding="utf-8")
    default = BackupConfigIn()
    hours = BACKUP_INTERVALS[default.schedule] // 3600
    assert f"По умолчанию интервал — **{hours} ч**" in guide
    assert f"по умолчанию {default.retention}" in guide


@pytest.mark.parametrize("guide_path", RECOVERY_GUIDES)
@pytest.mark.parametrize("record_type", ["wrong_digest", "other_backup", "correct"])
def test_backup_guide_checks_the_selected_archive_before_decryption(tmp_path, record_type, guide_path):
    import hashlib
    import subprocess

    guide = (ROOT / guide_path).read_text(encoding="utf-8")
    example, = [block for block in re.findall(r"```bash\n(.*?)\n```", guide, re.S)
                if "backup_bundle.py decrypt" in block]
    bundle = tmp_path / "shop-TIMESTAMP-RANDOM.vpb"
    bundle.write_bytes(b"damaged copy")
    record = f"{hashlib.sha256(bundle.read_bytes()).hexdigest()}  {bundle.name}\n"
    if record_type == "wrong_digest":
        record = f"{'0' * 64}  {bundle.name}\n"
    elif record_type == "other_backup":
        other = tmp_path / "shop-other.vpb"
        other.write_bytes(b"previous backup")
        record = f"{hashlib.sha256(other.read_bytes()).hexdigest()}  {other.name}\n"
    bundle.with_suffix(".vpb.sha256").write_text(record)
    example = example.replace("/var/backups/vpn-shop", str(tmp_path))
    installation = tmp_path / "missing-installation"
    example = example.replace("/opt/vpn-shop", str(installation))
    result = subprocess.run(["bash", "-x", "-c", example], input="", capture_output=True, text=True)
    assert result.returncode != 0
    assert "sha256sum" in result.stderr
    assert (f"cd {installation}" in result.stderr) == (record_type == "correct")


@pytest.mark.parametrize("guide_path", RECOVERY_GUIDES)
@pytest.mark.parametrize("correct_password", [True, False])
def test_documented_decryption_keeps_only_authenticated_private_output(tmp_path, guide_path, correct_password):
    import hashlib
    import io
    import os
    import subprocess
    import sys
    import tarfile
    from test_backup_bundle import SECRET, encrypted

    guide = (ROOT / guide_path).read_text()
    example, = [block for block in re.findall(r"```bash\n(.*?)\n```", guide, re.S)
                if "backup_bundle.py decrypt" in block]
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w") as archive:
        archive.addfile(tarfile.TarInfo("shop.dump"))
    bundle = tmp_path / "shop-TIMESTAMP-RANDOM.vpb"
    bundle.write_bytes(encrypted(stream.getvalue()))
    digest = hashlib.sha256(bundle.read_bytes()).hexdigest()
    bundle.with_suffix(".vpb.sha256").write_text(f"{digest}  {bundle.name}\n")

    # Run the repository's decryption CLI with the exact input and output streams supplied by the guide.
    invocation = ("docker compose run --rm --no-deps -T -e BACKUP_BUNDLE_PASSWORD "
                  "--entrypoint python backend /project/scripts/backup_bundle.py decrypt")
    assert example.count(invocation) == 1
    example = example.replace(invocation, '"$PYTHON_FOR_TEST" "$DECRYPT_SCRIPT" decrypt')
    for location in ("/var/backups/vpn-shop", "/opt/vpn-shop", "/var/tmp"):
        example = example.replace(location, str(tmp_path))
    password = SECRET.decode() if correct_password else "incorrect-test-password"
    env = {**os.environ, "PYTHON_FOR_TEST": sys.executable, "DECRYPT_SCRIPT": str(ROOT / "scripts/backup_bundle.py")}
    result = subprocess.run(["bash", "-c", example], input=password + "\n", env=env, text=True, capture_output=True)
    assert password not in result.stdout + result.stderr
    folders = list(tmp_path.glob("shop-recovery.*"))
    if not correct_password:
        assert result.returncode != 0 and not folders
        return
    assert result.returncode == 0, result.stderr
    folder, = folders
    recovered = folder / "recovery.tar"
    assert str(recovered) in result.stdout and recovered.read_bytes() == stream.getvalue()
    assert folder.stat().st_mode & 0o077 == recovered.stat().st_mode & 0o077 == 0


@pytest.mark.parametrize("guide_path", RECOVERY_GUIDES)
@pytest.mark.parametrize("fault", ["none", "with_support", "damaged", "missing", "unlisted", "incomplete_support"])
def test_documented_backup_manifest_check(tmp_path, fault, guide_path):
    import hashlib
    import io
    import subprocess
    import tarfile

    guide = (ROOT / guide_path).read_text(encoding="utf-8")
    example, = re.findall(r"```bash\n(archive=/var/tmp/shop-recovery\.[^\n]+/recovery\.tar\n.*?)\n```", guide, re.S)
    contents = {name: name.encode() for name in ("shop.dump", "media.tar.gz", "app-packages.tar.gz", "environment.tar.gz")}
    if fault in ("with_support", "incomplete_support"):
        contents["support.dump"] = b"support"
    if fault == "with_support":
        contents["support-uploads.tar.gz"] = b"uploads"
    digests = {name: hashlib.sha256(data).hexdigest() for name, data in contents.items()}
    contents["backup-manifest.json"] = json.dumps({"format": 1, "source_version": "test-release", "files": digests}).encode()
    if fault == "damaged":
        contents["shop.dump"] += b"changed"
    elif fault == "missing":
        del contents["media.tar.gz"]
    elif fault == "unlisted":
        contents["extra.txt"] = b"missing manifest entry"
    archive = tmp_path / "recovery.tar"
    with tarfile.open(archive, "w") as bundle:
        for name, data in contents.items():
            member = tarfile.TarInfo("./" + name)
            member.size = len(data)
            bundle.addfile(member, io.BytesIO(data))
    script = re.sub(r"^archive=.*", 'archive="$1"', example, count=1)
    result = subprocess.run(["bash", "-c", script, "verify", str(archive)], capture_output=True, text=True)
    valid = fault in ("none", "with_support")
    assert (result.returncode == 0) == valid, result.stderr
    if valid:
        assert "runtime/api" in result.stdout.lower() and "test-release" in result.stdout


@pytest.mark.parametrize('filename',GUIDES)
def test_current_guide_links_exist(filename):
    path = ROOT / filename
    for target in re.findall(r'\]\(([^)]+)\)',path.read_text()):
        if re.match(r'^[a-zA-Z]+:',target) or target.startswith('#'):
            continue
        link = target.split('#',1)[0]
        assert (path.parent/link).exists(), f'{filename}: missing link {target}'


def test_generated_api_catalogue_matches_application():
    import importlib.util
    spec=importlib.util.spec_from_file_location('api_docs', ROOT/'scripts/generate-api-docs.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    assert (ROOT/'docs/API_ENDPOINTS.md').read_text()==module.render()


def test_external_links_in_acceptance_evidence_are_checked_separately_from_source_quotes(tmp_path):
    import runpy
    import shutil

    docs = tmp_path / "docs"
    docs.mkdir()
    checker = tmp_path / "scripts" / "check-external-links.py"
    checker.parent.mkdir()
    shutil.copyfile(ROOT / "scripts/check-external-links.py", checker)
    register = docs / "AUTONOMOUS_ACCEPTANCE_CHECKLIST.md"
    register.write_text(
        "Guide https://guide.invalid/intro\n"
        "| REQ-MIG-0009 | original \\| https://old.invalid/client https://shared.invalid/ref "
        "| migration | see [evidence](https://records.invalid/proof) |\n", encoding="utf-8")
    (docs / "operator.md").write_text("https://shared.invalid/ref\n", encoding="utf-8")

    links = runpy.run_path(str(checker))["collect"]("")
    assert set(links) == {"https://guide.invalid/intro", "https://records.invalid/proof", "https://shared.invalid/ref"}
    assert links["https://records.invalid/proof"] == [str(register.relative_to(tmp_path))]
    assert links["https://shared.invalid/ref"] == [str((docs / "operator.md").relative_to(tmp_path))]


def test_release_cdn_redirect_is_allowed_and_a_repeated_503_is_not_a_missing_page():
    import runpy

    checker = runpy.run_path(str(ROOT / "scripts/check-external-links.py"))
    asset = "https://github.com/booarkz-cpu/shop-by-boo/releases/download/v28.161.0/file.ipa"
    status, detail = checker["verdict"](asset, 302, "https://release-assets.githubusercontent.com/file")
    assert status == "ok" and "release-assets.githubusercontent.com" in detail
    assert checker["verdict"]("https://github.com/booarkz-cpu/shop-by-boo/blob/main/README.md", 404)[0] == "fail"
    assert checker["verdict"]("https://example-moved.test/page", 301, "https://elsewhere.test/page")[0] == "fail"
    assert checker["verdict"](asset, 503) is None
    assert checker["exhausted"]("HTTP 503") == ("unverified", "HTTP 503")
    assert checker["exhausted"]("HTTP 418")[0] == "fail"


def test_mobile_guide_uses_platform_specific_happ_sources():
    text = (ROOT / "docs/ru/MOBILE_GUIDE.md").read_text(encoding="utf-8")
    assert "[Happ для Android](https://github.com/Happ-proxy/happ-android)" in text
    assert "[Happ для iOS](https://github.com/Happ-proxy/happ-ios)" in text



@pytest.mark.parametrize("bad_configuration", [True, False], ids=["invalid-proxy", "no-http-response"])
def test_external_link_check_requires_a_working_http_transport(tmp_path, bad_configuration):
    import os
    import shutil
    import socket
    import subprocess
    import sys

    script = tmp_path / "scripts" / "check-external-links.py"
    script.parent.mkdir()
    shutil.copyfile(ROOT / "scripts/check-external-links.py", script)
    (tmp_path / "README.md").write_text("[Guide](https://guide.invalid/)", encoding="utf-8")
    with socket.socket() as unused_port:
        unused_port.bind(("127.0.0.1", 0))
        scheme = "invalid-proxy" if bad_configuration else "http"
        proxy = f"{scheme}://127.0.0.1:{unused_port.getsockname()[1]}"
        env = {k: v for k, v in os.environ.items() if k.lower() not in {"http_proxy", "https_proxy", "all_proxy", "no_proxy"}}
        result = subprocess.run(
            [sys.executable, str(script), "--retries", "1", "--timeout", "1"],
            env={**env, "HTTPS_PROXY": proxy}, capture_output=True, text=True, timeout=15,
        )
    assert result.returncode == 2, result.stdout + result.stderr
    expected = "HTTP client setup failed" if bad_configuration else "No HTTP response"
    assert expected in result.stderr
    assert "BROKEN" not in result.stdout


@pytest.mark.parametrize('filename',GUIDES)
def test_current_guides_do_not_reference_invented_prerelease_tags(filename):
    manifest=json.loads((ROOT/'release-manifest.template.json').read_text())
    version=re.escape(manifest['version'])
    assert not re.search(r'v?'+version+r'-(?:alpha|beta|rc)\.\d+', (ROOT/filename).read_text()), filename

def test_project_map_lists_a_new_file_before_it_is_staged():
    """The map must know about a file that exists but is not ``git add``-ed yet.

    The generator used plain ``git ls-files``, which lists only the index. A file created and mapped in one
    step — the normal order while writing a release — was therefore absent from the map, the map then
    differed from the tree as soon as the file was staged, and CI failed on ``--check`` for a reason that
    had nothing to do with the content of any document. This broke the release pipeline twice, so the
    behaviour is pinned here instead of being left to the order of two commands.
    """
    import importlib.util
    import subprocess

    generator = ROOT / 'scripts/generate-project-map.py'
    assert '--others' in generator.read_text(encoding='utf-8'), "the generator must list untracked files too"

    spec = importlib.util.spec_from_file_location('project_map', generator)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    probe = ROOT / 'docs' / 'PROBE_UNTRACKED_DO_NOT_COMMIT.md'
    probe.write_text('probe', encoding='utf-8')
    try:
        staged = subprocess.run(['git', 'ls-files', '--', str(probe)], cwd=ROOT, capture_output=True, text=True)
        assert staged.stdout.strip() == '', "the probe must be untracked for this test to mean anything"
        rendered = module.render()
    finally:
        probe.unlink()
    assert 'PROBE_UNTRACKED_DO_NOT_COMMIT.md' in rendered, "an untracked file is part of the map"


@pytest.mark.parametrize('language', ('ru', 'en', 'uk'))
def test_wiki_setup_matches_full_build_profile_and_installer_hostnames(language):
    guide = (ROOT / 'docs/INSTALLATION.md').read_text()
    os_row, = [line for line in guide.splitlines() if line.startswith('| ОС |')]
    resources, = [line for line in guide.splitlines() if line.startswith('| Ресурсы |')]
    systems = re.findall(r'(?:Ubuntu|Debian) [0-9.]+', os_row)
    sizing = re.search(r'(\d+) vCPU, (\d+) ГБ RAM, (\d+) ГБ', resources)
    assert len(systems) == 2 and sizing
    home = (ROOT / 'docs/wiki' / language / 'Home.md').read_text()
    server, = [row for row in home.splitlines() if row.startswith('1. **')]
    assert all(system in server for system in systems), server
    cpu, ram, disk = sizing.groups()
    assert re.search(rf'\b{cpu} vCPUs?\b', server)
    assert re.search(rf'\b{ram} (?:ГБ|GB)\b.*\b{disk} (?:ГБ|GB)\b', server)
    installer = (ROOT / 'infrastructure/deployment/install-vps.sh').read_text()
    default_hosts = re.findall(r'^prompt (?:API|ADMIN|APP|CABINET|SUPPORT_PRO)_DOMAIN "[^"]+" "([\w-]+)\.\$\{BASE_DOMAIN\}"$', installer, re.M)
    assert len(default_hosts) == 5
    domains, = [row for row in home.splitlines() if row.startswith('2. **')]
    assert set(re.findall(r'`([\w-]+)`', domains)) == set(default_hosts)


def test_guides_index_reaches_each_topic_from_the_source_requirement():
    index = (ROOT / 'docs/INDEX.md').read_text()
    targets = {p.split('#')[0] for p in re.findall(r'\]\(([^)\s]+)\)', index)}
    expected = {
        'architecture/SYSTEM_OVERVIEW.md', 'INSTALLATION.md', 'ru/new/ADMIN_PANEL_GUIDE.md',
        'ru/new/USER_CABINET_GUIDE.md', '../CONTRIBUTING.md', 'wiki/ru/Payments.md',
        'ru/new/REMNAWAVE_INSTALLATION_GUIDE.md', 'ru/new/NODE_PLUGINS.md', 'MASQUE_PANEL.md',
        'ru/MOBILE_GUIDE.md', 'ru/BACKUP_CURRENT.md', 'wiki/ru/Updates.md', 'wiki/ru/Security.md',
    }
    assert expected <= targets, sorted(expected - targets)


def test_installation_guide_prepares_all_unconditional_required_answers():
    installer = (ROOT / 'infrastructure/deployment/install-vps.sh').read_text()
    required = set(re.findall(r'^prompt_required (\w+) ', installer, re.M))
    guide = (ROOT / 'docs/INSTALLATION.md').read_text()
    setup = guide.split('## 4. Установка одной командой', 1)[1].split('\n## ', 1)[0]
    documented = set(re.findall(r'`([A-Z_]+)`', setup))
    assert required and required <= documented, sorted(required - documented)


def test_documented_contributor_lint_checks_the_shipped_services():
    import shlex

    guide = (ROOT / 'CONTRIBUTING.md').read_text()
    ci = (ROOT / '.github/workflows/ci.yml').read_text()
    ruff, = set(re.findall(r'\bpip install (ruff==[\d.]+)', ci))
    assert f'pip install {ruff}' in guide
    commands = [shlex.split(row) for row in guide.splitlines() if row.startswith('ruff check ')]
    folders = [ROOT / item for command in commands for item in command[2:] if not item.startswith('-')]
    for source in ('services/backend/app/main.py', 'services/support-pro/app/main.py'):
        assert (ROOT / source).is_file()
        assert any((ROOT / source).is_relative_to(folder) for folder in folders), source


def test_mobile_installation_guide_uses_current_downloads_and_source_projects():
    guide = (ROOT / 'docs/ru/MOBILE_GUIDE.md').read_text()
    manifest = json.loads((ROOT / 'release-manifest.template.json').read_text())
    declared_tags = re.findall(r'Актуальный дистрибутив: `(v[\d.]+)`', guide)
    assert all(tag == manifest['distribution_tag'] for tag in declared_tags), declared_tags
    links = set(re.findall(r'\]\(([^)\s]+)\)', guide))
    assert '../../README.md#скачать-мобильные-приложения' in links
    architecture = (ROOT / 'docs/architecture/SYSTEM_OVERVIEW.md').read_text()
    architecture_links = set(re.findall(r'\]\(([^)\s]+)\)', architecture))
    project_links = {'../../apps/vpn-shop', '../../apps/vpn-client/android', '../../apps/lucy-admin'}
    assert project_links <= links and project_links <= architecture_links


def test_operator_walkthrough_separates_local_checkout_from_live_payments():
    steps = ROOT / "docs/ru/steps"
    index = (steps / "README.md").read_text()
    pages = sorted(steps.glob("[0-9][0-9]-*.md"))
    assert len(pages) == 5
    for page in pages:
        assert f"]({page.name})" in index
        text = page.read_text()
        assert "Production-платежи закрыты до" not in text
        assert not re.search(r"v\d+\.\d+\.\d+|\b00\d\d_", text), page.name
    local, payments = pages[1].read_text(), pages[3].read_text()
    assert "PAYMENTS_SANDBOX=true" in local and "bash scripts/test-up.sh" in local
    assert "PAYMENTS_SANDBOX must be true" in (ROOT / "scripts/test-up.sh").read_text()
    assert "Остановить" in payments and "STAGING_E2E_V2_IMPLEMENTATION.md" in payments
    assert "../../wiki/ru/Payments.md" in payments


@pytest.mark.parametrize("name", ["DEPLOYMENT_CURRENT", "WORKSPACE_PAYMENTS", "FINAL_RELEASE_READINESS"])
def test_payment_instructions_do_not_promise_automatic_blocking(name):
    guide = (ROOT / f"docs/ru/{name}.md").read_text()
    assert "приём настоящих платежей пока закрыт" not in guide
    assert "требуемую проверку допуска реальных платежей" not in guide
    assert "PAYMENTS_SANDBOX=true" in guide
    assert "STAGING_E2E_V2_IMPLEMENTATION.md" in guide


def test_source_guide_index_matches_distribution_manifest():
    index = json.loads((ROOT / "docs/current-guides.json").read_text())
    manifest = json.loads((ROOT / "release-manifest.template.json").read_text())
    for key in ("distribution_tag", "version", "migration_head", "support_migration_head"):
        assert index[key] == manifest[key]


def test_ci_guide_matches_the_backend_matrix():
    import yaml

    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())
    backend = workflow["jobs"]["backend"]
    guide = (ROOT / "docs/ru/new/CI_CD.md").read_text()
    row, = [line for line in guide.splitlines() if line.startswith("| Backend • Python")]
    postgres = backend["services"]["postgres"]["image"].split(":", 1)[1].split(".", 1)[0]
    assert f"на PostgreSQL {postgres} и" in row
    for version in backend["strategy"]["matrix"]["python"]:
        assert version in row


def test_release_guide_links_compilation_publication_and_promotion_separately():
    import yaml

    guide = (ROOT / "docs/CI_CD_RU.md").read_text()
    for filename in ("mobile-release.yml", "build-mobile.yml", "publish-release.yml",
                     "mobile-channel.yml", "promote-distribution.yml"):
        workflow = yaml.safe_load((ROOT / ".github/workflows" / filename).read_text())
        assert f"[{workflow['name']}](../.github/workflows/{filename})" in guide


@pytest.mark.parametrize("filename", ["deploy.yml", "payments-acceptance.yml", "hetzner-live.yml", "load-live.yml"])
def test_operator_guide_reports_actual_workflow_triggers(filename):
    import yaml

    workflow = ROOT / ".github/workflows" / filename
    triggers = yaml.load(workflow.read_text(), Loader=yaml.BaseLoader)["on"]
    guide = (ROOT / "docs/ru/new/CI_CD.md").read_text()
    row, = [line for line in guide.splitlines() if line.startswith(f"| `{filename}` |")]
    described = row.split("|")[2].strip().split(", ")
    labels = {"workflow_dispatch": "вручную", "workflow_call": "из другого процесса", "schedule": "по расписанию"}
    assert sorted(described) == sorted(labels[event] for event in triggers)


def test_operator_guides_do_not_advertise_obsolete_distribution_headers():
    root = ROOT / "docs/ru"
    documents = [*root.glob("*.md"), *(root / "steps").glob("*.md")]
    for page in documents:
        text = page.read_text()
        assert not text.startswith("> Актуальный дистрибутив: `v"), page
        assert "Используйте текущие три агента" not in text, page
    assert "release-manifest.template.json" in (root / "steps/01-project.md").read_text()


def test_operator_guides_reject_outdated_commands_but_allow_migration_history(monkeypatch):
    import runpy

    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    check = runpy.run_path(str(ROOT / "scripts/check-current-docs.py"))
    validate = check["check_operator_release"]
    tag = check["PUBLISHED_TAG"]
    page = "docs/INSTALLATION.md"
    history = "При переходе с v0.1.0 сохраните обе базы.\n"
    for prefix in ("BRANCH=", "RELEASE_TAG=", "git clone --branch ", "git fetch origin tag ",
                   "git switch --detach ", "https://raw.githubusercontent.com/booarkz-cpu/shop-by-boo/"):
        command = prefix + tag + ("/install.sh" if prefix.startswith("https") else " ")
        validate(page, history + command)
        with pytest.raises(SystemExit, match=page):
            validate(page, command.replace(tag, "v0.1.0") + "\n" + command)
    with pytest.raises(SystemExit, match=page):
        validate(page, "> Актуальная инструкция дистрибутива v0.1.0.")


def test_operator_index_requires_current_release_and_schema_above_history(monkeypatch):
    import runpy

    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    check = runpy.run_path(str(ROOT / "scripts/check-current-docs.py"))
    page = "docs/INDEX.md"
    text = (ROOT / page).read_text()
    validate = check["check_operator_release"]
    validate(page, text)
    for key in ("PUBLISHED_TAG", "SHOP_HEAD", "SUPPORT_HEAD", "VERSION"):
        with pytest.raises(SystemExit, match=page):
            validate(page, text.replace(check[key], "old") + "\n## История\n" + text)


def test_published_readmes_track_github_latest(monkeypatch):
    import runpy

    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    check = runpy.run_path(str(ROOT / "scripts/check-current-docs.py"))
    tag = check["PUBLISHED_TAG"]
    with pytest.raises(SystemExit, match="GitHub Latest"):
        check["main"](["--published-tag", "v999.999.999"])
    with pytest.raises(SystemExit, match="README.md"):
        check["main"](["--published-tag", tag, "--published-commit", "0" * 40])
    check["main"](["--published-tag", tag])


def test_current_docs_reject_stale_source_guide_tag(monkeypatch):
    import runpy

    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    check = runpy.run_path(str(ROOT / "scripts/check-current-docs.py"))
    path = "docs/current-guides.json"
    index = json.loads(check["read"](path))
    index["distribution_tag"] = "v28.54.0"
    main = check["main"]
    read = check["read"]
    monkeypatch.setitem(main.__globals__, "read", lambda filename: json.dumps(index) if filename == path else read(filename))

    with pytest.raises(SystemExit, match=r"docs/current-guides\.json: distribution_tag"):
        main(["--published-tag", check["PUBLISHED_TAG"]])


@pytest.mark.parametrize("locale,page", [
    ("ru", "README.md"), ("en", "README.en.md"), ("uk", "README.uk.md"),
    ("ru", "docs/ru/README.md"), ("en", "docs/en/README.md"), ("uk", "docs/uk/README.md"),
])
def test_readme_rejects_stale_publication_even_with_correct_history(monkeypatch, locale, page):
    import runpy

    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    check = runpy.run_path(str(ROOT / "scripts/check-current-docs.py"))
    tag = check["PUBLISHED_TAG"]
    text = (ROOT / page).read_text()
    verify = check["check_published_readme"]
    verify(page, text, locale)
    for broken in (
        text.replace(f"/releases/tag/{tag})", "/releases/tag/v0.0.1)"),
        text.replace(check["RELEASE_LABELS"][locale] + " " + tag, "Candidate " + tag),
        text.replace("_full_release.zip.sha256)", "_full_release.zip.wrong)"),
        text + "\nBRANCH=v0.0.1 bash install.sh\n",
    ):
        with pytest.raises(SystemExit, match=page):
            verify(page, broken, locale)

    heading = next(line for line in text.splitlines() if line.startswith(f"**[{check['RELEASE_LABELS'][locale]} "))
    links = next(line for line in text.splitlines() if "_full_release.zip)" in line)
    commit = re.search(r"/commit/([0-9a-f]{40})", links).group(1)
    archive_sha256 = re.search(r"^SHA-256 · `([a-f0-9]{64})`$", text, re.M).group(1)
    old = links.replace(f"/download/{tag}/", "/download/v0.0.1/")
    verify(page, text + "\n" + old, locale, commit)
    verify(page, text, locale, commit, archive_sha256)
    with pytest.raises(SystemExit, match="first release block has the wrong archive SHA-256"):
        verify(page, text.replace(archive_sha256, "0" * 64, 1) + "\n" + text, locale, commit, archive_sha256)
    for first, downloads in (
        (heading.replace(tag, "v0.0.1"), links),
        (heading, old),
        (heading, links.replace(".zip.sha256)", ".zip.wrong)")),
        (heading, links.replace(commit, "0" * 40)),
    ):
        with pytest.raises(SystemExit, match=page):
            verify(page, f"{first}\n\n{downloads}\n\n{text}", locale, commit)


@pytest.mark.parametrize("locale", ("en", "uk"))
@pytest.mark.parametrize("guide", ("DEPLOYMENT", "DOCUMENTATION", "PAYMENTS"))
def test_localized_operator_guides_reject_stale_installer_and_schema(monkeypatch, locale, guide):
    import runpy

    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    check = runpy.run_path(str(ROOT / "scripts/check-current-docs.py"))
    tag = check["PUBLISHED_TAG"]
    page = f"docs/{locale}/{guide}.md"
    text = (ROOT / page).read_text()
    verify = check["check_localized_operator_guide"]
    verify(page, text)
    for broken in (
        text.replace(f"/{tag}/install.sh", "/v0.0.1/install.sh"),
        text.replace(f"BRANCH={tag} ", "BRANCH=v0.0.1 "),
        text.replace(check["SHOP_HEAD"], "0000_old_schema"),
        text.replace(f"`{tag}`", "`v0.0.1`", 1),
    ):
        with pytest.raises(SystemExit, match=page):
            verify(page, broken)


@pytest.mark.parametrize("locale", ("ru", "en", "uk"))
@pytest.mark.parametrize("guide,variable", [("Installation", "BRANCH"), ("Updates", "RELEASE_TAG")])
def test_wiki_release_commands_reject_stale_tags(monkeypatch, locale, guide, variable):
    import runpy

    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    check = runpy.run_path(str(ROOT / "scripts/check-current-docs.py"))
    tag = check["PUBLISHED_TAG"]
    page = f"docs/wiki/{locale}/{guide}.md"
    text = (ROOT / page).read_text()
    command = f"{variable}={tag} "
    verify = check["check_wiki_release_commands"]
    verify(page, text, command)
    for stale in (
        text.replace(command, f"{variable}=v0.0.1 "),
        text + f"\n{variable}=v0.0.1 bash script.sh\n",
    ):
        with pytest.raises(SystemExit, match=page):
            verify(page, stale, command)


@pytest.mark.parametrize("locale", ("ru", "en", "uk"))
def test_wiki_home_rejects_stale_summary_above_current_history(monkeypatch, locale):
    import runpy

    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    check = runpy.run_path(str(ROOT / "scripts/check-current-docs.py"))
    page = f"docs/wiki/{locale}/Home.md"
    text = (ROOT / page).read_text()
    verify = check["check_wiki_home"]
    verify(page, text)
    for value in ("PUBLISHED_TAG", "VERSION", "SHOP_HEAD", "SUPPORT_HEAD"):
        with pytest.raises(SystemExit, match=page):
            verify(page, text.replace(check[value], "obsolete", 1) + "\n" + text)


@pytest.mark.parametrize("page", (
    "docs/ru/new/INSTALLATION_GUIDE.md", "docs/ru/new/TERMUX_GUIDE.md",
    "docs/en/guides/INSTALLATION.md", "docs/uk/guides/INSTALLATION.md",
))
def test_extra_install_guides_reject_mixed_versions(monkeypatch, page):
    import runpy

    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    check = runpy.run_path(str(ROOT / "scripts/check-current-docs.py"))
    tag = check["PUBLISHED_TAG"]
    text = (ROOT / page).read_text()
    verify = check["check_wiki_release_commands"]
    verify(page, text, f"{tag}/install.sh ", f"BRANCH={tag} ")
    for pin in (f"/{tag}/install.sh", f"BRANCH={tag}", f"RELEASE_TAG={tag}"):
        if pin in text:
            with pytest.raises(SystemExit, match=page):
                verify(page, text.replace(pin, pin.replace(tag, "v28")))
