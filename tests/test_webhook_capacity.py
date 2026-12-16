"""Bound concurrent deliveries across providers without acknowledging an unprocessed event."""
import asyncio

import httpx
import pytest
from fastapi import HTTPException, Request

from app import main as shop


@pytest.mark.asyncio
async def test_payment_webhooks_share_capacity_before_db_and_recover(monkeypatch):
    entered = []
    full = asyncio.Event()
    release = asyncio.Event()

    async def hold_db(request: Request):
        entered.append(request.url.path)
        if len(entered) == 8:
            full.set()
        if len(entered) <= 8:
            await release.wait()
        # Stop at the real route dependency. Never contact a provider.
        raise HTTPException(409, "Reached the database dependency")

    monkeypatch.setitem(shop.app.dependency_overrides, shop.get_db, hold_db)
    transport = httpx.ASGITransport(app=shop.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://localhost", timeout=None) as client:
        pending = [asyncio.create_task(client.post("/api/webhooks/yookassa", json={"id": i})) for i in range(8)]
        try:
            await asyncio.wait_for(full.wait(), 5)
            assert (await client.get("/api/not-a-webhook")).status_code == 404
            stripe, free = await asyncio.wait_for(asyncio.gather(
                client.post("/api/payments/webhooks/stripe", json={}),
                client.get("/api/webhooks/freekassa"),
            ), 5)
            for response in (stripe, free):
                assert response.status_code == 503
                assert response.headers["retry-after"] == "1"
                assert response.headers["x-request-id"]
            assert len(entered) == 8
        finally:
            release.set()
            held = await asyncio.gather(*pending)
        assert all(response.status_code == 409 for response in held)
        assert (await client.post("/api/payments/webhooks/stripe")).status_code == 409
        assert entered[-1] == "/api/payments/webhooks/stripe"


@pytest.mark.asyncio
async def test_burst_bounds_waiters_and_returns_slots_after_cancellation():
    from starlette.responses import Response
    from app.runtime_security import WebhookCapacityMiddleware

    entered = []
    release = asyncio.Event()
    started = asyncio.Event()

    async def handler(scope, receive, send):
        entered.append(scope["path"])
        started.set()
        await release.wait()
        await Response(status_code=204)(scope, receive, send)

    app = WebhookCapacityMiddleware(handler, active=1, waiting=1, wait_seconds=30)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as client:
        active = asyncio.create_task(client.post("/api/webhooks/platega"))
        await asyncio.wait_for(started.wait(), 2)
        queued = asyncio.create_task(client.post("/api/payments/webhooks/paypal"))
        # Let the second request reach the semaphore without relying on elapsed time.
        await asyncio.sleep(0)
        try:
            overflow = await asyncio.wait_for(client.post("/api/webhooks/crypto"), 2)
            assert overflow.status_code == 503
            assert overflow.headers["cache-control"] == "no-store"
            assert entered == ["/api/webhooks/platega"]
            queued.cancel()
            with pytest.raises(asyncio.CancelledError):
                await queued
            queued = asyncio.create_task(client.get("/api/webhooks/freekassa"))
            await asyncio.sleep(0)
            assert not queued.done()
            active.cancel()
            with pytest.raises(asyncio.CancelledError):
                await active
            release.set()
            assert (await asyncio.wait_for(queued, 2)).status_code == 204
            assert entered == ["/api/webhooks/platega", "/api/webhooks/freekassa"]
        finally:
            release.set()
            await asyncio.gather(active, queued, return_exceptions=True)


@pytest.mark.asyncio
async def test_handler_timeout_is_not_an_admission_failure():
    from starlette.responses import Response
    from app.runtime_security import WebhookCapacityMiddleware

    async def handler(scope, receive, send):
        if scope["path"].endswith("/stripe"):
            raise TimeoutError("provider timed out")
        await Response(status_code=204)(scope, receive, send)

    app = WebhookCapacityMiddleware(handler, active=1, waiting=0)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://localhost") as client:
        with pytest.raises(TimeoutError, match="provider timed out"):
            await client.post("/api/payments/webhooks/stripe")
        assert (await client.post("/api/webhooks/crypto")).status_code == 204


@pytest.mark.asyncio
async def test_chunked_webhook_still_obeys_body_limit(monkeypatch):
    async def no_db():
        pytest.fail("Oversized webhook reached the database dependency")

    async def chunks():
        for _ in range(12):
            yield b"x" * (1024 * 1024)
        yield b"x"

    monkeypatch.setitem(shop.app.dependency_overrides, shop.get_db, no_db)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=shop.app), base_url="http://localhost") as client:
        response = await client.post("/api/webhooks/yookassa", content=chunks())
    assert response.status_code == 413


@pytest.mark.asyncio
async def test_default_burst_handles_eight_now_and_eight_after_release():
    from starlette.responses import Response
    from app.runtime_security import WebhookCapacityMiddleware

    release = asyncio.Event()
    entered = []

    async def handler(scope, receive, send):
        entered.append(scope["path"])
        await release.wait()
        await Response(status_code=204)(scope, receive, send)

    app = WebhookCapacityMiddleware(handler)
    paths = ("/api/webhooks/yookassa", "/api/payments/webhooks/stripe")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://localhost") as client:
        calls = [asyncio.create_task(client.post(paths[i % 2], json={"id": i})) for i in range(64)]
        # ASGITransport runs in each caller's task. No network or provider is involved.
        await asyncio.sleep(0)
        try:
            assert len(entered) == 8
            assert sum(task.done() for task in calls) == 48
        finally:
            release.set()
            responses = await asyncio.gather(*calls)
        assert sorted(r.status_code for r in responses) == [204] * 16 + [503] * 48
        assert len(entered) == 16
