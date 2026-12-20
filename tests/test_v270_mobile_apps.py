import json
from pathlib import Path

import mobile.client_rules as rules

ROOT = Path(__file__).resolve().parents[1]


def test_mobile_base_and_node_rules():
    assert rules.normalize_base("https://api.example.com/") == "https://api.example.com"
    assert rules.normalize_base("http://10.0.2.2:8000") == "http://10.0.2.2:8000"
    for bad in ("http://shop.example.com", "https://user:pass@api.example.com", "ftp://api.example.com", ""):
        try:
            rules.normalize_base(bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    node = rules.public_node({"name": "203.0.113.10", "status": "online", "users_online": 3, "address": "secret"})
    assert node == {"name": "node", "country": "", "status": "online", "users_online": 3}
    assert "address" not in node
    assert rules.error_detail('{"detail":"Доступ ограничен"}', 403) == "Доступ ограничен"
    assert rules.error_detail("not-json", 500) == "HTTP 500"


def test_mobile_catalogs_are_complete_and_copied():
    for name in ("user", "admin"):
        catalog = json.loads((ROOT / f"packages/localization/{name}.json").read_text())
        assert set(catalog) == {"ru", "en", "uk"}
        assert catalog["ru"].keys() == catalog["en"].keys()
        assert all(catalog["ru"].values()) and all(catalog["en"].values())
    assert (ROOT / "apps/vpn-shop/android/app/src/main/assets/l10n.json").read_text() == (ROOT / "packages/localization/user.json").read_text()
    assert (ROOT / "apps/lucy-admin/android/app/src/main/assets/l10n.json").read_text() == (ROOT / "packages/localization/admin.json").read_text()
    assert (ROOT / "apps/vpn-shop/ios/VpnShopUser/l10n.json").read_text() == (ROOT / "packages/localization/user.json").read_text()
    assert (ROOT / "apps/lucy-admin/ios/VpnShopAdmin/l10n.json").read_text() == (ROOT / "packages/localization/admin.json").read_text()


def test_vpn_power_actions_have_distinct_localized_labels():
    catalog = json.loads((ROOT / "packages/localization/user.json").read_text())
    assert {lang: texts["vpn_disconnect"] for lang, texts in catalog.items()} == {
        "ru": "Отключить", "en": "Disconnect", "uk": "Відключити",
    }
    assert catalog == json.loads((ROOT / "services/backend/app/assets/mobile_strings.json").read_text())


def test_admin_payment_and_fulfillment_have_separate_localized_states():
    catalog = json.loads((ROOT / "packages/localization/admin.json").read_text())
    payment_codes = {"creating", "creation_unknown", "pending", "paid", "fulfilled", "failed", "refunded"}
    fulfillment_codes = {"pending", "processing", "completed", "failed", "refunded"}
    examples = {
        "ru": ("Оплачен", "Исполнение: Ошибка"),
        "en": ("Paid", "Fulfillment: Failed"),
        "uk": ("Оплачено", "Виконання: Помилка"),
    }
    for language, texts in catalog.items():
        assert all(texts[f"payment_state_{code}"] for code in payment_codes)
        assert all(texts[f"fulfillment_state_{code}"] for code in fulfillment_codes)
        failure = texts["fulfillment_state_label"].format(status=texts["fulfillment_state_failed"])
        assert (texts["payment_state_paid"], failure) == examples[language]
        assert texts["payment_state_paid"] != texts["payment_state_fulfilled"]
        assert texts["payment_state_failed"] != texts["fulfillment_state_failed"]


def test_native_clients_keep_session_bounds():
    user_android = (ROOT / "apps/vpn-shop/android/app/src/main/java/shop/remnawave/user/MainActivity.kt").read_text()
    admin_android = (ROOT / "apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt").read_text()
    user_ios = (ROOT / "apps/vpn-shop/ios/VpnShopUser/VpnShopUserApp.swift").read_text()
    admin_ios = (ROOT / "apps/lucy-admin/ios/VpnShopAdmin/VpnShopAdminApp.swift").read_text()
    for source, client in (
        (user_android, "android-user"),
        (admin_android, "android-admin"),
        (user_ios, "ios-user"),
        (admin_ios, "ios-admin"),
    ):
        assert client in source
        assert "Bearer" in source
        assert "instanceFollowRedirects = false" in source or "completionHandler(nil)" in source
        assert "10.0.2.2" in source
        assert "Log." not in source
        assert "println(token" not in source
    assert "X-Shop-Client" in user_android and "X-Shop-Client" in admin_android
    assert "Idempotency-Key" in user_android
    assert "device_option_id" in user_android
    assert "/api/admin/platform/summary" in admin_android
    assert "publicNode" in user_android and "publicNode" in admin_ios
    from starlette.requests import Request

    from app.mobile_auth import MOBILE_CLIENTS, mobile_client_name, session_body
    assert MOBILE_CLIENTS == {"android-user", "android-admin", "ios-user", "ios-admin"}

    def req(client):
        return Request({"type": "http", "method": "POST", "path": "/api/auth/login", "client": ("10.0.0.1", 1), "query_string": b"",
                        "headers": [(b"x-shop-client", client.encode())]})
    assert mobile_client_name(req("iOS-User ")) == "ios-user" and mobile_client_name(req("desktop")) == ""
    assert session_body(req("browser"), "jwt-token", {"ok": True}) == {"ok": True}, "a browser gets cookies, never a bearer token in the body"
    assert "LicenseRef-CorgiLusi-Commercial-Use" in (ROOT / "mobile/LICENSE").read_text()
    assert "Android и iOS" in (ROOT / "LICENSE").read_text()


def test_localization_covers_mobile_and_web_patterns():
    cabinet = (ROOT / "apps/user-cabinet/src/i18n.tsx").read_text()
    mini = __import__("frontend_sources").cabinet_i18n()
    admin = (ROOT / "apps/lucy-admin/web/src/i18n.tsx").read_text()
    assert 'aria-label' in cabinet and 'aria-label' in mini and 'aria-label' in admin
    assert "Онлайн" in cabinet and "Online ${online[1]} of ${online[2]}" in cabinet
    assert "Online ${online[1]} of ${online[2]}" in mini
    notes = (ROOT / "docs/archive/root/RELEASE_NOTES_V2_7_0.md").read_text()
    mobile = (ROOT / "docs/archive/MOBILE_BEFORE_ALPHA_6.md").read_text()
    assert "2.7.0" in notes and "Android" in notes and "iOS" in notes
    assert "Русский" in mobile and "English" in mobile
    assert "9.6" in (ROOT / "docs/archive/INSTRUCTION_BEFORE_ALPHA_6.md").read_text()
