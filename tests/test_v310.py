"""3.1.0 audit, checksum and install-guide contracts."""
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
    # The catalog links to the current mobile release, the same tag the Android sources declare.
    from app.mobile_catalog import OFFICIAL_APPS
    urls = {app["id"]: app["url"] for app in OFFICIAL_APPS}
    tag = "mobile-v3.9.4-3940-client-v1.10.4-1104"
    assert urls["android-user"].endswith(f"/releases/download/{tag}/corgi-lusi-android.apk")
    assert urls["android-admin"].endswith(f"/releases/download/{tag}/corgi-lusi-android-admin.apk")
    cabinet = __import__("frontend_sources").cabinet_sources()
    admin = (ROOT / "apps/lucy-admin/web/src/main.tsx").read_text()
    assert "Скачать подписку" in cabinet and "/api/me/subscription-file" in cabinet
    assert "Контрольная сумма" in cabinet and "Контрольная сумма" in admin
    assert "client-logo" not in admin
    assert "Скачать подписку" in (ROOT / "apps/user-cabinet/src/i18n.tsx").read_text()
    assert "Контрольная сумма" in (ROOT / "apps/lucy-admin/web/src/i18n.tsx").read_text()
