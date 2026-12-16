"""Bot handlers follow Bot API rules: Web App buttons only in private chats, flood control retries."""
from types import SimpleNamespace

import httpx
import pytest

from app import bot


class Msg:
    def __init__(self, chat_type, text="/buy"):
        self.chat = SimpleNamespace(type=chat_type, id=-100)
        self.from_user = SimpleNamespace(id=5, language_code="ru", username="u")
        self.text = text
        self.sent = []

    async def answer(self, text, **kwargs):
        self.sent.append((text, kwargs))


@pytest.mark.asyncio
async def test_buy_and_promo_in_groups_send_no_web_app_button():
    for handler, text in ((bot.buy, "/buy"), (bot.promo, "/promo AUTUMN")):
        msg = Msg("supergroup", text)
        await handler(msg)
        assert msg.sent and "reply_markup" not in msg.sent[0][1]


@pytest.mark.asyncio
async def test_promo_rejects_malformed_codes():
    msg = Msg("private", "/promo " + "x" * 200)
    await bot.promo(msg)
    assert "reply_markup" not in msg.sent[0][1]
    msg = Msg("private", "/promo autumn-20")
    await bot.promo(msg)
    markup = msg.sent[0][1]["reply_markup"]
    assert markup.inline_keyboard[0][0].web_app.url.endswith("?promo=AUTUMN-20")


@pytest.mark.asyncio
@pytest.mark.parametrize(("retry_after", "expected"), [(2, 2), (90, 90), ("NaN", 1), ("invalid", 1)])
@pytest.mark.parametrize("final_status", [200, 429])
async def test_flood_control_waits_retry_after_and_retries(monkeypatch, retry_after, expected, final_status):
    replies = [httpx.Response(429, json={"ok": False, "parameters": {"retry_after": 1}}),
               httpx.Response(429, json={"ok": False, "parameters": {"retry_after": retry_after}}),
               httpx.Response(final_status, json={"ok": final_status == 200})]
    waits = []

    async def sleep(seconds):
        waits.append(seconds)
    monkeypatch.setattr(bot.asyncio, "sleep", sleep)
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request: replies.pop(0))) as client:
        response = await bot._telegram_post(client, "sendMessage", {"chat_id": 1, "text": "x"})
    assert response.status_code == final_status and waits == [1, expected]
    assert not replies


@pytest.mark.asyncio
async def test_polling_rate_limit_keeps_the_cursor_and_does_not_retry_other_methods(monkeypatch):
    from unittest.mock import AsyncMock

    from aiogram.exceptions import TelegramRetryAfter
    from aiogram.methods import GetMe, GetUpdates
    from aiogram.types import Update

    from app import bot_polling

    pause = AsyncMock()
    monkeypatch.setattr(bot_polling, "sleep", pause)
    middleware = bot_polling.PollingUpdates()
    request = GetUpdates(timeout=10)
    calls = []

    async def transport(client, method):
        if isinstance(method, GetUpdates):
            calls.append(method.offset)
            if len(calls) == 1:
                return [Update(update_id=57)]
            if len(calls) == 3:
                return [Update(update_id=57), Update(update_id=58)]
        raise TelegramRetryAfter(method, "Too Many Requests", retry_after=17)

    assert [item.update_id for item in await middleware(transport, None, request)] == [57]
    with pytest.raises(TelegramRetryAfter):
        await middleware(transport, None, request)
    pause.assert_awaited_once_with(17)
    assert [item.update_id for item in await middleware(transport, None, request)] == [58]
    assert calls == [None, 58, 58]
    with pytest.raises(TelegramRetryAfter):
        await middleware(transport, None, GetMe())
    pause.assert_awaited_once()


@pytest.mark.asyncio
async def test_polling_allows_numbering_restart_after_idle_and_isolates_sessions(monkeypatch):
    from aiogram.methods import GetUpdates
    from aiogram.types import Update

    from app import bot_polling

    now = 0
    monkeypatch.setattr(bot_polling, "monotonic", lambda: now)
    offsets = []
    batches = iter([[900], [900], [900], [], [900, 10, 10]])

    async def transport(client, method):
        offsets.append(method.offset)
        return [Update(update_id=i) for i in next(batches)]

    first = bot_polling.PollingUpdates()
    second = bot_polling.PollingUpdates()
    query = GetUpdates()
    assert len(await first(transport, None, query)) == 1
    assert await first(transport, None, query) == []
    assert len(await second(transport, None, GetUpdates())) == 1
    now = 23 * 3600
    assert await first(transport, None, query) == []
    now = 7 * 86400
    assert [u.update_id for u in await first(transport, None, query)] == [10, 900]
    assert offsets == [None, 901, None, 901, None]


@pytest.mark.asyncio
async def test_polling_replay_window_is_bounded():
    from aiogram.methods import GetUpdates
    from aiogram.types import Update

    from app.bot_polling import PollingUpdates

    middleware = PollingUpdates()
    middleware.MAX_RECENT = 3
    batches = iter([[2, 3, 4], [1, 2], [1, 3, 4], [2]])

    async def transport(client, method):
        return [Update(update_id=i) for i in next(batches)]

    query = GetUpdates()
    assert len(await middleware(transport, None, query)) == 3
    assert len(await middleware(transport, None, query)) == 1
    assert await middleware(transport, None, query) == []
    assert [u.update_id for u in await middleware(transport, None, query)] == [2]


def test_no_telegram_webhook_receiver_for_the_polling_bot():
    from app.admin_center import _walk
    from app.main import app
    from app.telegram_bot import delete_webhook

    routes = [(path, route.endpoint) for route, path in _walk(app.routes)
              if "telegram" in path and "webhook" in path]
    assert routes == [("/api/admin/telegram/webhook/delete", delete_webhook)]


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [TimeoutError, RuntimeError])
async def test_polling_never_starts_if_webhook_removal_fails(monkeypatch, failure):
    from unittest.mock import AsyncMock

    from aiogram import Bot
    from aiogram.methods import DeleteWebhook, GetMe
    from aiogram.types import User

    token = "123456789:" + "A" * 35
    client = Bot(token)
    calls = []

    async def transport(bot, method, timeout=None):
        calls.append(type(method))
        if isinstance(method, GetMe):
            return User(id=bot.id, first_name="Test", is_bot=True)
        if isinstance(method, DeleteWebhook):
            if failure is TimeoutError:
                raise TimeoutError("webhook removal timed out")
            return False
        raise AssertionError(type(method))

    monkeypatch.setattr(bot, "_report", AsyncMock())
    monkeypatch.setattr(client.session, "make_request", transport)
    with pytest.raises(failure, match="webhook removal"):
        await bot.run_with_token(token, bot_factory=lambda _: client)
    assert calls == [GetMe, DeleteWebhook]
    bot._report.assert_not_awaited()
