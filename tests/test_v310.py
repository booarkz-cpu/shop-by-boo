"""3.1.0 audit, checksum and install-guide contracts."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUYER_APK = "https://github.com/booarkz-cpu/remnawave-vpn-shop/releases/download/v2.10.0/remnawave_vpn_shop_android_user_2_10_0.apk"
ADMIN_APK = "https://github.com/booarkz-cpu/remnawave-vpn-shop/releases/download/v2.12.0/remnawave_vpn_shop_android_admin_2_12_0.apk"


def test_release_310_is_current_and_documented():
    notes = (ROOT / "docs/archive/root/RELEASE_NOTES_V3_1_0.md").read_text()
    readme = (ROOT / "docs/archive/README_BEFORE_WORKSPACE.md").read_text()
    security = (ROOT / "docs/archive/SECURITY_BEFORE_ALPHA_6.md").read_text()
    instruction = (ROOT / "docs/archive/INSTRUCTION_BEFORE_ALPHA_6.md").read_text()
    assert "3.1.0" in notes and "Русский" in notes and "English" in notes
    assert "3.0.1" in notes and "3.0.0-realise" in readme
    assert BUYER_APK in readme and ADMIN_APK in readme
    assert "Как скачать приложения для Android и iOS" in readme
    assert "How to download the Android and iOS apps" in readme
    assert "sha256sum -c" in readme and "apps/vpn-shop/ios" in readme and "apps/lucy-admin/ios" in readme
    assert "3.1.0" in security and "safe_sha256" in security
    assert "9.14" in instruction
    assert "личный кабинет" in readme and "Конструктор тарифов" in readme


# The public plan list, the auto-renew status and the subscription file: tests/test_behaviour_plans_privacy.py (BACKLOG A1).


def test_install_guide_and_package_checksum():
    from app.mobile_catalog import safe_sha256
    digest = "ab" * 32
    assert safe_sha256(digest.upper()) == digest and safe_sha256("../etc") == "" and safe_sha256("a" * 63) == ""
    # The client APK pins the published family independently of the catalog.
    # Gradle can already point at the next, unpublished build.
    from app.mobile_catalog import OFFICIAL_APPS
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    base = "https://github.com/booarkz-cpu/shop-by-boo/releases/download/"
    tags = set(re.findall(
        re.escape(base) + r"(mobile-v(\d+\.\d+\.\d+)-[1-9]\d*-client-v\d+\.\d+\.\d+-[1-9]\d*)/corgi-lusi-client\.apk\)",
        readme,
    ))
    assert len(tags) == 1
    tag, version = tags.pop()
    apps = {app["id"]: app for app in OFFICIAL_APPS}
    for role, filename in (("android-user", "corgi-lusi-android.apk"), ("android-admin", "corgi-lusi-android-admin.apk")):
        expected = f"{base}{tag}/{filename}"
        assert apps[role]["url"] == expected
        assert apps[role]["checksum_url"] == expected + ".sha256"
        assert apps[role]["version"] == version
        assert f"]({expected})" in readme and f"]({expected}.sha256)" in readme
    cabinet = __import__("frontend_sources").cabinet_sources()
    admin = (ROOT / "apps/lucy-admin/web/src/main.tsx").read_text()
    assert "Скачать подписку" in cabinet and "/api/me/subscription-file" in cabinet
    assert "Контрольная сумма" in cabinet and "Контрольная сумма" in admin
    assert "client-logo" not in admin
    assert "Скачать подписку" in (ROOT / "apps/user-cabinet/src/i18n.tsx").read_text()
    assert "Контрольная сумма" in (ROOT / "apps/lucy-admin/web/src/i18n.tsx").read_text()
