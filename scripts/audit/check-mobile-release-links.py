#!/usr/bin/env python3
"""Check the mobile downloads and checksums offered on the shop landing pages."""

from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPOSITORY = "booarkz-cpu/shop-by-boo"
LINK = re.compile(r"https://github\.com/booarkz-cpu/shop-by-boo/releases/latest/download/([A-Za-z0-9._-]+)")
MOBILE_TAG = re.compile(r"mobile-v(\d+\.\d+\.\d+)-([1-9]\d*)-client-v(\d+\.\d+\.\d+)-([1-9]\d*)")
TAGGED_IOS = re.compile(
    r"https://github\.com/booarkz-cpu/shop-by-boo/releases/download/"
    r"(v\d+\.\d+\.\d+|mobile-v\d+\.\d+\.\d+-\d+-client-v\d+\.\d+\.\d+-\d+)/"
    r"(corgi_lusi_ios_(user|admin)_(\d+_\d+_\d+)_(unsigned\.ipa|simulator\.zip))"
)
READMES = [
    ROOT / "README.md",
    ROOT / "README.en.md",
    ROOT / "README.uk.md",
]
APP_ROLES = {
    "Магазин": "user", "Shop": "user", "Lucy Admin": "admin",
    "Корги Люси: клиент": "client", "Corgi Lucy Client": "client", "Коргі Люсі: клієнт": "client",
}
ANDROID_APKS = {
    "user": "corgi-lusi-android.apk",
    "client": "corgi-lusi-client.apk",
    "admin": "corgi-lusi-android-admin.apk",
}


class RedirectRecorder(urllib.request.HTTPRedirectHandler):
    def __init__(self) -> None:
        super().__init__()
        self.locations: list[str] = []

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.locations.append(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def gradle_version(relative: str) -> tuple[str, int]:
    text = (ROOT / relative).read_text(encoding="utf-8")
    name = re.search(r'^\s*versionName = "(\d+\.\d+\.\d+)"\s*$', text, re.M)
    code = re.search(r"^\s*versionCode = ([1-9]\d*)\s*$", text, re.M)
    if not name or not code:
        raise ValueError(f"{relative}: release version was not found")
    return name.group(1), int(code.group(1))


def source_versions() -> dict:
    family_name, family_code = gradle_version("apps/vpn-shop/android/app/build.gradle.kts")
    if gradle_version("apps/lucy-admin/android/app/build.gradle.kts") != (family_name, family_code):
        raise ValueError("Shop and Lucy Admin versions differ")
    client_name, client_code = gradle_version("apps/vpn-client/android/app/build.gradle.kts")
    return mobile_versions(family_name, family_code, client_name, client_code)


def published_versions() -> dict:
    """The cabinet keeps offering the published packages while the next versions are being built."""
    catalog = (ROOT / "services/backend/app/mobile_catalog.py").read_text(encoding="utf-8")
    prefix = f"https://github.com/{REPOSITORY}/releases/download/"
    tags = re.findall(rf'^MOBILE_RELEASE = "{re.escape(prefix)}([^/"\s]+)/"$', catalog, re.M)
    match = MOBILE_TAG.fullmatch(tags[0]) if len(tags) == 1 else None
    if not match:
        raise ValueError("Expected one official tagged mobile release in the download catalog")
    family_name, family_code, client_name, client_code = match.groups()
    return mobile_versions(family_name, int(family_code), client_name, int(client_code))


def mobile_versions(family_name: str, family_code: int, client_name: str, client_code: int) -> dict:
    tag = f"mobile-v{family_name}-{family_code}-client-v{client_name}-{client_code}"
    return {
        "tag": tag,
        "family_name": family_name,
        "family_code": family_code,
        "client_name": client_name,
        "client_code": client_code,
        "prefix": f"https://github.com/{REPOSITORY}/releases/download/{tag}/",
    }


def produced_apks() -> set[str]:
    build = (ROOT / "scripts/build-android-apk.sh").read_text()
    names = set(re.findall(r'stable="([a-z0-9.-]+\.apk)"', build))
    names |= set(re.findall(r"cp \"\$client\" dist/mobile/([a-z0-9.-]+\.apk)", (ROOT / ".github/workflows/mobile-release.yml").read_text()))
    return names


def table_packages(section: str, page: str) -> list[tuple[str, str]]:
    packages = []
    for row in section.splitlines():
        if not row.startswith("|"):
            continue
        links = re.findall(r"\[([^\]]+)\]\(([^)\s]+)\)", row)
        if not links:
            continue
        name = row.split("|")[1].split(" · ", 1)[0].strip().strip("*")
        if name not in APP_ROLES:
            raise ValueError(f"{page}: unknown application in download table: {name}")
        for index in range(0, len(links), 2):
            label, package = links[index]
            if index + 1 >= len(links) or links[index + 1][1] != package + ".sha256":
                raise ValueError(f"{page}: expected the matching SHA-256 link next to {package}")
            extension = package.rsplit(".", 1)[-1]
            if not re.search(rf"\b{re.escape(extension)}\b", label, re.I):
                raise ValueError(f"{page}: download label {label!r} does not identify the file type of {package}")
            packages.append((APP_ROLES[name], package))
    return packages


def check_mobile_summary(text: str, page: str, current: dict) -> None:
    release = f"https://github.com/{REPOSITORY}/releases/tag/{current['tag']}"
    links = re.findall(r"\]\(([^)\s]+)\)", text)
    if not links or links[0] != release or current["prefix"] + "mobile-channel.json" not in links:
        raise ValueError(f"{page}: expected the published mobile release and its signing status")
    for key in ("family", "client"):
        label = f"{current[key + '_name']} ({current[key + '_code']})"
        if label not in text:
            raise ValueError(f"{page}: missing published version {label}")


def check_android(section: str, page: str, apks: set[str], current: dict) -> None:
    android = table_packages(section, page)
    expected = {(role, current["prefix"] + apk) for role, apk in ANDROID_APKS.items()}
    if set(ANDROID_APKS.values()) != apks or len(android) != len(expected) or set(android) != expected:
        raise ValueError(f"{page}: expected the current mobile APK for each named application")


def wiki_downloads(text: str, locale: str, apks: set[str]) -> None:
    page = f"docs/wiki/{locale}/Mobile.md"
    current = published_versions()
    parts = re.split(r"^## (.+)$", text, flags=re.M)
    if parts[1:4:2] != ["Android", "iOS"]:
        raise ValueError(f"{page}: expected Android and iOS sections")
    intro, android, ios = parts[0], parts[2], parts[4]
    check_mobile_summary(intro, page, current)
    check_android(android, page, apks, current)
    readme = {"ru": "README.md", "en": "README.en.md", "uk": "README.uk.md"}[locale]
    if f"](../../../{readme}#ios)" not in ios:
        raise ValueError(f"{page}: missing localized iOS instructions")


def readme_downloads(text: str, page: str, apks: set[str]) -> set[tuple[str, str]]:
    sections = re.split(r"^## .+$", text, maxsplit=2, flags=re.M)
    parts = re.split(r"^### (.+)$", sections[1], flags=re.M) if len(sections) > 1 else []
    platforms = dict(zip(parts[1::2], parts[2::2], strict=True))
    if set(platforms) != {"Android", "iOS"} or len(parts) != 5:
        raise ValueError(f"{page}: expected Android and iOS in the first download section")

    current = published_versions()
    check_mobile_summary(sections[1], page, current)
    check_android(platforms["Android"], page, apks, current)

    ios = set()
    variants = []
    versions = set()
    for row_role, url in table_packages(platforms["iOS"], page):
        match = TAGGED_IOS.fullmatch(url)
        if not match:
            raise ValueError(f"{page}: invalid iOS release link {url}")
        tag, name, role, version, kind = match.groups()
        if tag != current["tag"] or version != current["family_name"].replace(".", "_"):
            raise ValueError(f"{page}: iOS package {name} is not the current mobile release")
        if row_role != role:
            raise ValueError(f"{page}: {name} belongs to a different application")
        ios.add((tag, name))
        variants.append((role, kind))
        versions.add((tag, version))
    expected_variants = {(role, kind) for role in ("user", "admin") for kind in ("unsigned.ipa", "simulator.zip")}
    if len(variants) != len(expected_variants) or set(variants) != expected_variants or len(versions) != 1:
        raise ValueError(f"{page}: expected a device and simulator build per app from the same release")
    return ios


def check_channel(record: bytes, asset: dict, current: dict, assets: dict) -> None:
    if len(record) > 16384 or "sha256:" + hashlib.sha256(record).hexdigest() != asset.get("digest"):
        raise ValueError("mobile-channel.json: invalid digest or size")
    channel = json.loads(record)
    if channel.get("schema") != 1 or channel.get("tag") != current["tag"]:
        raise ValueError("mobile-channel.json: unexpected schema or release")
    for key in ("family", "client"):
        expected = {"versionName": current[key + "_name"], "versionCode": current[key + "_code"]}
        if channel.get(key) != expected:
            raise ValueError(f"mobile-channel.json: unexpected {key} version")
    version = current["family_name"].replace(".", "_")
    signed = {f"corgi_lusi_ios_{role}_{version}_signed.ipa" for role in ("user", "admin")}
    published = {name for name in assets if name.endswith("_signed.ipa")}
    if channel.get("ios") == "blocked_missing_apple_identity" and not published:
        return
    if channel.get("ios") != "signed" or published != signed:
        raise ValueError("mobile-channel.json: iOS signing status does not match the published packages")


def verify_checksum(asset: dict, checksum: dict, url: str) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": "shop-by-boo-release-link-audit"})
    with urllib.request.urlopen(request, timeout=30) as response:
        record = response.read(1025)
    if len(record) > 1024 or "sha256:" + hashlib.sha256(record).hexdigest() != checksum["digest"]:
        raise ValueError(f"invalid checksum file for {asset['name']}")
    fields = record.decode("ascii").split()
    if len(fields) != 2 or fields[1].removeprefix("*") != asset["name"] or "sha256:" + fields[0] != asset["digest"]:
        raise ValueError(f"checksum does not match {asset['name']}")


def get_release(ref: str) -> dict:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "shop-by-boo-release-link-audit"}
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(f"https://api.github.com/repos/{REPOSITORY}/releases/{ref}", headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def resolve_permanent_download(url: str) -> tuple[int, str, list[str]]:
    recorder = RedirectRecorder()
    opener = urllib.request.build_opener(recorder)
    request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "shop-by-boo-release-link-audit"})
    with opener.open(request, timeout=60) as response:
        return response.status, response.geturl(), recorder.locations


def verify() -> dict:
    apks = produced_apks()
    pages = [readme_downloads(doc.read_text(), doc.name, apks) for doc in READMES]
    if any(ios != pages[0] for ios in pages[1:]):
        raise ValueError("localized README pages offer different iOS downloads")
    current = published_versions()
    for locale in ("ru", "en", "uk"):
        doc = ROOT / "docs/wiki" / locale / "Mobile.md"
        wiki_downloads(doc.read_text(encoding="utf-8"), locale, apks)

    release = get_release("tags/" + current["tag"])
    if release["draft"] or release["prerelease"] or release["tag_name"] != current["tag"]:
        raise ValueError("the current mobile release is not published")
    tag = release["tag_name"]
    assets = {asset["name"]: asset for asset in release["assets"]}
    with urllib.request.urlopen(current["prefix"] + "mobile-channel.json", timeout=30) as response:
        check_channel(response.read(16385), assets["mobile-channel.json"], current, assets)

    verified = []
    for name in sorted(apks):
        if name not in assets:
            raise ValueError(f"{name} is absent from release {tag}")
        asset = assets[name]
        if asset["size"] <= 0:
            raise ValueError(f"{name} is empty")
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", asset.get("digest") or ""):
            raise ValueError(f"{name} has no GitHub SHA-256 digest")
        permanent = current["prefix"] + name
        status, final_url, redirects = resolve_permanent_download(permanent)
        if status != 200:
            raise ValueError(f"{permanent} returned HTTP {status}")
        if not redirects or final_url == permanent:
            raise ValueError(f"{permanent} was not resolved")
        verify_checksum(asset, assets[name + ".sha256"], permanent + ".sha256")
        verified.append({"name": name, "size": asset["size"], "digest": asset["digest"]})

    # iOS filenames contain the app version and point to a specific distribution tag.
    releases = {tag: assets}
    ios = []
    for pinned_tag, name in sorted(pages[0]):
        if pinned_tag not in releases:
            pinned = get_release("tags/" + pinned_tag)
            if pinned["draft"] or pinned["prerelease"] or pinned["tag_name"] != pinned_tag:
                raise ValueError(f"expected published release {pinned_tag}")
            releases[pinned_tag] = {item["name"]: item for item in pinned["assets"]}
        files = releases[pinned_tag]
        asset = files[name]
        status, _, _ = resolve_permanent_download(asset["browser_download_url"])
        if status != 200 or asset["size"] <= 0:
            raise ValueError(f"{pinned_tag}/{name} is unavailable")
        checksum = files[name + ".sha256"]
        verify_checksum(asset, checksum, checksum["browser_download_url"])
        ios.append({"name": name, "size": asset["size"], "digest": asset["digest"]})

    feeds = {}
    for stem, expected_name, expected_code in (
        ("corgi-lusi-android", current["family_name"], current["family_code"]),
        ("corgi-lusi-android-admin", current["family_name"], current["family_code"]),
        ("corgi-lusi-client", current["client_name"], current["client_code"]),
    ):
        request = urllib.request.Request(
            f"https://raw.githubusercontent.com/{REPOSITORY}/mobile-updates/{stem}.json",
            headers={"User-Agent": "shop-by-boo-release-link-audit"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            feed = json.load(response)
        apk = current["prefix"] + stem + ".apk"
        if feed.get("versionName") != expected_name or feed.get("versionCode") != expected_code or feed.get("apk") != apk:
            raise ValueError(f"mobile-updates/{stem}.json does not match the published versions")
        asset = assets[stem + ".apk"]
        if feed.get("sha256") != asset["digest"].removeprefix("sha256:"):
            raise ValueError(f"mobile-updates/{stem}.json does not match the published APK")
        feeds[stem] = feed

    return {"tag": tag, "assets": verified, "ios_assets": ios, "feeds": feeds}


def main() -> int:
    result = verify()
    packages = result["assets"] + result["ios_assets"]
    total = sum(asset["size"] for asset in packages)
    print(f"Mobile release links: PASS; tag={result['tag']}; packages={len(packages)}; bytes={total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
