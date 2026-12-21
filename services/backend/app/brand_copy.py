"""Texts of the «Корги Люси» brand as the shop's defaults (owner's decision 4 of 2026-11-12: «да, везде»).

The source is docs/BRAND_COPY.md; tests/test_brand_copy.py keeps the two in step. Every text here is only a
default: what the owner wrote in the admin panel (Mini App subtitle, bot texts) always wins.

Payment copy is separate from the brand defaults and requires a current merchant confirmation."""
from __future__ import annotations

from datetime import datetime, time, timedelta, timezone
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .config import Settings

NAME = {"ru": "Корги Люси", "en": "Corgi Lusi", "uk": "Коргі Люсі"}
TITLE = {"ru": "Корги Люси — Свободный интернет без лишнего Гав",
         "en": "Corgi Lusi — Internet freedom without the extra woof",
         "uk": "Коргі Люсі — Вільний інтернет без зайвого Гав"}
HEADINGS = {
    "full": TITLE,
    "compact": {"ru": "Корги Люси — «Свободный Гав!»", "en": "Corgi Lusi — A free woof!",
                "uk": "Коргі Люсі — «Вільний Гав!»"},
    "miniapp": {"ru": "Корги Люси — Свободный интернет от Люси",
                "en": "Corgi Lusi — Internet freedom with Lusi",
                "uk": "Коргі Люсі — Вільний інтернет від Люсі"},
}
TAGLINE = {"ru": "Твой интернет. Твои правила. Твоя Люси", "en": "Your internet. Your rules. Your Lusi",
           "uk": "Твій інтернет. Твої правила. Твоя Люсі"}
SHORT = {"ru": "Выберите тариф и получите ссылку для подключения к VPN.",
         "en": "Choose a plan and get a link to connect to the VPN.",
         "uk": "Виберіть тариф і отримайте посилання для підключення до VPN."}
FULL = {"ru": "Корги Люси — VPN-сервис с простым подключением. Выберите тариф, оплатите и получите ссылку — приложение настроится само. "
              "Управлять подпиской можно в Telegram-боте, личном кабинете и приложении. Твой интернет. Твои правила. Твоя Люси.",
        "en": "Corgi Lusi is a VPN service that is simple to connect. Pick a plan, pay and get a link — the app sets itself up. "
              "Manage your subscription in the Telegram bot, the web cabinet or the app. Your internet. Your rules. Your Lusi.",
        "uk": "Коргі Люсі — VPN-сервіс із простим підключенням. Оберіть тариф, оплатіть і отримайте посилання — застосунок налаштується сам. "
              "Керувати підпискою можна в Telegram-боті, особистому кабінеті та застосунку. Твій інтернет. Твої правила. Твоя Люсі."}
MAINTENANCE = {"ru": "Люси ненадолго ушла на прогулку: идут технические работы. Подписки работают как обычно — скоро вернёмся.",
               "en": "Lusi is out for a short walk: maintenance in progress. Your subscriptions keep working — we will be back soon.",
               "uk": "Люсі ненадовго пішла на прогулянку: тривають технічні роботи. Підписки працюють як звичайно — скоро повернемося."}

# What /api/public/config hands to the cabinet, the Mini App and the apps.
PUBLIC = {"name": NAME, "title": TITLE["ru"], "tagline": TAGLINE, "short": SHORT, "full": FULL, "maintenance": MAINTENANCE}


def _localized(defaults: dict[str, str], overrides: dict[str, str]) -> dict[str, str]:
    return {lang: overrides.get(lang, "").strip() or fallback for lang, fallback in defaults.items()}


def public_copy(settings: Settings, *, default_name: bool = True, default_miniapp: bool = True) -> dict:
    headings = {key: value for key, value in HEADINGS.items() if key != "miniapp" or default_miniapp}
    return {**PUBLIC, **({"headings": headings} if default_name else {}),
            "short": _localized(SHORT, settings.shop_service_descriptions),
            "maintenance": _localized(MAINTENANCE, settings.shop_maintenance_messages)}


_SBP = {"ru": "В ЮKassa можно оплатить через СБП.", "en": "You can pay by SBP through YooKassa.",
        "uk": "У ЮKassa можна сплатити через СБП."}
_MIR = {"ru": "В ЮKassa можно оплатить картой «Мир».", "en": "You can pay with a Mir card through YooKassa.",
        "uk": "У ЮKassa можна сплатити карткою «Мир»."}
_BOTH = {"ru": "В ЮKassa можно оплатить через СБП или картой «Мир».",
         "en": "You can pay by SBP or with a Mir card through YooKassa.",
         "uk": "У ЮKassa можна сплатити через СБП або карткою «Мир»."}


def yookassa_copy(settings: Settings, providers: list[str]) -> dict:
    """Never infer Mir from generic card support. Do not expose the account or credentials."""
    display = settings.yookassa_display
    if (not display or not display.methods or display.shop_id != settings.yookassa_shop_id
            or not display.shop_id.strip() or not settings.yookassa_secret_key.strip()
            or not settings.yookassa_webhook_ip_allowlist.strip() or "yookassa" not in providers
            or settings.payments_sandbox or settings.default_currency != "RUB"):
        return {}
    now = datetime.now(timezone.utc)
    if display.valid_until < now.date():
        return {}
    # Do not let a cached page advertise methods indefinitely after a configuration change.
    expiry = min(datetime.combine(display.valid_until, time.max, timezone.utc), now + timedelta(minutes=15))
    labels = {}
    if "sbp" in display.methods:
        labels["sbp"] = _SBP
    if "mir" in display.methods:
        labels["card"] = _MIR
    return {**labels, "all": _BOTH if len(labels) == 2 else next(iter(labels.values())),
            "expires": int(expiry.timestamp())}
