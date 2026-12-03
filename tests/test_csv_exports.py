"""Spreadsheet-facing exports preserve CSV structure and neutralize formula-like text."""
import csv
import hashlib
import io
import os
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest
import pytest_asyncio
import httpx
from fastapi import FastAPI
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app import config, gift_batches, promo_generator, webhook_tee
from app.config import settings
from app.csv_export import spreadsheet_cell
from app.db import get_db
from app.models import AdminSession, AdminUser, Base, GiftCode, PanelUserChange, PromoCode
from app.security import issue_token

ADMIN = SimpleNamespace(email="csv-review@example.test")


@pytest_asyncio.fixture(params=["sqlite", "postgres"])
async def csv_database(request):
    root = None
    schema = None
    if request.param == "postgres":
        url = os.environ.get("AUDIT_TEST_DATABASE_URL")
        if not url:
            pytest.skip("PostgreSQL CSV export checks require AUDIT_TEST_DATABASE_URL")
        schema = "csv_export_test_" + uuid.uuid4().hex
        root = create_async_engine(url)
        async with root.begin() as conn:
            await conn.execute(text(f"CREATE SCHEMA {schema}"))
        engine = create_async_engine(url, connect_args={"server_settings": {"search_path": schema}})
    else:
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(lambda sync: Base.metadata.create_all(sync, tables=[
                PromoCode.__table__, PanelUserChange.__table__, GiftCode.__table__, AdminUser.__table__, AdminSession.__table__,
            ]))
        async with AsyncSession(engine, expire_on_commit=False) as session:
            yield session
    finally:
        await engine.dispose()
        if root is not None:
            async with root.begin() as conn:
                await conn.execute(text(f"DROP SCHEMA {schema} CASCADE"))
            await root.dispose()


@pytest_asyncio.fixture
async def csv_http(csv_database):
    db = csv_database
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    tokens = {}
    for role in ("viewer", "no-export-permission"):
        admin = AdminUser(email=f"{role}@example.test", password_hash="unused-for-bearer-test", role=role)
        db.add(admin)
        await db.flush()
        jti = "csv-regression-" + role
        db.add(AdminSession(admin_id=admin.id, jti_hash=hashlib.sha256(jti.encode()).hexdigest(),
                            expires_at=now + timedelta(minutes=10)))
        tokens[role] = issue_token(admin, mfa_verified=False, jti=jti)
    await db.commit()

    async def session():
        yield db

    app = FastAPI()
    app.include_router(promo_generator.router)
    app.include_router(webhook_tee.router)
    app.include_router(gift_batches.router)
    # Only the database is isolated; token, session, MFA and permission checks are real.
    app.dependency_overrides[get_db] = session
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://csv.test") as client:
        yield SimpleNamespace(db=db, client=client, tokens=tokens)


def rows(response):
    return list(csv.reader(io.StringIO(response.body.decode("utf-8"), newline="")))


@pytest.mark.parametrize("value", [
    "=1+1", "+1+1", "-1+1", "@SUM(1,1)", "＝1+1", "＋1+1", "－1+1", "＠SUM(1,1)",
    " =1+1", "\u00a0+1+1", "\ufeff=1+1", " \0\ufeff\t=1+1", "\x1b=1+1", "\t=1+1", "\r=1+1", "\n=1+1", "\0=1+1",
    "\tplain", "\rplain", "\nplain", "\0plain",
])
def test_formula_like_text_is_prefixed_inside_one_quoted_cell(value):
    out = io.StringIO(newline="")
    csv.writer(out, quoting=csv.QUOTE_ALL).writerow([spreadsheet_cell(value), "next column"])
    assert out.getvalue().startswith('"\t')
    assert list(csv.reader(io.StringIO(out.getvalue(), newline=""))) == [["\t" + value, "next column"]]


@pytest.mark.parametrize("value", [None, "", 0, -12, Decimal("-12.50"), True, "ordinary", "  ordinary", "Корги Люси", "123", "SAFE-OK", 'text, "quoted"\n=1+1'])
def test_ordinary_cells_and_typed_numbers_keep_their_values(value):
    assert spreadsheet_cell(value) == value


@pytest.mark.asyncio
async def test_promo_export_neutralizes_text_and_preserves_filters(csv_database):
    db = csv_database
    end = datetime(2030, 1, 2, 3, 4, 5)
    db.add_all([
        PromoCode(code="=1+1", kind="fixed", value=Decimal("12.50"), used_count=2, usage_limit=7, ends_at=end, enabled=True),
        PromoCode(code="SAFE-OK", kind="percent", value=Decimal("25.00"), used_count=0, enabled=False),
    ])
    await db.commit()
    response = await promo_generator.export_promo_codes("", db, ADMIN)
    header = ["code", "kind", "value", "used", "limit", "ends_at", "enabled"]
    assert rows(response) == [
        header,
        ["\t=1+1", "fixed", "12.50", "2", "7", "2030-01-02T03:04:05", "1"],
        ["SAFE-OK", "percent", "25.00", "0", "", "", "0"],
    ]
    assert b'"\t=1+1"' in response.body
    assert response.headers["content-disposition"] == 'attachment; filename="promo-codes.csv"'
    assert response.headers["cache-control"] == "private, no-store"
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert rows(await promo_generator.export_promo_codes("safe", db, ADMIN)) == [header, rows(response)[2]]
    assert rows(await promo_generator.export_promo_codes("missing", db, ADMIN)) == [header]
    assert (await db.scalar(select(PromoCode).where(PromoCode.code == "=1+1"))).code == "=1+1"


@pytest.mark.asyncio
async def test_panel_export_neutralizes_text_and_preserves_anonymization(csv_database):
    db = csv_database
    recent = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=1)
    quoted = 'Корги, "Люси"\nновая строка'
    db.add_all([
        PanelUserChange(created_at=recent, panel_user="=1+1", event="user.updated", source="external",
                        changed={"description": ["+1+1", quoted], "tag": ["＠SUM(1,1)", 12]}),
        PanelUserChange(created_at=recent - timedelta(days=100), panel_user="old-user", event="user.updated", source="external", changed={}),
    ])
    await db.commit()
    response = await webhook_tee.changes_csv(False, 30, db, ADMIN)
    exported = rows(response)
    assert exported == [
        ["time", "user", "event", "source", "field", "before", "after"],
        [recent.isoformat(timespec="seconds"), "\t=1+1", "user.updated", "external", "description", "\t+1+1", quoted],
        [recent.isoformat(timespec="seconds"), "\t=1+1", "user.updated", "external", "tag", "\t＠SUM(1,1)", "12"],
    ]
    assert b'"\t=1+1"' in response.body
    assert response.headers["content-disposition"] == "attachment; filename=panel-changes.csv"
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    anonymous = rows(await webhook_tee.changes_csv(True, 30, db, ADMIN))
    assert anonymous[1][1] == anonymous[2][1]
    assert all(anonymous[1][i].startswith("id") for i in [1, 5, 6])
    assert anonymous[2][5:] == ["\t＠SUM(1,1)", "12"]
    assert rows(await webhook_tee.changes_csv(False, 1000, db, ADMIN)) == exported
    assert (await db.scalar(select(PanelUserChange).where(PanelUserChange.panel_user == "=1+1"))).changed["description"] == ["+1+1", quoted]


@pytest.mark.asyncio
@pytest.mark.parametrize("path", [
    "/api/admin/promo-codes/export.csv",
    "/api/admin/panel-changes.csv",
    "/api/admin/gift-batches/TEST.csv",
])
async def test_csv_http_downloads_require_registered_permitted_admin(csv_http, path):
    client, tokens = csv_http.client, csv_http.tokens
    if "gift-batches" in path:
        csv_http.db.add(GiftCode(code="GIFT_TEST_SAFE2345", plan_id=1, duration_days=30, used_count=0, enabled=True))
        await csv_http.db.commit()
    assert (await client.get(path)).status_code == 401
    assert (await client.get(path, headers={"Authorization": "Bearer invalid"})).status_code == 401
    assert (await client.get(path, headers={"Authorization": "Bearer " + tokens["no-export-permission"]})).status_code == 403
    response = await client.get(path, headers={"Authorization": "Bearer " + tokens["viewer"]})
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert response.headers["content-disposition"].startswith("attachment;")
    assert len(list(csv.reader(io.StringIO(response.text)))) == (2 if "gift-batches" in path else 1)


@pytest.mark.asyncio
@pytest.mark.parametrize("cabinet_url,mini_app_url,bot_username,export_base", [
    pytest.param("=1+1", "https://mini.example.test", "lusi_csv_bot", "\t=1+1", id="env-formula"),
    pytest.param("-1", "https://mini.example.test", "lusi_csv_bot", "\t-1", id="env-minus"),
    pytest.param("\ufeff=1+1", "https://mini.example.test", "lusi_csv_bot", "\t\ufeff=1+1", id="env-bom"),
    pytest.param("＝1+1", "https://mini.example.test", "lusi_csv_bot", "\t＝1+1", id="env-fullwidth"),
    pytest.param(' \t=HYPERLINK("https://example.test","Люси, дом")', "", "lusi_csv_bot",
                 '\t \t=HYPERLINK("https://example.test","Люси, дом")', id="env-quotes-controls-utf8"),
    pytest.param("https://cabinet.example.test/ru/", "\ufeff=unused", "lusi_csv_bot",
                 "https://cabinet.example.test/ru", id="https-cabinet-precedence"),
    pytest.param("", "https://mini.example.test/app///", "", "https://mini.example.test/app", id="https-miniapp-fallback"),
    pytest.param("", "\ufeff=1+1", "", "\t\ufeff=1+1", id="env-miniapp-bom-fallback"),
    pytest.param("", "", "", "", id="empty-url-fallback"),
])
async def test_gift_csv_guards_env_links_and_preserves_rows(csv_http, monkeypatch, cabinet_url, mini_app_url, bot_username, export_base):
    # Settings accepts these environment strings before runtime URL validation.
    # Exercise that input path; no claim that the resulting link executes in a spreadsheet.
    monkeypatch.setenv("CABINET_URL", cabinet_url)
    monkeypatch.setenv("MINI_APP_URL", mini_app_url)
    monkeypatch.setenv("BOT_USERNAME", bot_username)
    settings = config.Settings(_env_file=None)
    assert (settings.cabinet_url, settings.mini_app_url, settings.bot_username) == (cabinet_url, mini_app_url, bot_username)
    monkeypatch.setattr(config, "settings", settings)

    db = csv_http.db
    codes = ["GIFT_REVIEW_A23456789B", "GIFT_REVIEW_C23456789D"]
    db.add_all([
        GiftCode(code=codes[0], plan_id=1, duration_days=30, used_count=2, expires_at=datetime(2030, 1, 2, 3, 4, 5)),
        GiftCode(code=codes[1], plan_id=1, duration_days=None, used_count=0, enabled=False),
        GiftCode(code="GIFT_OTHER_E23456789F", plan_id=1),
        GiftCode(code="GIFT_REVIEWX_G23456789H", plan_id=1),
        GiftCode(code="GIFTxREVIEWxJ23456789K", plan_id=1),
    ])
    await db.commit()
    snapshot = (await db.execute(select(GiftCode.__table__).order_by(GiftCode.id))).all()
    response = await csv_http.client.get('/api/admin/gift-batches/REVIEW.csv',
                                        headers={"Authorization": "Bearer " + csv_http.tokens["viewer"]})
    assert response.status_code == 200
    exported = list(csv.reader(io.StringIO(response.text, newline="")))
    expected = [["code", "days", "used", "expires_at", "bot_link", "cabinet_link"]]
    for code, days, used, expires in [(codes[0], "30", "2", "2030-01-02T03:04:05"), (codes[1], "", "0", "")]:
        bot_link = f"https://t.me/{bot_username}?start={code}" if bot_username else ""
        expected.append([code, days, used, expires, bot_link, f"{export_base}/?gift={code}"])
    assert exported == expected
    assert response.headers["content-disposition"] == 'attachment; filename="gifts-REVIEW.csv"'
    assert response.headers["cache-control"] == "private, no-store"
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    # Unquoted numeric fields become floats (and unquoted headings fail): all six
    # fields must instead round-trip as quoted text with CSV-aware consumers.
    assert list(csv.reader(io.StringIO(response.text, newline=""), quoting=csv.QUOTE_NONNUMERIC)) == expected
    assert (await db.execute(select(GiftCode.__table__).order_by(GiftCode.id))).all() == snapshot
    assert (settings.cabinet_url, settings.mini_app_url, settings.bot_username) == (cabinet_url, mini_app_url, bot_username)


@pytest.mark.asyncio
async def test_gift_csv_requires_permission_and_valid_existing_tag(csv_http):
    db, client, tokens = csv_http.db, csv_http.client, csv_http.tokens
    code = "GIFT_PRIVATE_A23456789B"
    db.add(GiftCode(code=code, plan_id=1, duration_days=30))
    await db.commit()
    snapshot = (await db.execute(select(GiftCode.__table__))).all()
    path = '/api/admin/gift-batches/PRIVATE.csv'
    for authorization, status in [(None, 401), ("Bearer invalid", 401), ("Bearer " + tokens["no-export-permission"], 403)]:
        response = await client.get(path, headers={"Authorization": authorization} if authorization else {})
        assert response.status_code == status
        assert code not in response.text
    permitted = {"Authorization": "Bearer " + tokens["viewer"]}
    response = await client.get(path, headers=permitted)
    assert response.status_code == 200
    assert list(csv.reader(io.StringIO(response.text)))[1][0] == code
    for tag, status in [("BAD_TAG", 400), ("BAD-TAG", 400), ("MISSING", 404)]:
        response = await client.get(f'/api/admin/gift-batches/{tag}.csv', headers=permitted)
        assert response.status_code == status
        assert code not in response.text
    # Authorization legitimately records session activity; gift records stay intact.
    assert (await db.execute(select(GiftCode.__table__))).all() == snapshot


@pytest.mark.asyncio
async def test_gift_batch_export_neutralizes_configured_links_and_preserves_records(csv_database, monkeypatch):
    db = csv_database
    gift = GiftCode(code="GIFT_TEST_SAFE2345", plan_id=1, duration_days=30, used_count=0,
                    expires_at=datetime(2030, 1, 2, 3, 4, 5), enabled=True)
    db.add(gift)
    await db.commit()
    monkeypatch.setattr(settings, "cabinet_url", "=1+1")
    monkeypatch.setattr(settings, "bot_username", "")

    response = await gift_batches.export_batch("TEST", db, ADMIN)

    assert rows(response) == [["code", "days", "used", "expires_at", "bot_link", "cabinet_link"], [
        "GIFT_TEST_SAFE2345", "30", "0", "2030-01-02T03:04:05", "", "\t=1+1/?gift=GIFT_TEST_SAFE2345",
    ]]
    assert response.body.startswith(b'"code","days","used"')
    assert b'"\t=1+1/?gift=GIFT_TEST_SAFE2345"' in response.body
    assert response.headers["content-disposition"] == 'attachment; filename="gifts-TEST.csv"'
    assert response.headers["cache-control"] == "private, no-store"
    assert (await db.get(GiftCode, gift.id)).code == "GIFT_TEST_SAFE2345"
