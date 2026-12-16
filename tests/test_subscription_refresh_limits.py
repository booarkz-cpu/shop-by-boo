"""A refresh consumes a user quota before the subscription lock and both panel calls."""
import asyncio
import os
from collections import OrderedDict
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import httpx
import pytest
from fastapi import HTTPException

from app import main, remnawave_shop_api as api, runtime_security
from app.models import Subscription
from test_subscription_commerce import database

PATH = "/api/me/remnawave/subscription"


@pytest.mark.asyncio
async def test_refresh_quota_is_per_account_and_expires(database, monkeypatch):
    first = await database.get(Subscription, 1)
    first.remnawave_uuid = "101"
    database.add(Subscription(user_id=2, plan_id=1, remnawave_uuid="102"))
    await database.commit()
    now = 100.0
    monkeypatch.setattr(runtime_security, "time", SimpleNamespace(monotonic=lambda: now))
    monkeypatch.setattr(runtime_security, "_LOCAL", OrderedDict())
    monkeypatch.setattr(main, "redis_client", None)
    panel = AsyncMock()
    panel.get_user.return_value = {"status": "ACTIVE"}
    panel.get_subscription.return_value = {}
    monkeypatch.setattr(api, "RemnawaveClient", lambda: panel)

    async def identify(request, db):
        if "authorization" not in request.headers:
            raise HTTPException(401)
        return SimpleNamespace(id=int(request.headers["authorization"]))

    monkeypatch.setattr(api, "_user_from_token", identify)
    monkeypatch.setitem(main.app.dependency_overrides, api.get_db, lambda: database)
    execute = AsyncMock(wraps=database.execute)
    monkeypatch.setattr(database, "execute", execute)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://localhost") as client:
        refresh = PATH + "/refresh"
        assert (await client.post(refresh)).status_code == 401
        client.headers["authorization"] = "1"
        for _ in range(10):
            assert (await client.post(refresh)).status_code == 200
        assert panel.get_user.await_count == panel.get_subscription.await_count == 10
        execute.reset_mock()
        now += 59
        denied = await client.post(refresh)
        assert denied.status_code == 429
        assert denied.headers["retry-after"] == "60"
        execute.assert_not_awaited()
        assert panel.get_user.await_count == panel.get_subscription.await_count == 10

        assert (await client.get(PATH)).status_code == 200
        assert (await client.post(refresh, headers={"authorization": "2"})).status_code == 200
        panel.get_subscription.assert_awaited_with(102)
        now += 1
        assert (await client.post(refresh)).status_code == 200
        panel.get_subscription.assert_awaited_with(101)


@pytest.mark.asyncio
async def test_concurrent_refresh_uses_shared_redis_before_lookup(monkeypatch):
    from redis.asyncio import Redis

    if not os.environ.get("REDIS_URL"):
        pytest.skip("Shared counter requires Redis")
    user_id = uuid4().int % (2**63)
    monkeypatch.setattr(api, "_user_from_token", AsyncMock(return_value=SimpleNamespace(id=user_id)))
    monkeypatch.setattr(runtime_security, "_LOCAL", OrderedDict())
    # No subscription yet. Requests within the quota reach the lookup and return 404.
    result = MagicMock()
    result.scalar_one_or_none.return_value = None
    db = SimpleNamespace(execute=AsyncMock(return_value=result))

    async def refresh():
        with pytest.raises(HTTPException) as error:
            await api.refresh_my_remnawave_subscription(None, db)
        return error.value.status_code

    key = f"sub:refresh:{user_id}"
    async with Redis.from_url(os.environ["REDIS_URL"]) as redis:
        monkeypatch.setattr(main, "redis_client", redis)
        try:
            statuses = await asyncio.gather(*(refresh() for _ in range(20)))
            assert sorted(statuses) == [404] * 10 + [429] * 10
            assert db.execute.await_count == 10
            assert 0 < await redis.ttl(key) <= 60
            # A fresh worker has no local history, but sees the same Redis counter.
            monkeypatch.setattr(runtime_security, "_LOCAL", OrderedDict())
            assert await refresh() == 429
        finally:
            await redis.delete(key)
