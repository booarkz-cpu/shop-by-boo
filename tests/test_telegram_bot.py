"""v28.71.0 (stage 13): the Telegram bot management — token without restart, the connection state, the admin section.

Telegram itself is replaced by a fake: the live check against the real Bot API runs in CI with the test bot's token
(tests/live/test_telegram_live.py, BLOCKED_SECRETS without it)."""
import asyncio
import json
from datetime import datetime, timedelta
from types import SimpleNamespace

import httpx
import pytest
import pytest_asyncio
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import bot, error_log, runtime_settings, system_status, telegram_bot
from app.config import settings
from app.models import AuditLog, Broadcast, SystemErrorLog, TelegramBotState, User
from test_subscription_commerce import commerce_engine, database  # noqa: F401

ADMIN = SimpleNamespace(email="owner@corgi.test", role="admin")
TOKEN_A = "123456789:" + "A" * 35
TOKEN_B = "987654321:" + "B" * 35


@pytest.fixture
def telegram(monkeypatch):
    calls = []

    async def call(method, payload=None, token=None, timeout=15):
        calls.append((method, payload or {}))
        if (token or settings.bot_token) == "123:BAD":
            raise telegram_bot.TelegramError("Unauthorized")
        if method == "getMe":
            return {"id": 123456789, "username": "corgi_lucy_bot", "first_name": "Корги Люси", "can_join_groups": True}
        if method == "getWebhookInfo":
            return {"url": "https://old.example.com/hook", "pending_update_count": 3, "last_error_message": None}
        if method == "sendMessage":
            return {"message_id": 42}
        return True
    monkeypatch.setattr(telegram_bot, "call", call)
    monkeypatch.setattr(settings, "bot_token", TOKEN_A)
    monkeypatch.setattr(settings, "bot_username", "corgi_lucy_bot")
    return calls


def test_token_is_a_runtime_secret_with_a_shape():
    definition = next(d for d in runtime_settings.DEFINITIONS if d.key == "bot_token")
    assert definition.secret and definition.group == "telegram"
    assert runtime_settings._parse_value(definition, " " + TOKEN_A + "\n") == TOKEN_A
    with pytest.raises(HTTPException):
        runtime_settings._parse_value(definition, "not-a-token")
    assert runtime_settings._parse_value(definition, "") == ""
    assert telegram_bot.fingerprint(TOKEN_A) != telegram_bot.fingerprint(TOKEN_B) and len(telegram_bot.fingerprint(TOKEN_A)) == 12


@pytest.mark.asyncio
async def test_status_check_and_commands(database, telegram):
    db = database
    db.add(User(id=50, telegram_id=777, referral_code="TG50"))
    await db.commit()
    out = await telegram_bot.status(db, ADMIN)
    assert out["token_set"] and out["state"] == "unknown" and out["check"]["status"] == "warn"
    assert TOKEN_A not in json.dumps(out) and out["token_fingerprint_settings"] == telegram_bot.fingerprint(TOKEN_A)
    assert out["stats"]["telegram_users"] == 1

    await telegram_bot.report(db, state="running", username="corgi_lucy_bot", last_ok_at=datetime.utcnow(), updates=5)
    out = await telegram_bot.status(db, ADMIN)
    assert out["connected"] and out["check"]["status"] == "ok" and out["updates_total"] == 5

    live = await telegram_bot.check(db, ADMIN)
    assert live["mode"] == "webhook" and live["pending_updates"] == 3 and not live["username_mismatch"]
    await telegram_bot.delete_webhook(db, ADMIN)
    assert ("deleteWebhook", {"drop_pending_updates": False}) in telegram

    got = await telegram_bot.get_commands(db, ADMIN)
    assert not got["custom"] and [c["command"] for c in got["commands"]["ru"]][:3] == ["start", "buy", "subscription"]
    payload = telegram_bot.CommandsIn(ru=[{"command": "/Start", "description": "Меню"}, {"command": "buy", "description": "Тарифы"}],
                                      en=[{"command": "start", "description": "Menu"}], uk=[])
    saved = await telegram_bot.put_commands(payload, db, ADMIN)
    assert saved["commands"]["ru"][0]["command"] == "start"
    sent = [(m, p) for m, p in telegram if m in ("setMyCommands", "deleteMyCommands")]
    assert sent == [("setMyCommands", {"commands": saved["commands"]["ru"]}),
                    ("setMyCommands", {"commands": saved["commands"]["en"], "language_code": "en"}),
                    ("deleteMyCommands", {"language_code": "uk"})]
    assert (await telegram_bot.get_commands(db, ADMIN))["custom"]
    with pytest.raises(ValidationError):
        telegram_bot.CommandsIn(ru=[{"command": "старт", "description": "x"}])
    with pytest.raises(HTTPException):
        await telegram_bot.put_commands(telegram_bot.CommandsIn(ru=[{"command": "a", "description": "x"}, {"command": "a", "description": "y"}]), db, ADMIN)

    with pytest.raises(HTTPException) as err:  # nobody to write to
        await telegram_bot.test_message(telegram_bot.TestMessageIn(), db, ADMIN)
    assert err.value.status_code == 422
    out = await telegram_bot.test_message(telegram_bot.TestMessageIn(chat_id=777, text="Гав"), db, ADMIN)
    assert out["message_id"] == 42 and ("sendMessage", {"chat_id": 777, "text": "Гав"}) in telegram
    actions = (await db.execute(select(AuditLog.action))).scalars().all()
    assert {"telegram.commands.updated", "telegram.test_message", "telegram.webhook.deleted"} <= set(actions)

    db.add_all([SystemErrorLog(fingerprint="a" * 64, level="ERROR", logger="remnawave.broadcast", message="bot session failed", process="bot"),
                SystemErrorLog(fingerprint="b" * 64, level="ERROR", logger="api", message="api failure", process="api")])
    await db.commit()
    assert [e["message"] for e in (await telegram_bot.errors(db, ADMIN))["errors"]] == ["bot session failed"]

    settings.bot_token = "123:BAD"
    with pytest.raises(HTTPException) as err:
        await telegram_bot.check(db, ADMIN)
    assert err.value.status_code == 502 and "Unauthorized" in err.value.detail


class FakeBot:
    """aiogram's Bot as far as the supervisor uses it."""
    made = []

    def __init__(self, token):
        self.token = token
        FakeBot.made.append(token)
        self.session = SimpleNamespace(close=self._close)
        self.closed = False

    async def _close(self):
        self.closed = True

    async def get_me(self):
        if self.token.startswith("111"):
            raise RuntimeError(f"Unauthorized for token {self.token}")
        return SimpleNamespace(id=int(self.token.split(":")[0]), username=f"bot{self.token[:3]}", first_name="Люси")

    async def delete_webhook(self, drop_pending_updates=False):
        return True


@pytest.mark.asyncio
async def test_supervisor_reconnects_on_a_new_token(database, monkeypatch):
    db = database
    monkeypatch.setattr(bot, "engine", db.bind)
    monkeypatch.setattr(bot, "TOKEN_CHECK", 0.01)
    monkeypatch.setattr(bot, "POLL_CHECK", 0.02)

    report = telegram_bot.report
    running_committed = asyncio.Event()
    idle_committed = asyncio.Event()

    async def report_with_delayed_commits(db, **fields):
        new_token_running = (fields.get("state") == "running"
                             and fields.get("token_fingerprint") == telegram_bot.fingerprint(TOKEN_B))
        # A constructed bot is not yet a committed running state; neither
        # running nor idle may depend on the old fixed readiness sleeps.
        if new_token_running:
            await asyncio.sleep(0.5)
        if fields.get("state") == "idle":
            await asyncio.sleep(0.2)
        await report(db, **fields)
        if new_token_running:
            running_committed.set()
        if fields.get("state") == "idle":
            idle_committed.set()

    monkeypatch.setattr(telegram_bot, "report", report_with_delayed_commits)

    async def no_broadcasts(_bot):
        await asyncio.sleep(3600)
    monkeypatch.setattr(bot, "broadcast_worker", no_broadcasts)
    FakeBot.made = []
    monkeypatch.setattr(settings, "bot_token", TOKEN_A)

    async def rotate():
        await asyncio.sleep(0.1)
        settings.bot_token = TOKEN_B  # the owner saves a new token in the runtime settings
    rotation = asyncio.create_task(rotate())
    task = asyncio.create_task(bot.supervise(bot_factory=FakeBot, poll=False, sessions=3))
    try:
        await rotation
        await asyncio.wait_for(running_committed.wait(), timeout=5)
        assert FakeBot.made == [TOKEN_A, TOKEN_B], "the bot reconnected with the new token without a restart"
        db.expire_all()
        row = await db.get(TelegramBotState, 1)
        assert row.state == "running" and row.username == "bot987" and row.token_fingerprint == telegram_bot.fingerprint(TOKEN_B)
        assert row.last_ok_at and TOKEN_B not in json.dumps(telegram_bot.state_view(row))
        settings.bot_token = ""  # ends the second session; with no token the supervisor waits
        await asyncio.wait_for(idle_committed.wait(), timeout=5)
    finally:
        rotation.cancel()
        task.cancel()
        await asyncio.gather(rotation, task, return_exceptions=True)
    db.expire_all()
    assert (await db.get(TelegramBotState, 1)).state == "idle"

    # A refused token: the error is recorded with the token masked, and the bot retries.
    bad = "111111111:" + "C" * 35
    settings.bot_token = bad
    task = asyncio.create_task(bot.supervise(bot_factory=FakeBot, poll=False, sessions=1))
    try:
        for _ in range(100):
            db.expire_all()
            row = await db.get(TelegramBotState, 1)
            if row.state == "error":
                break
            await asyncio.sleep(0.02)
        settings.bot_token = ""
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    assert row.state == "error" and "Unauthorized" in row.last_error and bad not in row.last_error and "***" in row.last_error


def test_system_status_reads_the_bot_state(monkeypatch):
    monkeypatch.setattr(settings, "bot_token", TOKEN_A)
    stale = SimpleNamespace(state="running", last_ok_at=datetime.utcnow() - timedelta(minutes=10), bot_id=1, username="b", first_name="",
                            token_fingerprint="", started_at=None, last_update_at=None, updates_total=0, last_error=None,
                            last_error_at=None, commands_applied_at=None)
    assert system_status.telegram_check(telegram_bot.state_view(stale))["status"] == "error"
    stale.last_ok_at = datetime.utcnow()
    assert system_status.telegram_check(telegram_bot.state_view(stale))["status"] == "ok"
    assert error_log.install  # the bot process installs the error log handler (bot.main)

@pytest.mark.asyncio
async def test_worker_completes_queued_broadcasts_before_sleeping(database, monkeypatch):
    # The fixture has no Telegram recipients. Exercise the real polling loop without sending messages.
    first, second = Broadcast(text="one"), Broadcast(text="two")
    database.add_all([first, second])
    await database.commit()
    monkeypatch.setattr(bot, "engine", database.bind)

    async def end_poll(delay):
        assert delay == 2, "worker took the error path instead of reaching an empty queue"
        raise asyncio.CancelledError

    with monkeypatch.context() as patch:
        patch.setattr(bot, "asyncio", SimpleNamespace(sleep=end_poll))
        with pytest.raises(asyncio.CancelledError):
            await bot.broadcast_worker(None)
    await database.refresh(first)
    await database.refresh(second)
    assert first.status == second.status == "completed"


@pytest.mark.asyncio
async def test_worker_continues_after_delivery_timeout(database, monkeypatch, caplog):
    item = Broadcast(text="news")
    database.add(item)
    for user_id in (1, 2):
        user = await database.get(User, user_id)
        user.telegram_id = 1000 + user_id
    await database.commit()
    monkeypatch.setattr(bot, "engine", database.bind)
    monkeypatch.setattr(settings, "bot_token", TOKEN_A)
    deliveries = []

    def deliver(request):
        chat_id = json.loads(request.content)["chat_id"]
        deliveries.append(chat_id)
        if chat_id == 1001:
            raise httpx.ReadTimeout(f"timed out calling {request.url}", request=request)
        return httpx.Response(200, json={"ok": True})

    client = httpx.AsyncClient(transport=httpx.MockTransport(deliver))
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: client)

    async def end_on_empty_queue(delay):
        if delay == 2:
            raise asyncio.CancelledError
        assert delay == 0.04

    monkeypatch.setattr(bot, "asyncio", SimpleNamespace(sleep=end_on_empty_queue))
    with pytest.raises(asyncio.CancelledError):
        await bot.broadcast_worker(None)
    await database.refresh(item)
    assert deliveries == [1001, 1002]
    assert (item.status, item.sent_count, item.failed_count) == ("completed", 1, 1)
    assert "ReadTimeout" in caplog.text
    assert TOKEN_A not in caplog.text


@pytest.mark.asyncio
async def test_postgres_workers_skip_an_uncommitted_claim(database):
    if database.bind.dialect.name != "postgresql":
        pytest.skip("row-level skip-locked behavior requires PostgreSQL")
    first, second = Broadcast(text="first"), Broadcast(text="second")
    database.add_all([first, second])
    await database.commit()
    first_id, second_id = first.id, second.id
    async with AsyncSession(database.bind) as peer:
        assert await bot.claim_broadcast(database) == first_id
        assert await asyncio.wait_for(bot.claim_broadcast(peer), timeout=3) == second_id
        await peer.commit()
        await database.rollback()
        # The rolled-back first claim is available again. The committed second claim is not.
        assert await bot.claim_broadcast(peer) == first_id
        assert await bot.claim_broadcast(peer) is None


@pytest_asyncio.fixture(params=["sqlite", "postgres"])
async def polling_engine(request, tmp_path):
    async with commerce_engine(request.param, sqlite_path=tmp_path / "telegram-polling.sqlite3") as engine:
        yield engine


@pytest.mark.asyncio
async def test_polling_replays_and_timeout_over_http(polling_engine, monkeypatch):
    """Use the production dispatcher, /start handler and state row with a loopback Bot API."""
    from aiogram import Bot
    from aiogram.client.session.aiohttp import AiohttpSession
    from aiogram.client.telegram import TelegramAPIServer
    from aiogram.methods import GetUpdates
    from aiogram.types import BotFullInfo
    from aiohttp import web
    from aiohttp.test_utils import TestServer

    offsets, replies, deleted = [], [], []
    release = asyncio.Event()
    batches = {1: [103, 101, 103], 4: [101, 102], 5: [104, 103]}

    def message(chat_id):
        return {"message_id": 1, "date": 1700000000, "chat": {"id": chat_id, "type": "group"},
                "from": {"id": 7, "first_name": "Test", "is_bot": False}, "text": "/start"}

    async def api(request):
        method = request.match_info["method"]
        data = await request.post()
        if method == "getMe":
            result = {name: False for name, field in BotFullInfo.model_fields.items() if field.annotation is bool}
            result.update(id=123456789, first_name="Test", is_bot=True, username="test_bot")
        elif method == "deleteWebhook":
            deleted.append(data["drop_pending_updates"])
            result = True
        elif method == "sendMessage":
            replies.append(int(data["chat_id"]))
            result = message(replies[-1])
        elif method == "getUpdates":
            assert deleted == ["false"]
            offsets.append(data.get("offset"))
            index = len(offsets)
            if index == 3:
                return web.json_response({"ok": False, "error_code": 429, "description": "Too Many Requests",
                                          "parameters": {"retry_after": 1}}, status=429)
            if index not in batches:
                await release.wait()  # second request times out, last request ends at shutdown
            result = [{"update_id": i, "message": message(-i)} for i in batches.get(index, [])]
        else:
            raise AssertionError(method)
        return web.json_response({"ok": True, "result": result})

    class LocalSession(AiohttpSession):
        async def make_request(self, bot, method, timeout=None):
            if isinstance(method, GetUpdates) and len(offsets) == 1:
                timeout = 0.5
            return await super().make_request(bot, method, timeout)

    monkeypatch.setattr(bot, "engine", polling_engine)
    monkeypatch.setattr(bot, "TOKEN_CHECK", 0.05)
    monkeypatch.setattr(settings, "bot_token", TOKEN_A)
    monkeypatch.setattr(settings, "redis_url", "")
    app = web.Application()
    app.router.add_post("/bot" + TOKEN_A + "/{method}", api)
    async with TestServer(app) as server:
        session = LocalSession(api=TelegramAPIServer.from_base(str(server.make_url("/")).rstrip("/")))
        task = asyncio.create_task(bot.run_with_token(TOKEN_A, bot_factory=lambda token: Bot(token, session=session)))
        try:
            async with asyncio.timeout(20):
                while len(offsets) < 6 or len(replies) < 4:
                    if task.done():
                        pytest.fail(f"Polling stopped early: {task.result()}")
                    await asyncio.sleep(0.01)
                settings.bot_token = ""
                assert await task == "changed"
        finally:
            release.set()
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    assert offsets == [None, "104", "104", "104", "104", "105"]
    assert sorted(replies) == [-104, -103, -102, -101]
    # Cancelling the polling session can invalidate a connection. Confirm the
    # saved update count survives reopening the database.
    await polling_engine.dispose()
    async with AsyncSession(polling_engine) as db:
        assert (await db.get(TelegramBotState, 1)).updates_total == 4
