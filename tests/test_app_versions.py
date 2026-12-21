"""Download links follow the published catalog. Android and iOS sources agree for the next build."""
import re
import runpy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CHECKER = runpy.run_path(str(ROOT / "scripts/audit/check-mobile-release-links.py"))


def test_readmes_and_catalog_offer_the_published_builds():
    published = CHECKER["published_versions"]()
    source = CHECKER["source_versions"]()
    for product in ("family", "client"):
        name = f"{product}_name"
        code = f"{product}_code"
        published_version = tuple(map(int, published[name].split(".")))
        source_version = tuple(map(int, source[name].split(".")))
        assert published_version <= source_version
        assert published[code] <= source[code]
        if published[code] == source[code]:
            assert published_version == source_version
    for name in ("README.md", "README.en.md", "README.uk.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert published["tag"] in text
        for product in ("family", "client"):
            assert f"{published[product + '_name']} ({published[product + '_code']})" in text
        assert "releases/latest/download/corgi-lusi-" not in text
    catalog = (ROOT / "services/backend/app/mobile_catalog.py").read_text(encoding="utf-8")
    assert catalog.count(f'"version": "{published["family_name"]}"') == 2


@pytest.mark.parametrize("release", [
    "https://example.test/other/mobile-v3.9.2-3920-client-v1.10.3-1103/",
    "https://github.com/booarkz-cpu/shop-by-boo/releases/latest/download/",
    "https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.2-0-client-v1.10.3-1103/",
])
def test_published_catalog_requires_an_official_versioned_release(tmp_path, monkeypatch, release):
    catalog = tmp_path / "services/backend/app/mobile_catalog.py"
    catalog.parent.mkdir(parents=True)
    catalog.write_text(f'MOBILE_RELEASE = "{release}"\n', encoding="utf-8")
    published_versions = CHECKER["published_versions"]
    monkeypatch.setitem(published_versions.__globals__, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="official tagged mobile release"):
        published_versions()


def test_mobile_overview_tracks_source_versions_and_build_numbers():
    source = CHECKER["source_versions"]()
    lines = (ROOT / "docs/MOBILE.md").read_text(encoding="utf-8").splitlines()
    for label, platform, product in (
        ("VPN Shop", "Android и iOS", "family"),
        ("Lucy Admin", "Android и iOS", "family"),
        ("Корги Люси: клиент", "Android", "client"),
    ):
        rows = [line for line in lines if line.startswith(f"| {label} |")]
        assert rows == [f"| {label} | {platform} | {source[product + '_name']} | {source[product + '_code']} |"]


def test_ios_projects_use_the_shop_version():
    current = CHECKER["source_versions"]()
    for relative in (
        "apps/vpn-shop/ios/VpnShopUser.xcodeproj/project.pbxproj",
        "apps/lucy-admin/ios/VpnShopAdmin.xcodeproj/project.pbxproj",
    ):
        text = (ROOT / relative).read_text(encoding="utf-8")
        assert f"MARKETING_VERSION = {current['family_name']};" in text
        assert f"CURRENT_PROJECT_VERSION = {current['family_code']};" in text
        directory = Path(relative).parents[1].as_posix()
        table = (ROOT / "docs/TECH_STACK.md").read_text(encoding="utf-8").splitlines()
        row, = [line for line in table if line.endswith(f"`{directory}` |")]
        assert f"iOS {current['family_name']} |" in row


def test_installed_updater_reads_the_mobile_channel_before_the_distribution_feed():
    shop = (ROOT / "apps/vpn-shop/android/app/src/main/java/shop/remnawave/user/update/AppUpdate.kt").read_text()
    admin = (ROOT / "apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/update/AppUpdate.kt").read_text()
    client = (ROOT / "apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Updates.kt").read_text()
    assert 'mobile-updates/corgi-lusi-android.json"' in shop
    assert 'mobile-updates/corgi-lusi-android-admin.json"' in admin
    assert 'mobile-updates/corgi-lusi-client.json"' in client
    assert "latest/download/corgi-lusi-android.json" in shop
    assert "latest/download/corgi-lusi-client.json" in client


@pytest.mark.parametrize(("guide", "mobile_page"), [
    ("docs/ru/new/ANDROID_CLIENT_APP.md", "../../wiki/ru/Mobile.md#android"),
    ("docs/en/guides/CLIENT_APPS.md", "../../wiki/en/Mobile.md#android"),
    ("docs/uk/guides/CLIENT_APPS.md", "../../wiki/uk/Mobile.md#android"),
])
def test_client_guides_offer_the_installed_feed_and_current_downloads(guide, mobile_page):
    source = ROOT / "apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Updates.kt"
    text = source.read_text(encoding="utf-8")
    feed = re.search(r'^\s*const val MANIFEST = "([^"]+)"', text, re.M)[1]
    distribution = re.search(r'^\s*const val DISTRIBUTION_MANIFEST = "([^"]+)"', text, re.M)[1]
    guide_text = (ROOT / guide).read_text(encoding="utf-8")
    assert f"]({mobile_page})" in guide_text
    assert f"]({feed})" in guide_text
    assert f"]({distribution})" in guide_text
