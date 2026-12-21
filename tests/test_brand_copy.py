"""Brand texts as defaults (owner's decision 4 of 2026-11-12, «да, везде»): one source, the same words everywhere."""
import json
import re
from pathlib import Path

import pytest

from app import brand_copy, bot_texts
from test_subscription_commerce import database  # noqa: F401 — the shared database fixture

ROOT = Path(__file__).resolve().parents[1]
DOC = (ROOT / "docs/BRAND_COPY.md").read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def test_texts_are_the_ones_of_the_brand_document():
    doc = _flat(DOC)
    assert brand_copy.TITLE["ru"] in doc
    assert brand_copy.TAGLINE["ru"] in doc
    for lang in ("ru", "en"):
        assert _flat(brand_copy.FULL[lang]) in doc
        assert brand_copy.MAINTENANCE[lang] in doc
    assert brand_copy.SHORT["en"] in doc
    assert brand_copy.SHORT["ru"] in doc
    assert "СБП" not in brand_copy.SHORT["ru"] and "Visa" not in str(brand_copy.PUBLIC) and "Mastercard" not in str(brand_copy.PUBLIC)


def test_every_language_has_every_text():
    for key in ("name", "tagline", "short", "full", "maintenance"):
        assert set(brand_copy.PUBLIC[key]) == {"ru", "en", "uk"}, key
        assert all(v.strip() for v in brand_copy.PUBLIC[key].values()), key


def test_lucy_tariff_copy_covers_cards_comparison_and_plain_text():
    tariffs = DOC.split("\n## Тарифы\n", 1)[1].split("\n## ", 1)[0]
    cards, comparison = tariffs.split("### Сравнительный блок", 1)
    table, plain = comparison.split("### Простой текстовый вариант", 1)
    plain = plain.split("```text\n", 1)[1].split("```", 1)[0]
    rows = [[cell.strip() for cell in line.strip("|").split("|")]
            for line in table.splitlines() if line.startswith("|")]
    assert rows[0] == ["", "Lucy Mini — Test", "Lucy Max", "Lucy Ultra"]
    values = {row[0]: row[1:] for row in rows[2:]}
    assert values["Устройства"] == ["1", "2", "4"]
    assert values["Срок"][0] == "3 дня" and values["Цена"][0] == "Бесплатно"
    assert values["Трафик"][1:] == ["Без лимита", "Без лимита"]
    for name, facts in [("Lucy Mini — Test", ["3 дня", "1 устройство", "бесплатно"]),
                        ("Lucy Max", ["2 устройства", "без лимита"]),
                        ("Lucy Ultra", ["4 устройства", "без лимита", "дешевле"])]:
        card = cards.split(f"### {name}\n", 1)[1].split("\n### ", 1)[0]
        short = next(line for line in plain.splitlines() if line.startswith(name + ":"))
        for fact in facts:
            assert fact in card.casefold() and fact in short.casefold()
    assert "подключение за минуту" not in cards.casefold()


def test_the_english_name_is_one_everywhere():
    assert bot_texts.DEFAULTS["shop_name"][2] == brand_copy.NAME["en"] == "Corgi Lusi"
    for path in (ROOT / "services/backend/app").glob("*.py"):
        assert "Corgi Lucy" not in path.read_text(encoding="utf-8"), path.name


def test_bot_welcome_carries_the_tagline_in_three_languages():
    for lang, index in (("ru", 1), ("en", 2), ("uk", 3)):
        assert brand_copy.TAGLINE[lang] in bot_texts.DEFAULTS["welcome"][index]
        assert "{name}" in bot_texts.DEFAULTS["welcome"][index]


@pytest.mark.parametrize("relative", [
    "packages/localization/user.json",
    "services/backend/app/assets/mobile_strings.json",
    "apps/vpn-shop/android/app/src/main/assets/l10n.json",
    "apps/vpn-shop/ios/VpnShopUser/l10n.json",
])
def test_shop_login_tagline_matches_the_bot_and_miniapp(relative):
    translations = json.loads((ROOT / relative).read_text(encoding="utf-8"))
    assert {lang: translations[lang]["tagline"] for lang in brand_copy.TAGLINE} == brand_copy.TAGLINE


def test_cabinet_maintenance_screen_uses_the_brand_text():
    stickers = (ROOT / "apps/user-cabinet/src/stickers.tsx").read_text(encoding="utf-8")
    assert f'MAINTENANCE_TEXT = "{brand_copy.MAINTENANCE["ru"]}"' in stickers


@pytest.mark.asyncio
async def test_public_config_hands_out_the_brand_and_keeps_the_owners_subtitle(database):
    from app.main import public_config
    from app.models import AppSetting
    out = await public_config(database)
    assert out["brand"]["tagline"]["ru"] == brand_copy.TAGLINE["ru"] and out["miniapp"]["subtitle"] == brand_copy.TAGLINE["ru"]
    assert out["miniapp"]["subtitle_is_default"] is True
    subtitle = AppSetting(key="miniapp_subtitle", value="Своя строка")
    database.add(subtitle)
    for value in ("Своя строка", brand_copy.TAGLINE["ru"], ""):
        subtitle.value = value
        await database.commit()
        configured = (await public_config(database))["miniapp"]
        assert configured["subtitle"] == value
        assert configured["subtitle_is_default"] is False


def test_maintenance_answer_carries_the_brand_text():
    from app.main import _maintenance_response
    body = json.loads(_maintenance_response().body)
    assert body["detail"] == "Service is in maintenance mode" and body["message"] == brand_copy.MAINTENANCE


def test_example_env_contains_customer_copy_in_all_cabinet_languages():
    from dotenv import dotenv_values

    sample = dotenv_values(ROOT / ".env.example")
    for key in ("SHOP_SERVICE_DESCRIPTIONS", "SHOP_MAINTENANCE_MESSAGES"):
        translations = json.loads(sample[key])
        assert set(translations) == {"ru", "en", "uk"}
        assert all(text.strip() for text in translations.values())


@pytest.mark.asyncio
async def test_dotenv_overrides_public_description_and_maintenance_by_language(database, tmp_path, monkeypatch):
    from app import main
    from app.config import Settings

    env = tmp_path / ".env"
    env.write_text(
        """SHOP_SERVICE_DESCRIPTIONS='{"ru":"Описание магазина","en":"Shop description","uk":"  "}'\n"""
        """SHOP_MAINTENANCE_MESSAGES='{"ru":"Люси скоро вернётся","en":"Lusi will be back","fr":"unused"}'\n""",
        encoding="utf-8",
    )
    for key in ("SHOP_SERVICE_DESCRIPTIONS", "SHOP_MAINTENANCE_MESSAGES"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(main, "settings", Settings(_env_file=env))
    expected = {"ru": "Люси скоро вернётся", "en": "Lusi will be back", "uk": brand_copy.MAINTENANCE["uk"]}
    config = await main.public_config(database)
    assert config["brand"]["short"] == {"ru": "Описание магазина", "en": "Shop description", "uk": brand_copy.SHORT["uk"]}
    assert config["brand"]["maintenance"] == expected
    response = main._maintenance_response()
    assert response.status_code == 503 and response.headers["retry-after"] == "60"
    assert json.loads(response.body)["message"] == expected
    assert brand_copy.PUBLIC["short"]["en"] != "Shop description"


@pytest.mark.asyncio
async def test_default_headings_are_localized_and_owner_names_win(database):
    from app.main import public_config
    from app.models import AppSetting

    config = await public_config(database)
    headings = config["brand"]["headings"]
    assert headings["full"]["ru"] == config["brand"]["title"]
    for key in ("full", "compact", "miniapp"):
        assert set(headings[key]) == {"ru", "en", "uk"}
        assert headings[key]["ru"] in DOC
        for lang, name in brand_copy.NAME.items():
            assert headings[key][lang].startswith(name + " — ")
    database.add(AppSetting(key="miniapp_title", value="Мой магазин"))
    await database.commit()
    config = await public_config(database)
    assert "miniapp" not in config["brand"]["headings"]
    assert config["miniapp"]["title"] == "Мой магазин"
    assert config["brand"]["headings"]["full"] == headings["full"]
    database.add(AppSetting(key="app_name", value="Другой бренд"))
    await database.commit()
    config = await public_config(database)
    assert "headings" not in config["brand"] and config["app_name"] == "Другой бренд"


@pytest.mark.parametrize("methods,expected", [
    ([], set()), (["sbp"], {"sbp"}), (["mir"], {"card"}), (["mir", "sbp"], {"card", "sbp"}),
])
def test_yookassa_copy_needs_matching_current_merchant(methods, expected):
    from app.config import Settings

    def labels(**overrides):
        data = {"YOOKASSA_SHOP_ID": "shop-id", "YOOKASSA_SECRET_KEY": "test-key",
                "YOOKASSA_WEBHOOK_IP_ALLOWLIST": "127.0.0.1/32", "PAYMENTS_SANDBOX": False,
                "DEFAULT_CURRENCY": "RUB",
                "YOOKASSA_DISPLAY": {"shop_id": "shop-id", "methods": methods, "valid_until": "2099-01-01"}}
        return brand_copy.yookassa_copy(Settings(_env_file=None, **{**data, **overrides}), ["yookassa"])

    copy = labels()
    if not expected:
        assert not copy
        return
    assert set(copy) == {"all", "expires", *expected}
    assert copy["all"]["ru"] in DOC
    assert ("СБП" in copy["all"]["ru"]) == ("sbp" in methods)
    assert ("«Мир»" in copy["all"]["ru"]) == ("mir" in methods)
    assert all(set(copy[key]) == {"ru", "en", "uk"} for key in {"all", *expected})
    assert not re.search("visa|mastercard|shop-id|test-key", str(copy), re.I)
    assert not labels(YOOKASSA_SHOP_ID="changed")
    assert not labels(YOOKASSA_SECRET_KEY="")
    assert not labels(YOOKASSA_WEBHOOK_IP_ALLOWLIST="")
    assert not labels(PAYMENTS_SANDBOX=True)
    assert not labels(DEFAULT_CURRENCY="USD")
    assert not labels(YOOKASSA_DISPLAY={"shop_id": "shop-id", "methods": methods, "valid_until": "2021-01-01"})


def test_card_capability_is_not_confirmation_of_mir():
    from pydantic import ValidationError

    from app.config import Settings

    with pytest.raises(ValidationError):
        Settings(_env_file=None, YOOKASSA_DISPLAY={"shop_id": "shop", "methods": ["card"], "valid_until": "2099-01-01"})
