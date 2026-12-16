"""v28.72.0 (stage 13): every text of the Telegram bot on three languages, editable in the admin panel."""
import ast
import json
import re
from unittest.mock import AsyncMock
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app import bot, bot_texts, telegram_bot
from app.models import AppSetting
from test_subscription_commerce import database  # noqa: F401

ADMIN = SimpleNamespace(email="owner@corgi.test", role="admin")
APP = Path(__file__).resolve().parents[1] / "services" / "backend" / "app"
CYRILLIC = re.compile("[А-Яа-яЁёІіЇїЄєҐґ]")
# Texts for the owner's admin panel (not for customers) stay Russian like the rest of the panel.
ALLOWED = {"BOT_TOKEN не задан"}


def _literals(path: Path):
    tree = ast.parse(path.read_text())
    docs = {id(n.body[0].value) for n in ast.walk(tree)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)) and n.body
            and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
            yield node.lineno, node.value


@pytest.mark.parametrize("name", ["bot.py", "bot_workspace.py"])
def test_the_bot_has_no_text_outside_the_registry(name):
    stray = [(line, text[:60]) for line, text in _literals(APP / name) if CYRILLIC.search(text) and text not in ALLOWED]
    assert stray == [], f"{name}: move these texts to bot_texts.DEFAULTS (ru/en/uk): {stray}"


def test_every_text_has_three_languages_with_the_same_placeholders():
    for key, (group, ru, en, uk) in bot_texts.DEFAULTS.items():
        assert group and ru.strip() and en.strip() and uk.strip(), key
        marks = [set(bot_texts.PLACEHOLDER.findall(x)) for x in (ru, en, uk)]
        assert marks[0] == marks[1] == marks[2], f"{key}: placeholders differ between languages"
        assert not CYRILLIC.search(en), f"{key}: the English text is not English"
        for text in (ru, en, uk):
            bot_texts.check_override(key, text)  # the defaults pass the owner's own rules


def test_override_rules_and_language():
    assert bot_texts.check_override("welcome", "  Привет из <b>{name}</b>!  ") == "Привет из <b>{name}</b>!"
    for bad in ("Привет {user}", "<script>alert(1)</script>{name}", "", "x" * 3501):
        with pytest.raises(ValueError):
            bot_texts.check_override("welcome", bad)
    with pytest.raises(ValueError):
        bot_texts.check_override("no_such_text", "x")
    message = lambda code: SimpleNamespace(from_user=SimpleNamespace(language_code=code))  # noqa: E731
    assert [bot._lang(message(c)) for c in ("uk", "en-US", "de", "ru")] == ["uk", "en", "ru", "ru"]
    assert bot._tr("en", "open") == "🛒 Open shop" and bot._tr("uk", "scope") == " для вибраних тарифів"


@pytest.mark.asyncio
async def test_owner_edits_texts_and_the_bot_uses_them(database):
    db = database
    listed = await telegram_bot.get_texts(db, ADMIN)
    assert len(listed["texts"]) == len(bot_texts.DEFAULTS) and listed["languages"] == ["ru", "en", "uk"]
    welcome = next(x for x in listed["texts"] if x["key"] == "welcome")
    assert welcome["placeholders"] == ["name"] and welcome["default"]["uk"].startswith("Ласкаво") and welcome["custom"] == {}

    out = await telegram_bot.put_texts(telegram_bot.TextsIn(lang="en", texts={"welcome": "Hi from <b>{name}</b>!", "plans_empty": "Soon!"}), db, ADMIN)
    assert out["custom"] == 2
    assert bot_texts.t("en", "welcome", name="Lucy") == "Hi from <b>Lucy</b>!"
    assert bot_texts.t("ru", "welcome", name="Люси").startswith("Добро пожаловать в Люси — свободный интернет"), "other languages keep their texts"
    stored = json.loads((await db.get(AppSetting, bot_texts.SETTING)).value)
    assert stored["en"] == {"welcome": "Hi from <b>{name}</b>!", "plans_empty": "Soon!"}

    with pytest.raises(HTTPException) as err:
        await telegram_bot.put_texts(telegram_bot.TextsIn(lang="en", texts={"welcome": "Hi {user}"}), db, ADMIN)
    assert err.value.status_code == 422 and "{user}" in err.value.detail
    await telegram_bot.put_texts(telegram_bot.TextsIn(lang="en", texts={"welcome": "", "plans_empty": bot_texts.default("en", "plans_empty")}), db, ADMIN)
    assert bot_texts.t("en", "welcome", name="Lucy") == bot_texts.default("en", "welcome").format(name="Lucy"), "an empty field or the default text resets it"
    assert (await telegram_bot.get_texts(db, ADMIN))["texts"][0]["custom"] == {}


@pytest.mark.asyncio
async def test_bot_answers_in_the_customers_language(database, monkeypatch):
    """/buy for an English and a Ukrainian Telegram user — the plans list in their language."""
    sent = []

    async def section(message, kind, text, markup=None, **kw):
        sent.append(text)
    monkeypatch.setattr(bot, "send_section", section)

    async def config():
        plan = SimpleNamespace(name="Lucy Mini", price=199, duration_days=30)
        return {}, [], [], [], [], [plan]
    monkeypatch.setattr(bot, "get_bot_config", config)
    for code in ("en", "uk"):
        message = SimpleNamespace(from_user=SimpleNamespace(id=1, language_code=code), chat=SimpleNamespace(type="private"), text="/buy")
        await bot.buy(message)
    assert sent[0].startswith("🛒 <b>Plans</b>") and "30 days" in sent[0]
    assert sent[1].startswith("🛒 <b>Тарифи</b>") and "30 дн." in sent[1]


@pytest.mark.asyncio
async def test_buy_reports_maintenance_from_env_or_database(database, monkeypatch):
    from app import brand_copy

    monkeypatch.setattr(bot, "engine", database.bind)
    monkeypatch.setattr(bot.settings, "shop_maintenance_messages", {"en": "Lusi <back> & ready soon"})
    catalog = AsyncMock()
    monkeypatch.setattr(bot, "send_section", catalog)
    for env_flag, db_flag, language in [(True, "0", "en-US"), (False, "1", "uk-UA"), (False, "1", "ru")]:
        monkeypatch.setattr(bot.settings, "maintenance_mode", env_flag)
        await database.merge(AppSetting(key="maintenance_mode", value=db_flag))
        await database.commit()
        message = SimpleNamespace(chat=SimpleNamespace(type="private"),
                                  from_user=SimpleNamespace(language_code=language), answer=AsyncMock())
        await bot.buy(message)
        expected = "Lusi <back> & ready soon" if env_flag else brand_copy.MAINTENANCE[language[:2]]
        message.answer.assert_awaited_once_with(expected, parse_mode=None)
        catalog.assert_not_awaited()
    await database.merge(AppSetting(key="maintenance_mode", value="0"))
    await database.commit()
    await bot.buy(message)
    catalog.assert_awaited_once()


@pytest.mark.asyncio
async def test_buy_uses_dotenv_notice_without_loading_a_broken_catalog(tmp_path, monkeypatch):
    from app.config import Settings

    env = tmp_path / ".env"
    env.write_text(
        "MAINTENANCE_MODE=true\n"
        """SHOP_MAINTENANCE_MESSAGES='{"ru":"Люси скоро вернётся","en":"Lusi <back> & ready soon","uk":"Люсі скоро повернеться"}'\n""",
        encoding="utf-8",
    )
    for key in ("MAINTENANCE_MODE", "SHOP_MAINTENANCE_MESSAGES"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(bot, "settings", Settings(_env_file=env))
    config = AsyncMock(side_effect=ConnectionError("catalog offline"))
    monkeypatch.setattr(bot, "get_bot_config", config)
    for code, notice in [("ru", "Люси скоро вернётся"), ("en-US", "Lusi <back> & ready soon"),
                         ("uk-UA", "Люсі скоро повернеться")]:
        message = SimpleNamespace(chat=SimpleNamespace(type="private"),
                                  from_user=SimpleNamespace(language_code=code), answer=AsyncMock())
        await bot.buy(message)
        message.answer.assert_awaited_once_with(notice, parse_mode=None)
    config.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(("code", "off", "ads", "kids"), [
    ("ru", "Без фильтра", "Без рекламы", "Детский режим"),
    ("en-US", "No filter", "Ad blocking", "Kids mode"),
    ("uk-UA", "Без фільтра", "Без реклами", "Дитячий режим"),
])
async def test_filter_menu_uses_customer_language(database, monkeypatch, code, off, ads, kids):
    from app import dns_filter
    from app.models import Subscription, User

    user = await database.get(User, 1)
    user.telegram_id = 5550001
    sub = await database.get(Subscription, 1)
    config = dns_filter.FilterConfigIn(enabled=True, squads={"*": {"ads": "no-ads", "kids": "family"}})
    await dns_filter.admin_filter_config(config, database, ADMIN)
    monkeypatch.setattr(bot, "engine", database.bind)
    author = SimpleNamespace(id=user.telegram_id, language_code=code)
    for mode, title in ((None, off), ("ads", ads), ("kids", kids)):
        sub.dns_filter = mode
        await database.commit()
        message = SimpleNamespace(from_user=author, chat=SimpleNamespace(type="private"), answer=AsyncMock())
        await bot.filter_command(message)
        sent = message.answer.await_args
        assert title in sent.args[0]
        buttons = sent.kwargs["reply_markup"].inline_keyboard
        assert [(row[0].callback_data, row[0].text) for row in buttons] == [
            ("filter:off", ("✅ " if mode is None else "") + off),
            ("filter:ads", ("✅ " if mode == "ads" else "") + ads),
            ("filter:kids", ("✅ " if mode == "kids" else "") + kids),
        ]


@pytest.mark.asyncio
async def test_filter_rejects_empty_action_without_disabling_kids_mode(database, monkeypatch):
    from app import dns_filter
    from app.models import Subscription, User

    user = await database.get(User, 1)
    user.telegram_id = 5550001
    sub = await database.get(Subscription, 1)
    sub.dns_filter = "kids"
    await database.commit()
    monkeypatch.setattr(bot, "engine", database.bind)
    panel = AsyncMock()
    monkeypatch.setattr(dns_filter, "_panel", lambda: panel)
    query = SimpleNamespace(id="empty", data="filter:", answer=AsyncMock(),
                            from_user=SimpleNamespace(id=user.telegram_id, language_code="uk"))
    await bot.filter_choose(query)
    await database.refresh(sub)
    assert sub.dns_filter == "kids"
    panel.get_user.assert_not_awaited()
    query.answer.assert_awaited_once_with("Фільтр зараз недоступний.", show_alert=True)

    sub.lifecycle_status = "frozen"
    await database.commit()
    query.data, query.id = "filter:off", "inactive"
    await bot.filter_choose(query)
    query.answer.assert_awaited_with("Фільтр доступний лише за активної підписки.", show_alert=True)
    panel.get_user.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(("code", "unpaid", "duration"), [
    ("ru", "Заморозить можно только оплаченную подписку", "Срок заморозки — от 4 до 12 дней"),
    ("en-US", "Only paid subscriptions can be paused.", "Choose a pause of 4 to 12 days."),
    ("uk-UA", "Заморозити можна лише оплачену підписку.", "Виберіть тривалість заморожування від 4 до 12 днів."),
])
async def test_freeze_command_and_buttons_explain_limits_in_the_customers_language(database, monkeypatch, code, unpaid, duration):
    from app import subscription_freeze as fz
    from app.models import Subscription, User

    user = await database.get(User, 1)
    user.telegram_id = 5550001
    await fz.admin_freeze_config(fz.FreezeConfigIn(enabled=True, min_days=4, max_days=12), database, ADMIN)
    monkeypatch.setattr(bot, "engine", database.bind)
    author = SimpleNamespace(id=user.telegram_id, language_code=code)
    message = SimpleNamespace(from_user=author, chat=SimpleNamespace(type="private"), answer=AsyncMock())
    await bot.freeze_command(message)
    message.answer.assert_awaited_once_with(unpaid)

    query = SimpleNamespace(id="unpaid", data="freeze:7", answer=AsyncMock(), from_user=author)
    await bot.freeze_action(query)
    query.answer.assert_awaited_once_with(unpaid, show_alert=True)
    await fz.admin_freeze_config(fz.FreezeConfigIn(enabled=True, min_days=4, max_days=12, paid_only=False), database, ADMIN)
    query.id, query.data = "duration", "freeze:14"
    await bot.freeze_action(query)
    query.answer.assert_awaited_with(duration, show_alert=True)
    # The existing HTTP contract is independent of Telegram language and text overrides.
    with pytest.raises(HTTPException) as rejection:
        await fz.freeze_mine(fz.FreezeIn(days=14), SimpleNamespace(), database)
    assert rejection.value.status_code == 409 and rejection.value.detail == "Срок заморозки — от 4 до 12 дней"
    assert (await database.get(Subscription, 1)).lifecycle_status == "active"
