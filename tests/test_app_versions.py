"""Download links, the catalog and iOS projects use the Android Gradle versions."""
from pathlib import Path

import runpy

ROOT = Path(__file__).resolve().parents[1]
CHECKER = runpy.run_path(str(ROOT / "scripts/audit/check-mobile-release-links.py"))


def test_downloadable_versions_match_the_android_sources():
    current = CHECKER["source_versions"]()
    assert current["tag"] == "mobile-v3.9.2-3920-client-v1.10.3-1103"
    assert current["family_name"] == "3.9.2" and current["family_code"] == 3920
    assert current["client_name"] == "1.10.3" and current["client_code"] == 1103
    for name in ("README.md", "README.en.md", "README.uk.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert current["tag"] in text
        assert "3.9.2 (3920)" in text
        assert "1.10.3 (1103)" in text
        assert "releases/latest/download/corgi-lusi-" not in text
    catalog = (ROOT / "services/backend/app/mobile_catalog.py").read_text(encoding="utf-8")
    assert current["tag"] in catalog
    assert catalog.count('"version": "3.9.2"') == 2


def test_ios_projects_use_the_shop_version():
    current = CHECKER["source_versions"]()
    for relative in (
        "apps/vpn-shop/ios/VpnShopUser.xcodeproj/project.pbxproj",
        "apps/lucy-admin/ios/VpnShopAdmin.xcodeproj/project.pbxproj",
    ):
        text = (ROOT / relative).read_text(encoding="utf-8")
        assert f"MARKETING_VERSION = {current['family_name']};" in text
        assert f"CURRENT_PROJECT_VERSION = {current['family_code']};" in text


def test_installed_updater_reads_the_mobile_channel_before_the_distribution_feed():
    shop = (ROOT / "apps/vpn-shop/android/app/src/main/java/shop/remnawave/user/update/AppUpdate.kt").read_text()
    admin = (ROOT / "apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/update/AppUpdate.kt").read_text()
    client = (ROOT / "apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Updates.kt").read_text()
    assert 'mobile-updates/corgi-lusi-android.json"' in shop
    assert 'mobile-updates/corgi-lusi-android-admin.json"' in admin
    assert 'mobile-updates/corgi-lusi-client.json"' in client
    assert "latest/download/corgi-lusi-android.json" in shop
    assert "latest/download/corgi-lusi-client.json" in client
