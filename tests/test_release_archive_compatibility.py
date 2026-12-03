"""The actual distribution must pass the updater already installed on servers."""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def load_script(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ReleaseArchiveCompatibilityTest(unittest.TestCase):
    def test_staging_preserves_git_executables_under_the_installer_umask(self):
        updater = load_script('release_archive_updater', 'github_release_fetch.py')
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, 'w') as archive:
            for name, mode in [('run.sh', 0o100755), ('notes.txt', 0o100644)]:
                info = zipfile.ZipInfo(name)
                info.create_system = 3
                info.external_attr = mode << 16
                archive.writestr(info, '#!/bin/sh\nprintf "ready\\n"\n')
        for mask, executable, regular in [(0o022, 0o755, 0o644), (0o077, 0o700, 0o600), (0o111, 0o644, 0o644)]:
            with self.subTest(mask=mask), tempfile.TemporaryDirectory() as folder:
                stage = Path(folder)
                # An interrupted run may have used the opposite modes for the same two paths.
                (stage / 'run.sh').touch(mode=0o600)
                (stage / 'notes.txt').touch(mode=0o700)
                previous = os.umask(mask)
                try:
                    updater.safe_extract(stream.getvalue(), stage)
                finally:
                    os.umask(previous)
                self.assertEqual((stage / 'run.sh').stat().st_mode & 0o7777, executable)
                self.assertEqual((stage / 'notes.txt').stat().st_mode & 0o7777, regular)
                if executable & 0o100:
                    self.assertEqual(subprocess.check_output([stage / 'run.sh'], text=True), 'ready\n')

    def test_real_package_is_accepted_without_losing_runtime_assets(self):
        updater = load_script('release_archive_updater', 'github_release_fetch.py')
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / 'release.zip'
            subprocess.run([sys.executable, str(ROOT / 'scripts/package-source.py'), str(archive)], cwd=ROOT, check=True)
            destination = Path(directory) / 'extracted'
            updater.safe_extract(archive.read_bytes(), destination)
            with zipfile.ZipFile(archive) as bundle:
                names = set(bundle.namelist())
            self.assertFalse(any(name.startswith('screenshots/') for name in names))
            for name in ('.env.example', 'release-manifest.template.json', 'deploy/install-vps.sh',
                         'scripts/update.sh', 'services/backend/app/main.py',
                         'infrastructure/deployment/build-production.sh'):
                self.assertEqual((destination / name).read_bytes(), (ROOT / name).read_bytes(), name)
            for raw in subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).split(b'\0'):
                if not raw:
                    continue
                name = raw.decode()
                path = ROOT / name
                if ('/assets/' in name or '/res/' in name) and path.is_file() and not path.is_symlink() and name.startswith(('apps/', 'services/', 'mobile/')):
                    self.assertEqual((destination / name).read_bytes(), path.read_bytes(), name)

    def test_distribution_uses_only_the_commit_named_in_its_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def git(*args):
                return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

            git("init", "-q")
            scripts = root / "scripts"
            scripts.mkdir()
            for script in ("package-distribution.py", "package-source.py"):
                shutil.copyfile(ROOT / "scripts" / script, scripts / script)
            artifact = "remnawave_vpn_shop_v29_1_0_full_release.zip"
            detached = artifact.removesuffix(".zip") + "_manifest.json"
            template = {"distribution_tag": "v29.1.0", "artifact": artifact, "detached_manifest": detached}
            manifest_path = root / "release-manifest.template.json"
            manifest_path.write_text(json.dumps(template))
            original_manifest = manifest_path.read_bytes()
            (root / "runner.sh").write_bytes(b"committed script\n")
            (root / "runner.sh").chmod(0o755)
            (root / "old file.txt").write_bytes(b"committed text\n")
            (root / "link").symlink_to("old file.txt")
            (root / "screenshots").mkdir()
            (root / "screenshots/example.png").write_bytes(b"review image")
            git("add", ".")
            git("-c", "user.name=Packaging test", "-c", "user.email=packaging@example.test",
                "commit", "-qm", "approved source")
            commit = git("rev-parse", "HEAD")

            def package():
                subprocess.run([sys.executable, str(scripts / "package-distribution.py")], cwd=root,
                               check=True, capture_output=True)
                return (root / artifact).read_bytes()

            clean_zip = package()
            (root / "runner.sh").write_bytes(b"changed script!!\n")
            (root / "runner.sh").chmod(0o644)
            git("rm", "-q", "old file.txt")
            (root / "added.txt").write_bytes(b"staged only")
            git("add", "added.txt", "runner.sh")
            manifest_path.write_text(json.dumps({**template, "release_title": "uncommitted title"}))

            self.assertEqual(package(), clean_zip)
            with zipfile.ZipFile(root / artifact) as archive:
                self.assertEqual(archive.read("release-manifest.template.json"), original_manifest)
                self.assertEqual(archive.read("old file.txt"), b"committed text\n")
                self.assertEqual(archive.read("runner.sh"), b"committed script\n")
                self.assertEqual(archive.getinfo("runner.sh").external_attr >> 16, 0o100755)
                for excluded in ("added.txt", "link", "screenshots/example.png"):
                    self.assertNotIn(excluded, archive.namelist())
            manifest = json.loads((root / detached).read_text())
            self.assertNotIn("release_title", manifest)
            self.assertEqual(manifest["commit"], commit)
            self.assertEqual(manifest["sha256"], hashlib.sha256(clean_zip).hexdigest())

    def test_oversized_package_does_not_replace_previous_artifact(self):
        packager = load_script('release_archive_packager', 'package-source.py')
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / 'release.zip'
            archive.write_bytes(b'previous verified artifact')
            with patch.object(sys, 'argv', ['package-source.py', str(archive)]), patch.object(packager, 'LEGACY_ARCHIVE_LIMIT', 1):
                with self.assertRaisesRegex(SystemExit, 'installed updater limit'):
                    packager.main()
            self.assertEqual(archive.read_bytes(), b'previous verified artifact')


if __name__ == '__main__':
    unittest.main()
