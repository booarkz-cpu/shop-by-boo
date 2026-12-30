"""Validate published mobile artifacts, signing information and localized download instructions."""
import hashlib
import json
import os
import re
import runpy
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"https://github\.com/booarkz-cpu/shop-by-boo/releases/latest/download/([A-Za-z0-9._-]+)")


def _produced() -> set[str]:
    script = (ROOT / "scripts/build-android-apk.sh").read_text()
    names = set(re.findall(r'stable="([a-z0-9.-]+\.apk)"', script)) | set(re.findall(r'stable="([a-z0-9.-]+\.apk)"; \[\[', script))
    names |= set(re.findall(r'&& stable="([a-z0-9.-]+\.apk)"', script))
    # v28.79.0: the third app «Корги Люси: клиент» is built by mobile-release.yml itself.
    names |= set(re.findall(r"cp \"\$client\" dist/mobile/([a-z0-9.-]+\.apk)", (ROOT / ".github/workflows/mobile-release.yml").read_text()))
    return names


def test_build_script_names_both_apps():
    assert _produced() == {"corgi-lusi-android.apk", "corgi-lusi-android-admin.apk", "corgi-lusi-client.apk"}


def test_release_workflow_publishes_the_permanent_names():
    workflow = (ROOT / ".github/workflows/mobile-release.yml").read_text()
    release = (ROOT / ".github/workflows/build-mobile.yml").read_text()
    helper = (ROOT / "scripts/mobile/distribution-assets.cjs").read_text()
    assert "distributionGroups(" in release and "attachGroups(" in release
    assert "distributionGroups(" not in workflow and "clientGroup(" in workflow
    assert all(name in helper for name in _produced())
    assert "--clobber" not in release and "deleteReleaseAsset" not in workflow
    script = (ROOT / "scripts/build-android-apk.sh").read_text()
    assert '"$OUT/${stable%.apk}.json"' in script and '"versionCode":%s' in script


def test_every_download_link_points_to_a_produced_file():
    check = runpy.run_path(str(ROOT / "scripts/audit/check-mobile-release-links.py"))
    current = check["published_versions"]()
    produced = _produced()
    tagged = re.compile(re.escape(current["prefix"]) + r"([A-Za-z0-9._-]+)")
    readmes = [ROOT / "README.md", ROOT / "README.en.md", ROOT / "README.uk.md"]
    android = produced | {name + ".sha256" for name in produced}
    for doc in readmes:
        assert android <= set(tagged.findall(doc.read_text())), doc.name
        assert not LINK.findall(doc.read_text())
    for doc in sorted((ROOT / "docs/wiki").glob("*/Mobile.md")):
        assert set(tagged.findall(doc.read_text())) == android | {"mobile-channel.json"}, doc.relative_to(ROOT)


@pytest.mark.parametrize("locale", ("en", "uk"))
@pytest.mark.parametrize("guide", ("DEPLOYMENT", "DOCUMENTATION", "PAYMENTS"))
def test_operator_guide_links_to_published_mobile_catalog(locale, guide):
    current = runpy.run_path(str(ROOT / "scripts/audit/check-mobile-release-links.py"))["published_versions"]()
    page = ROOT / "docs" / locale / f"{guide}.md"
    links = re.findall(r"\]\(([^)\s]+/releases/tag/mobile-[^)\s]+)\)", page.read_text(encoding="utf-8"))
    assert set(links) == {f"https://github.com/booarkz-cpu/shop-by-boo/releases/tag/{current['tag']}"}


@pytest.mark.parametrize("locale", ("ru", "en", "uk"))
def test_mobile_wiki_matches_the_linked_release(locale):
    checker = runpy.run_path(str(ROOT / "scripts/audit/check-mobile-release-links.py"))
    current = checker["published_versions"]()
    page = ROOT / "docs/wiki" / locale / "Mobile.md"
    text = page.read_text(encoding="utf-8")
    checker["wiki_downloads"](text, locale, _produced())
    first, second, *_ = [line for line in text.splitlines() if line.startswith("| **")]
    mixed = first.split(" | ", 1)[0] + " | " + second.split(" | ", 1)[1]
    for wrong in (
        text.replace(first, mixed),
        text.replace(".apk.sha256)", ".apk.bad)"),
        text.replace("mobile-channel.json", "old.json"),
        text.replace("#ios)", "#android)"),
        text.replace("/tag/" + current["tag"], "/tag/mobile-v0"),
        text.replace(f"({current['client_code']})", "(0)"),
    ):
        with pytest.raises(ValueError, match="Mobile.md"):
            checker["wiki_downloads"](wrong, locale, _produced())


def test_channel_digest_version_and_apple_signing_agree_with_public_files():
    checker = runpy.run_path(str(ROOT / "scripts/audit/check-mobile-release-links.py"))
    current = checker["published_versions"]()
    channel = {"schema": 1, "tag": current["tag"], "ios": "blocked_missing_apple_identity"}
    for key in ("family", "client"):
        channel[key] = {"versionName": current[key + "_name"], "versionCode": current[key + "_code"]}

    def verify(data, packages=(), digest=None):
        body = json.dumps(data).encode()
        asset = {"digest": digest or "sha256:" + hashlib.sha256(body).hexdigest()}
        checker["check_channel"](body, asset, current, dict.fromkeys(packages))

    version = current["family_name"].replace(".", "_")
    signed = [f"corgi_lusi_ios_{role}_{version}_signed.ipa" for role in ("user", "admin")]
    verify(channel)
    verify(dict(channel, ios="signed"), signed)
    with pytest.raises(ValueError, match="digest"):
        verify(channel, digest="sha256:" + "0" * 64)
    with pytest.raises(ValueError, match="client version"):
        verify(dict(channel, client=channel["client"] | {"versionCode": 0}))
    with pytest.raises(ValueError, match="signing status"):
        verify(channel, signed)
    with pytest.raises(ValueError, match="signing status"):
        verify(dict(channel, ios="signed"), signed[:1])


def test_readmes_offer_matching_device_simulator_and_checksum_links_in_the_first_section():
    check = runpy.run_path(str(ROOT / "scripts/audit/check-mobile-release-links.py"))["readme_downloads"]
    readmes = [ROOT / name for name in ("README.md", "README.en.md", "README.uk.md")]
    downloads = [check(doc.read_text(), doc.name, _produced()) for doc in readmes]
    assert len(downloads[0]) == 4
    assert downloads[0] == downloads[1] == downloads[2]


@pytest.mark.parametrize("page", ["README.md", "README.en.md", "README.uk.md"])
def test_readme_rejects_checksums_attached_to_the_wrong_ios_app(page):
    check = runpy.run_path(str(ROOT / "scripts/audit/check-mobile-release-links.py"))["readme_downloads"]
    text = (ROOT / page).read_text()
    pattern = r"https://[^)\s]+_unsigned\.ipa\.sha256"
    checksums = re.findall(pattern, text)
    assert len(set(checksums)) == len(checksums) == 2
    swapped = dict(zip(checksums, reversed(checksums), strict=True))
    damaged = re.sub(pattern, lambda match: swapped[match[0]], text)
    with pytest.raises(ValueError, match="matching SHA-256 link"):
        check(damaged, page, _produced())


@pytest.mark.parametrize("page", ["README.md", "README.en.md", "README.uk.md"])
@pytest.mark.parametrize("platform", ["Android", "iOS"])
def test_readme_rejects_downloads_swapped_between_named_products(page, platform):
    check = runpy.run_path(str(ROOT / "scripts/audit/check-mobile-release-links.py"))["readme_downloads"]
    text = (ROOT / page).read_text()
    section = re.search(rf"^### {platform}\n(.*?)(?=^##|\Z)", text, re.M | re.S)[1]
    first, second, *_ = [row for row in section.splitlines() if row.startswith("| **")]
    first_app, first_links = first.split(" | ", 1)
    second_app, second_links = second.split(" | ", 1)
    mixed = text.replace(first, first_app + " | " + second_links).replace(second, second_app + " | " + first_links)
    with pytest.raises(ValueError, match="application"):
        check(mixed, page, _produced())


@pytest.mark.parametrize("page", ["README.md", "README.en.md", "README.uk.md"])
def test_ios_device_label_cannot_point_to_the_simulator_file(page):
    check = runpy.run_path(str(ROOT / "scripts/audit/check-mobile-release-links.py"))["readme_downloads"]
    text = (ROOT / page).read_text()
    wrong_labels = text.replace("IPA", "ZIP")
    with pytest.raises(ValueError, match="file type"):
        check(wrong_labels, page, _produced())


def test_signing_certificate_is_pinned():
    lines = [l for l in (ROOT / "mobile/android-signing-cert.sha256").read_text().splitlines() if l and not l.startswith("#")]
    assert len(lines) == 1 and re.fullmatch(r"[0-9a-f]{64}", lines[0])
    assert "verify_signature" in (ROOT / "scripts/build-android-apk.sh").read_text()


@pytest.mark.parametrize("label", ["Signer #1", "V2 Signer:", "V3 Signer:", "V3.1 Signer:"])
def test_release_certificate_digest_from_android_build_tools(label):
    parse = runpy.run_path(str(ROOT / "scripts/mobile/apk-signer-digest.py"))["signer_digest"]
    expected = "ab" * 32
    report = (f"Number of signers: 1\n{label} public key SHA-256 digest: {'cd' * 32}\n"
              f"{label} certificate SHA-256 digest: {expected.upper()}\n"
              f"Source Stamp Signer certificate SHA-256 digest: {'ef' * 32}\n")
    assert parse(report) == expected
    assert parse(report + f"V3 Signer: certificate SHA-256 digest: {expected}\n") == expected


@pytest.mark.parametrize("report", [
    "Number of signers: 1\nSource Stamp Signer certificate SHA-256 digest: " + "ab" * 32,
    "Number of signers: 1\nV2 Signer: public key SHA-256 digest: " + "ab" * 32,
    "Number of signers: 1\nSigner #1 certificate SHA-256 digest: 00",
    "Number of signers: 2\nSigner #1 certificate SHA-256 digest: " + "ab" * 32,
    "Number of signers: 1\nV2 Signer: certificate SHA-256 digest: " + "ab" * 32
    + "\nV3 Signer: certificate SHA-256 digest: " + "cd" * 32,
])
def test_release_certificate_requires_an_unambiguous_signer(report):
    parse = runpy.run_path(str(ROOT / "scripts/mobile/apk-signer-digest.py"))["signer_digest"]
    with pytest.raises(ValueError):
        parse(report)


@pytest.mark.parametrize("pin", [" : ", "ab12"])
def test_signed_build_rejects_a_missing_or_malformed_pin_before_gradle(tmp_path, pin):
    sdk = tmp_path / "sdk"
    (sdk / "platforms/android-35").mkdir(parents=True)
    result = subprocess.run(
        ["bash", str(ROOT / "scripts/build-android-apk.sh"), str(tmp_path / "out")],
        env={**os.environ, "ANDROID_HOME": str(sdk), "ANDROID_BUILD_MODE": "auto",
             "ANDROID_KEYSTORE": str(tmp_path / "unused.jks"), "ANDROID_SIGNING_CERT_SHA256": pin,
             "GRADLE_BIN": "/bin/false", "CORGI_SHOP_URL": "https://shop.example.test"},
        capture_output=True, text=True, check=False,
    )
    assert result.returncode != 0
    assert "Expected a SHA-256 signing certificate pin" in result.stderr


@pytest.mark.parametrize("mode", ["verify-release", "auto", "release"])
def test_android_packaging_diagnostics_preserve_failure_and_only_trace_unsigned_verification(tmp_path, mode):
    sdk = tmp_path / "sdk"
    (sdk / "platforms/android-35").mkdir(parents=True)
    gradle = tmp_path / "gradle"
    gradle.write_text('#!/bin/sh\necho "gradle $*"\nexit 19\n')
    gradle.chmod(0o700)
    env = {"PATH": os.environ["PATH"], "ANDROID_HOME": str(sdk), "ANDROID_BUILD_MODE": mode,
           "GRADLE_BIN": str(gradle), "CORGI_SHOP_URL": "https://shop.example.test"}
    if mode == "release":
        env.update(ANDROID_KEYSTORE=str(tmp_path / "unused.jks"), ANDROID_KEYSTORE_PASSWORD="fixture",
                   ANDROID_KEY_ALIAS="test", ANDROID_KEY_PASSWORD="fixture", ANDROID_SIGNING_CERT_SHA256="ab" * 32)
    result = subprocess.run(
        ["bash", str(ROOT / "scripts/build-android-apk.sh"), str(tmp_path / "out")],
        env=env, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 19
    assert ("--stacktrace" in result.stdout.split()) == (mode == "verify-release")
    assert not list((tmp_path / "out").iterdir())


def test_mobile_packages_are_built_for_every_head_of_main():
    """The release belongs to the head of main: the packages must be built for it whatever files the last commit touched.

    v28.119.0 was published without the client and the update manifests because a CI-only commit became the head
    and the paths filter skipped «Mobile packages» for it.
    """
    import yaml

    triggers = yaml.safe_load((ROOT / ".github/workflows/mobile-release.yml").read_text())[True]
    assert triggers["push"] == {"branches": ["main"]}
    packaging_scripts = {
        "scripts/build-android-apk.sh",
        "scripts/mobile/apk-signer-digest.py",
        "scripts/mobile/build-xray-aar.sh",
        "scripts/mobile/xray-artifact.py",
        "scripts/ios/**",
        "scripts/build-ios-*.sh",
    }
    assert packaging_scripts.issubset(triggers["pull_request"]["paths"])


@pytest.mark.skipif(os.environ.get("RUN_LIVE_RELEASE_LINK_CHECK") != "1", reason="explicit live GitHub check")
def test_live_readme_mobile_links_match_latest_published_release():
    """REQ-QA-0031: execute the standalone live audit used by Autonomous audit."""
    checker = runpy.run_path(str(ROOT / "scripts/audit/check-mobile-release-links.py"))
    result = checker["verify"]()
    assert result["tag"] == checker["published_versions"]()["tag"]
    assert {asset["name"] for asset in result["assets"]} == _produced()
    assert len(result["ios_assets"]) == 4
