"""Verified account merging, reconciliation, conflicts and PostgreSQL races."""

import asyncio
import hashlib
from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from fastapi import HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import Request as StarletteRequest

from app import account_merge as merge
from app import cabinet_api
from app.customer_api import (
    PrimaryLoginUnlinkIn,
    replace_primary_email,
    unlink_retained_login,
    security_center,
    unlink_primary_telegram,
    unlink_primary_vk,
    unlink_primary_yandex,
)
from app import main as shop
from app.models import (
    AccountAction,
    AccountMail,
    AccountMergeAlias,
    AccountMergeAuthorization,
    AccountMergeOperation,
    AuditLog,
    CustomerPasskey,
    FinancialLedger,
    Notification,
    Payment,
    Subscription,
    SupportTicket,
    TrialGrant,
    User,
    UserSession,
)
from app.security import hash_password, verify_password
from test_subscription_commerce import database, request


async def prepare_accounts(db, monkeypatch):
    target = await db.get(User, 1)
    source = await db.get(User, 2)
    target.email = 'target@example.test'
    target.email_password_hash = hash_password('target-password')
    target.telegram_id = 1001
    target.referral_balance = Decimal('10.00')
    source.email = 'source@example.test'
    source.email_password_hash = hash_password('source-password')
    source.telegram_id = 2002
    source.username = 'Source profile'
    source.referral_code = 'SOURCE-CODE'
    source.wallet_balance = Decimal('200.00')
    source.referral_balance = Decimal('30.00')
    source.passkey_user_handle = 'c291cmNlLWhhbmRsZQ'
    source_subscription = Subscription(
        user_id=source.id,
        plan_id=2,
        is_primary=True,
        name='Source VPN',
        lifecycle_status='active',
        expires_at=datetime.utcnow() + timedelta(days=10),
    )
    db.add(source_subscription)
    await db.flush()
    db.add_all([
        Payment(
            user_id=source.id,
            subscription_id=source_subscription.id,
            plan_id=2,
            provider='sandbox',
            order_id='source-order',
            amount=Decimal('200.00'),
            currency='RUB',
            status='paid',
            fulfillment_status='completed',
            idempotency_key='source-payment-key',
        ),
        FinancialLedger(
            operation_key='source-wallet-history',
            user_id=source.id,
            kind='wallet_topup',
            direction='credit',
            amount=Decimal('200.00'),
            currency='RUB',
        ),
        SupportTicket(user_id=source.id, subject='Source ticket', message='Keep the conversation'),
        Notification(
            user_id=source.id,
            channel='in_app',
            kind='source',
            title='Source notification',
            body='Keep me',
            dedupe_key='source-notification',
        ),
        CustomerPasskey(
            user_id=source.id,
            credential_id='source-credential',
            public_key='source-public-key',
            user_handle=source.passkey_user_handle,
            name='Source passkey',
        ),
    ])
    await db.commit()
    current = {'id': source.id}

    async def active_user(_request, session):
        return await session.get(User, current['id'])

    monkeypatch.setattr(shop, 'user_from_token', active_user)
    authorization = await merge.create_authorization(
        merge.ReauthenticateIn(password='source-password'), request(), Response(), db
    )
    current['id'] = target.id
    return target, source, current, authorization['code']


@pytest.mark.asyncio
async def test_security_center_counts_only_own_login_links_after_merge(database, monkeypatch):
    target, source, current, code = await prepare_accounts(database, monkeypatch)
    target.vk_id = 'target-provider-vk'
    source.vk_id = 'source-provider-vk'
    source.yandex_id = 'source-provider-yandex'
    await database.commit()

    def fields(enabled, aliases=0):
        return {"primary_linked": enabled, "merged_links": aliases}

    assert (await security_center(request(), database))['login_methods'] == {
        'email': fields(True), 'vk': fields(True), 'yandex': fields(False), 'telegram': fields(True),
    }
    current['id'] = source.id
    assert (await security_center(request(), database))['login_methods'] == {
        'email': fields(True), 'vk': fields(True), 'yandex': fields(True), 'telegram': fields(True),
    }

    current['id'] = target.id
    await merge.confirm_merge(
        merge.ConfirmMergeIn(code=code, password='target-password', acknowledge_data_transfer=True),
        request('merge-login-method-counts'), Response(), database,
    )
    info = await security_center(request(), database)
    assert info['user_id'] == target.id
    assert {'sessions', 'devices', 'events'} <= info.keys()
    assert info['login_methods'] == {
        'email': fields(True, 1), 'vk': fields(True, 1), 'yandex': fields(True), 'telegram': fields(True, 1),
    }


@pytest.mark.asyncio
async def test_unlink_revision_is_bound_to_provider(database, monkeypatch):
    target, _, _, _ = await prepare_accounts(database, monkeypatch)
    target.email_verified_at = datetime.utcnow()
    target.vk_id = target.yandex_id = str(target.telegram_id)
    await database.commit()
    links = (await security_center(request(), database))['login_methods']
    assert len({links[provider]['unlink_revision'] for provider in ('vk', 'yandex', 'telegram')}) == 3
    for provider, other in [('vk', unlink_primary_yandex), ('yandex', unlink_primary_vk), ('vk', unlink_primary_telegram)]:
        payload = PrimaryLoginUnlinkIn(revision=links[provider]['unlink_revision'], password='target-password')
        with pytest.raises(HTTPException) as mismatch:
            await other(payload, request(), database)
        assert mismatch.value.status_code == 409
    assert target.vk_id == target.yandex_id == str(target.telegram_id)
    assert await database.scalar(select(func.count()).select_from(AuditLog).where(
        AuditLog.action == 'account.login_method.unlinked',
    )) == 0


@pytest.mark.asyncio
@pytest.mark.parametrize('provider,unlink', [('vk', unlink_primary_vk), ('yandex', unlink_primary_yandex)])
async def test_unlink_primary_login_preserves_alias_and_verified_email_login(database, monkeypatch, provider, unlink):
    target, source, _, code = await prepare_accounts(database, monkeypatch)
    target.email_verified_at = datetime.utcnow()
    other = 'vk' if provider == 'yandex' else 'yandex'
    setattr(target, other + '_id', 'other-login')
    setattr(target, provider + '_id', 'primary-login')
    setattr(source, provider + '_id', 'merged-login')
    await database.commit()
    await merge.confirm_merge(
        merge.ConfirmMergeIn(code=code, password='target-password', acknowledge_data_transfer=True),
        request('merge-before-login-unlink'), Response(), database,
    )
    info = (await security_center(request(), database))['login_methods'][provider]
    assert info['primary_linked'] and info['merged_links'] == 1
    revision = info['unlink_revision']
    assert 'primary-login' not in revision

    payload = PrimaryLoginUnlinkIn(revision=revision, password='target-password')
    assert await unlink(payload, request(), database) == {'ok': True}
    assert await merge.identity_user(database, provider, 'primary-login') is None
    assert (await merge.identity_user(database, provider, 'merged-login')).id == target.id
    assert (await merge.identity_user(database, other, 'other-login')).id == target.id
    assert (await merge.identity_user(database, 'telegram', 1001)).id == target.id
    assert (await security_center(request(), database))['login_methods'][provider] == {
        'primary_linked': False, 'merged_links': 1,
    }
    login = await cabinet_api.auth_login(
        cabinet_api.EmailAuthIn(email='target@example.test', password='target-password'),
        request(), Response(), database,
    )
    assert login['id'] == target.id

    with pytest.raises(HTTPException) as repeat:
        await unlink(payload, request(), database)
    assert repeat.value.status_code == 409
    assert await database.scalar(select(func.count()).select_from(AuditLog).where(
        AuditLog.action == 'account.login_method.unlinked',
    )) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize('provider,unlink', [('vk', unlink_primary_vk), ('yandex', unlink_primary_yandex)])
async def test_unlink_primary_login_rejects_missing_fallback_wrong_password_and_stale_link(database, monkeypatch, provider, unlink):
    target, source, current, _ = await prepare_accounts(database, monkeypatch)
    setattr(target, provider + '_id', 'target-login')
    setattr(source, provider + '_id', 'source-login')
    source.email_verified_at = datetime.utcnow()
    await database.commit()

    info = (await security_center(request(), database))['login_methods'][provider]
    assert 'unlink_revision' not in info
    with pytest.raises(HTTPException) as no_fallback:
        await unlink(PrimaryLoginUnlinkIn(revision='a' * 64, password='target-password'), request(), database)
    assert no_fallback.value.status_code == 409
    assert getattr(target, provider + '_id') == 'target-login'

    target.email_verified_at = datetime.utcnow()
    await database.commit()
    revision = (await security_center(request(), database))['login_methods'][provider]['unlink_revision']
    with pytest.raises(HTTPException) as wrong_password:
        await unlink(PrimaryLoginUnlinkIn(revision=revision, password='wrong-password'), request(), database)
    assert wrong_password.value.status_code == 401
    assert getattr(target, provider + '_id') == 'target-login'

    current['id'] = source.id
    with pytest.raises(HTTPException) as foreign:
        await unlink(PrimaryLoginUnlinkIn(revision=revision, password='source-password'), request(), database)
    assert foreign.value.status_code == 409
    assert getattr(source, provider + '_id') == 'source-login'

    current['id'] = target.id
    setattr(target, provider + '_id', 'replacement-login')
    await database.commit()
    with pytest.raises(HTTPException) as stale:
        await unlink(PrimaryLoginUnlinkIn(revision=revision, password='target-password'), request(), database)
    assert stale.value.status_code == 409
    assert getattr(target, provider + '_id') == 'replacement-login'
    assert await database.scalar(select(func.count()).select_from(AuditLog).where(
        AuditLog.action == 'account.login_method.unlinked',
    )) == 0


@pytest.mark.asyncio
@pytest.mark.parametrize('provider,unlink', [
    ('vk', unlink_primary_vk), ('yandex', unlink_primary_yandex), ('telegram', unlink_primary_telegram),
])
async def test_parallel_unlink_primary_login_commits_one_audit_event_on_postgres(database, monkeypatch, provider, unlink):
    if database.bind.dialect.name != 'postgresql':
        pytest.skip('Concurrent PostgreSQL writes run in CI')
    target, _, _, _ = await prepare_accounts(database, monkeypatch)
    setattr(target, provider + '_id', 12345 if provider == 'telegram' else 'parallel-login')
    target.email_verified_at = datetime.utcnow()
    await database.commit()
    target_id = target.id
    revision = (await security_center(request(), database))['login_methods'][provider]['unlink_revision']
    payload = PrimaryLoginUnlinkIn(revision=revision, password='target-password')

    async def detach():
        async with AsyncSession(database.bind, expire_on_commit=False) as session:
            try:
                await unlink(payload, request(), session)
                return 200
            except HTTPException as error:
                return error.status_code

    assert sorted(await asyncio.gather(detach(), detach())) == [200, 409]
    database.expire_all()
    assert getattr(await database.get(User, target_id), provider + '_id') is None
    assert await database.scalar(select(func.count()).select_from(AuditLog).where(
        AuditLog.action == 'account.login_method.unlinked',
    )) == 1


@pytest.mark.asyncio
async def test_primary_telegram_unlink_keeps_merged_login_and_history(database, monkeypatch):
    target, source, _, code = await prepare_accounts(database, monkeypatch)
    target.email_verified_at = datetime.utcnow()
    await database.commit()
    await merge.confirm_merge(
        merge.ConfirmMergeIn(code=code, password='target-password', acknowledge_data_transfer=True),
        request('merge-before-telegram-unlink'), Response(), database,
    )
    telegram = (await security_center(request(), database))['login_methods']['telegram']
    assert telegram['primary_linked'] and telegram['merged_links'] == 1
    payload = PrimaryLoginUnlinkIn(revision=telegram['unlink_revision'], password='target-password')
    assert await unlink_primary_telegram(payload, request(), database) == {'ok': True}

    assert await merge.identity_user(database, 'telegram', 1001) is None
    assert (await merge.identity_user(database, 'telegram', 2002)).id == target.id
    assert (await security_center(request(), database))['login_methods']['telegram'] == {
        'primary_linked': False, 'merged_links': 1,
    }
    alias = await database.scalar(select(AccountMergeAlias).where(AccountMergeAlias.source_user_id == source.id))
    assert alias.target_user_id == target.id
    assert alias.referral_code == 'SOURCE-CODE'
    payment = await database.scalar(select(Payment).where(Payment.order_id == 'source-order'))
    assert payment.user_id == target.id
    assert payment.amount == Decimal('200.00')
    ledger = await database.scalar(select(FinancialLedger).where(
        FinancialLedger.operation_key == 'source-wallet-history',
    ))
    assert ledger.user_id == target.id
    assert ledger.amount == Decimal('200.00')


@pytest.mark.asyncio
async def test_merge_transfers_money_subscriptions_history_and_login_aliases(database, monkeypatch):
    target, source, _, code = await prepare_accounts(database, monkeypatch)
    preview = await merge.preview_merge(merge.MergeCodeIn(code=code), request(), Response(), database)
    assert preview['allowed'] is True
    assert preview['result'] == {
        'wallet_balance': '1200.00',
        'referral_balance': '40.00',
        'subscriptions': 2,
        'payments': 1,
        'passkeys': 1,
    }

    payload = merge.ConfirmMergeIn(
        code=code,
        password='target-password',
        acknowledge_data_transfer=True,
    )
    result = await merge.confirm_merge(payload, request('merge-once'), Response(), database)
    assert result['target_user_id'] == target.id
    assert result['source_user_id'] == source.id
    assert result['subscriptions_transferred'] == 1
    assert result['payments_transferred'] == 1

    target_id, source_id = target.id, source.id
    database.expire_all()
    target = await database.get(User, target_id)
    source = await database.get(User, source_id)
    assert target.wallet_balance == Decimal('1200.00')
    assert target.referral_balance == Decimal('40.00')
    assert source.wallet_balance == 0 and source.referral_balance == 0
    assert source.deleted_at and source.merged_into_user_id == target.id
    assert await database.scalar(select(func.count()).select_from(Subscription).where(Subscription.user_id == target.id)) == 2
    assert await database.scalar(select(func.count()).select_from(Subscription).where(Subscription.user_id == source.id)) == 0
    assert await database.scalar(select(func.count()).select_from(Subscription).where(
        Subscription.user_id == target.id,
        Subscription.is_primary.is_(True),
    )) == 1
    assert await database.scalar(select(Payment.user_id).where(Payment.order_id == 'source-order')) == target.id
    assert await database.scalar(select(FinancialLedger.user_id).where(FinancialLedger.operation_key == 'source-wallet-history')) == target.id
    assert await database.scalar(select(SupportTicket.user_id).where(SupportTicket.subject == 'Source ticket')) == target.id
    credential = await database.scalar(select(CustomerPasskey).where(CustomerPasskey.credential_id == 'source-credential'))
    assert credential.user_id == target.id and credential.user_handle == 'c291cmNlLWhhbmRsZQ'

    alias = await database.scalar(select(AccountMergeAlias).where(AccountMergeAlias.source_user_id == source.id))
    assert alias.target_user_id == target.id
    assert alias.email == 'source@example.test' and alias.telegram_id == 2002
    assert alias.referral_code == 'SOURCE-CODE'
    alias_user, password_hash, _ = await merge.email_identity(database, 'source@example.test')
    assert alias_user.id == target.id and verify_password('target-password', password_hash)
    assert not verify_password('source-password', password_hash)
    assert (await merge.identity_user(database, 'telegram', 2002)).id == target.id
    assert (await merge.referral_owner(database, 'source-code')).id == target.id
    assert await merge.email_registered(database, 'source@example.test')
    assert await database.scalar(select(func.count()).select_from(AccountMergeOperation)) == 1
    authorization = await database.scalar(select(AccountMergeAuthorization))
    assert authorization.used_at and authorization.target_user_id == target.id
    assert authorization.token_hash == hashlib.sha256(code.encode()).hexdigest()
    assert code not in authorization.token_hash
    assert await database.scalar(select(func.count()).select_from(UserSession).where(
        UserSession.user_id == target.id,
        UserSession.revoked_at.is_(None),
    )) == 1

    login = await cabinet_api.auth_login(
        cabinet_api.EmailAuthIn(email='source@example.test', password='target-password'),
        request(),
        Response(),
        database,
    )
    assert login['id'] == target.id
    with pytest.raises(HTTPException) as old_password:
        await cabinet_api.auth_login(
            cabinet_api.EmailAuthIn(email='source@example.test', password='source-password'),
            request(),
            Response(),
            database,
        )
    assert old_password.value.status_code == 401

    repeated = await merge.confirm_merge(payload, request('merge-once'), Response(), database)
    assert repeated == result
    assert await database.scalar(select(func.count()).select_from(AccountMergeOperation)) == 1
    expired = AccountMergeAuthorization(
        source_user_id=source.id,
        token_hash='f' * 64,
        expires_at=datetime.utcnow() - timedelta(days=8),
    )
    database.add(expired)
    await database.commit()
    expired_id = expired.id
    await merge.cleanup_expired_authorizations(database)
    await database.commit()
    assert await database.get(AccountMergeAuthorization, expired_id) is None
    assert await database.scalar(select(func.count()).select_from(AccountMergeAuthorization)) == 1


@pytest.mark.asyncio
async def test_merge_preserves_authenticated_target_session_for_safe_retry(database, monkeypatch):
    target, _, _, code = await prepare_accounts(database, monkeypatch)
    now = datetime.utcnow()
    jti = 'merge-target-session'
    preserved = UserSession(
        user_id=target.id,
        jti_hash=hashlib.sha256(jti.encode()).hexdigest(),
        expires_at=now + timedelta(hours=1),
    )
    revoked = UserSession(
        user_id=target.id,
        jti_hash=hashlib.sha256(b'other-target-session').hexdigest(),
        expires_at=now + timedelta(hours=1),
    )
    database.add_all([preserved, revoked])
    await database.commit()
    preserved_id, revoked_id = preserved.id, revoked.id
    headers = [
        (b'authorization', f'Bearer {shop.issue_user_token(target, jti=jti)}'.encode()),
        (b'idempotency-key', b'preserved-session-merge'),
    ]
    authenticated_request = StarletteRequest({'type': 'http', 'headers': headers})
    payload = merge.ConfirmMergeIn(
        code=code,
        password='target-password',
        acknowledge_data_transfer=True,
    )
    first = await merge.confirm_merge(payload, authenticated_request, Response(), database)
    database.expire_all()
    assert (await database.get(UserSession, preserved_id)).revoked_at is None
    assert (await database.get(UserSession, revoked_id)).revoked_at is not None
    repeated = await merge.confirm_merge(payload, authenticated_request, Response(), database)
    assert repeated == first


@pytest.mark.asyncio
async def test_preview_conflict_rolls_back_without_partial_transfer(database, monkeypatch):
    target, source, _, code = await prepare_accounts(database, monkeypatch)
    database.add_all([
        TrialGrant(user_id=target.id, subscription_id=1, plan_id=1, days=3, status='completed'),
        TrialGrant(user_id=source.id, plan_id=2, days=3, status='completed'),
    ])
    await database.commit()
    preview = await merge.preview_merge(merge.MergeCodeIn(code=code), request(), Response(), database)
    assert preview['allowed'] is False
    assert 'trial_history' in {row['code'] for row in preview['conflicts']}
    with pytest.raises(HTTPException) as error:
        await merge.confirm_merge(
            merge.ConfirmMergeIn(code=code, password='target-password', acknowledge_data_transfer=True),
            request('blocked-merge'),
            Response(),
            database,
        )
    assert error.value.status_code == 409
    target_id, source_id = target.id, source.id
    await database.rollback()
    database.expire_all()
    assert (await database.get(User, source_id)).deleted_at is None
    assert (await database.get(User, target_id)).wallet_balance == Decimal('1000.00')
    assert await database.scalar(select(Payment.user_id).where(Payment.order_id == 'source-order')) == source_id
    assert await database.scalar(select(func.count()).select_from(AccountMergeAlias)) == 0


@pytest.mark.asyncio
async def test_preview_blocks_numeric_balance_overflow(database, monkeypatch):
    target, source, _, code = await prepare_accounts(database, monkeypatch)
    target.wallet_balance = Decimal('9999999999.99')
    source.wallet_balance = Decimal('0.01')
    await database.commit()
    preview = await merge.preview_merge(merge.MergeCodeIn(code=code), request(), Response(), database)
    assert preview['allowed'] is False
    assert 'wallet_limit' in {row['code'] for row in preview['conflicts']}
    assert target.wallet_balance == Decimal('9999999999.99')
    assert source.wallet_balance == Decimal('0.01')


@pytest.mark.asyncio
async def test_merge_requires_both_passwords_and_rejects_self(database, monkeypatch):
    target, source, current, code = await prepare_accounts(database, monkeypatch)
    source_id = source.id
    current['id'] = source.id
    with pytest.raises(HTTPException) as error:
        await merge.preview_merge(merge.MergeCodeIn(code=code), request(), Response(), database)
    assert error.value.status_code == 409
    current['id'] = target.id
    with pytest.raises(HTTPException) as error:
        await merge.confirm_merge(
            merge.ConfirmMergeIn(code=code, password='wrong-password', acknowledge_data_transfer=True),
            request('wrong-password'),
            Response(),
            database,
        )
    assert error.value.status_code == 401
    await database.rollback()
    assert (await database.get(User, source_id)).deleted_at is None


@pytest.mark.asyncio
async def test_parallel_confirmation_commits_once_on_postgres(database, monkeypatch):
    if database.bind.dialect.name != 'postgresql':
        pytest.skip('PostgreSQL row locks run in CI')
    target, source, _, code = await prepare_accounts(database, monkeypatch)
    target_id = target.id
    source_id = source.id

    async def active_target(_request, session):
        return await session.get(User, target_id)

    monkeypatch.setattr(shop, 'user_from_token', active_target)
    payload = merge.ConfirmMergeIn(code=code, password='target-password', acknowledge_data_transfer=True)

    async def confirm():
        async with AsyncSession(database.bind, expire_on_commit=False) as session:
            return await merge.confirm_merge(payload, request('parallel-merge'), Response(), session)

    first, second = await asyncio.gather(confirm(), confirm())
    assert first == second
    database.expire_all()
    assert await database.scalar(select(func.count()).select_from(AccountMergeOperation)) == 1
    assert (await database.get(User, source_id)).merged_into_user_id == target_id


@pytest.mark.asyncio
async def test_merge_transfers_existing_invoice_without_issuing_another(database, monkeypatch):
    from app.customer_api import billing_center
    from app.payment_platform_api import payment_invoice

    target, source, current, code = await prepare_accounts(database, monkeypatch)
    target_id, source_id = target.id, source.id
    payment_id = await database.scalar(select(Payment.id).where(Payment.order_id == 'source-order'))

    with pytest.raises(HTTPException) as before:
        await payment_invoice(payment_id, request(), database)
    assert before.value.status_code == 404
    current['id'] = source_id
    original = await payment_invoice(payment_id, request(), database)
    original_id = await database.scalar(select(shop.PaymentInvoice.id))

    current['id'] = target_id
    payload = merge.ConfirmMergeIn(code=code, password='target-password', acknowledge_data_transfer=True)
    await merge.confirm_merge(payload, request('merge-with-invoice'), Response(), database)
    database.expire_all()
    history = await billing_center(request(), database, payment_id=payment_id)
    assert [row['id'] for row in history['payments']] == [payment_id]
    transferred = await payment_invoice(payment_id, request(), database)
    assert transferred.headers['content-disposition'] == original.headers['content-disposition']
    assert (await database.scalars(select(shop.PaymentInvoice.id))).all() == [original_id]

    current['id'] = source_id
    with pytest.raises(HTTPException) as after:
        await payment_invoice(payment_id, request(), database)
    assert after.value.status_code == 404


@pytest.mark.asyncio
async def test_notification_history_after_merge_keeps_first_read_and_reaches_older_rows(database, monkeypatch):
    import httpx
    from fastapi import FastAPI
    from app.notifications_status_api import my_notifications, read_notification

    target, source, current, code = await prepare_accounts(database, monkeypatch)
    target_id, source_id = target.id, source.id
    original = await database.scalar(select(Notification).where(Notification.user_id == source_id))
    original_id = original.id
    first_read = datetime(2026, 8, 2, 15, 9, 41, 123456)
    original.read_at = first_read
    unread = Notification(user_id=source_id, kind='support', title='Old reply', body='Keep me', dedupe_key='older')
    database.add(unread)
    await database.flush()
    unread_id = unread.id
    database.add_all([Notification(user_id=target_id, kind='support', title=f'Reply {i}', body='Recent',
                                   dedupe_key=f'target-{i}', read_at=first_read) for i in range(100)])
    await database.commit()
    assert await my_notifications(request(), unread_only=True, db=database) == []

    payload = merge.ConfirmMergeIn(code=code, password='target-password', acknowledge_data_transfer=True)
    for _ in range(2):
        await merge.confirm_merge(payload, request('merge-notifications'), Response(), database)
    database.expire_all()
    assert (await database.get(Notification, original_id)).read_at == first_read
    assert (await database.get(Notification, unread_id)).read_at is None
    assert await read_notification(original_id, request(), database) == {'ok': True}
    assert await database.scalar(select(Notification.read_at).where(Notification.id == original_id)) == first_read
    current['id'] = source_id
    assert await my_notifications(request(), db=database) == []
    with pytest.raises(HTTPException) as unavailable:
        await read_notification(unread_id, request(), database)
    assert unavailable.value.status_code == 404

    current['id'] = target_id
    api = FastAPI()
    api.get('/notifications')(my_notifications)
    api.dependency_overrides[shop.get_db] = lambda: database
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=api), base_url='http://test') as client:
        recent = (await client.get('/notifications')).json()
        assert len(recent) == 100
        cursor = recent[-1]['id']
        # A new arrival between requests must not shift the page boundary.
        database.add(Notification(user_id=target_id, kind='support', title='New', body='New', dedupe_key='later'))
        await database.commit()
        older = (await client.get('/notifications', params={'before_id': cursor})).json()
        assert [(row['id'], row['read']) for row in older] == [(unread_id, False), (original_id, True)]
        params = {'before_id': cursor, 'unread_only': True}
        assert (await client.get('/notifications', params=params)).json() == older[:1]
        assert await read_notification(unread_id, request(), database) == {'ok': True}
        assert (await client.get('/notifications', params=params)).json() == []
        assert (await client.get('/notifications', params={'before_id': original_id})).json() == []
        for invalid in (0, -1, 2147483648, 'bad'):
            assert (await client.get('/notifications', params={'before_id': invalid})).status_code == 422


@pytest.mark.asyncio
async def test_notification_identity_conflict_keeps_both_histories_intact(database, monkeypatch):
    target, source, _, code = await prepare_accounts(database, monkeypatch)
    target_id, source_id = target.id, source.id
    first_read = datetime(2026, 9, 3, 10, 11)
    database.add(Notification(user_id=target_id, kind='support', title='Target', body='Distinct',
                              dedupe_key='source-notification', read_at=first_read))
    await database.commit()
    preview = await merge.preview_merge(merge.MergeCodeIn(code=code), request(), Response(), database)
    assert preview['allowed'] is False
    assert 'notification_identity' in {row['code'] for row in preview['conflicts']}
    with pytest.raises(HTTPException) as blocked:
        await merge.confirm_merge(
            merge.ConfirmMergeIn(code=code, password='target-password', acknowledge_data_transfer=True),
            request('blocked-notifications'), Response(), database,
        )
    assert blocked.value.status_code == 409
    await database.rollback()
    rows = (await database.execute(select(Notification.user_id, Notification.read_at))).all()
    assert dict(rows) == {source_id: None, target_id: first_read}
    assert await database.scalar(select(func.count()).select_from(AccountMergeOperation)) == 0


@pytest.mark.asyncio
@pytest.mark.parametrize('keep_current', [True, False])
async def test_merge_removes_stale_push_destinations_and_preserves_delivery_history(database, monkeypatch, keep_current):
    from app import push
    from app.models import PushDevice, PushDelivery

    target, source, _, code = await prepare_accounts(database, monkeypatch)
    now = datetime.utcnow()
    jti = 'current-push-session'
    target_id = target.id
    outsider = User(email='unrelated@example.test')
    database.add(outsider)
    await database.flush()
    sessions = [
        UserSession(user_id=owner, jti_hash=hashlib.sha256(key.encode()).hexdigest(),
                    expires_at=now + timedelta(hours=1))
        for owner, key in [(target_id, jti), (target_id, 'other-session'), (source.id, 'original-session'),
                           (outsider.id, 'unrelated-session')]
    ]
    database.add_all(sessions)
    await database.flush()
    devices = [PushDevice(user_id=session.user_id, session_id=session.id, platform='android', provider='fcm',
                          token_hash=hashlib.sha256(f'test-device-{i}'.encode()).hexdigest(), token_encrypted='unused')
               for i, session in enumerate(sessions)]
    database.add_all(devices)
    row = Notification(user_id=target_id, title='Target', body='Recent', kind='support', dedupe_key='recent')
    database.add(row)
    await database.flush()
    original = await database.scalar(select(Notification).where(Notification.user_id == source.id))
    deliveries = [
        PushDelivery(device_id=devices[0].id, notification_id=row.id, status='queued'),
        PushDelivery(device_id=devices[1].id, notification_id=row.id, status='queued'),
        PushDelivery(device_id=devices[2].id, notification_id=original.id, status='queued'),
        PushDelivery(device_id=devices[1].id, notification_id=original.id, status='sent', sent_at=now),
    ]
    database.add_all(deliveries)
    await database.commit()
    kept = devices[0].id
    unrelated = devices[3].id
    ids = [row.id for row in deliveries]

    headers = [(b'authorization', f'Bearer {shop.issue_user_token(target, jti=jti)}'.encode()),
               (b'idempotency-key', b'merge-with-push')]
    payload = merge.ConfirmMergeIn(code=code, password='target-password', acknowledge_data_transfer=True)
    req = StarletteRequest({'type': 'http', 'headers': headers}) if keep_current else request('merge-with-push')
    response = Response()
    await merge.confirm_merge(payload, req, response, database)
    database.expire_all()
    if not keep_current:
        from http.cookies import SimpleCookie
        cookies = SimpleCookie()
        for value in response.headers.getlist('set-cookie'):
            cookies.load(value)
        cookie = 'rw_user=' + cookies['rw_user'].value
        req = StarletteRequest({'type': 'http', 'headers': [(b'cookie', cookie.encode())]})
    visible = await push.list_devices(req, database)
    expected = [(kept, True)] if keep_current else []
    assert [(item['id'], item['current']) for item in visible['items']] == expected
    active = await database.scalars(select(PushDevice.id).where(PushDevice.revoked_at.is_(None)))
    assert set(active) == ({kept, unrelated} if keep_current else {unrelated})
    statuses = [(await database.get(PushDelivery, i)).status for i in ids]
    assert statuses == ['queued' if keep_current else 'skipped', 'skipped', 'skipped', 'sent']
    assert (await database.get(PushDelivery, ids[-1])).sent_at == now


@pytest.mark.asyncio
@pytest.mark.parametrize('target_enabled', [False, True])
async def test_merge_keeps_target_push_choice_and_delivery_cutoff(database, monkeypatch, target_enabled):
    from app.models import UserDevice
    from app.payment_platform_api import payment_invoice

    target, source, current, code = await prepare_accounts(database, monkeypatch)
    payment = await database.scalar(select(Payment).where(Payment.order_id == 'source-order'))
    payment_id, sub_id = payment.id, payment.subscription_id
    database.add(UserDevice(user_id=source.id, subscription_id=sub_id, device_key='shop-12-device'))
    current['id'] = source.id
    await payment_invoice(payment_id, request(), database)
    invoice_id = await database.scalar(select(shop.PaymentInvoice.id).where(shop.PaymentInvoice.payment_id == payment_id))
    assert invoice_id is not None
    current['id'] = target.id
    cutoff = datetime.utcnow() - timedelta(minutes=10) if target_enabled else None
    target_id = target.id
    target.push_enabled = target_enabled
    target.push_enabled_since = cutoff
    source.push_enabled = not target_enabled
    source.push_enabled_since = None if target_enabled else datetime.utcnow()
    await database.commit()

    payload = merge.ConfirmMergeIn(code=code, password='target-password', acknowledge_data_transfer=True)
    await merge.confirm_merge(payload, request('preserve-push-choice'), Response(), database)
    database.expire_all()
    saved = await database.get(User, target_id)
    assert saved.push_enabled is target_enabled
    assert saved.push_enabled_since == cutoff
    assert saved.username == 'Owner'
    assert (await merge.identity_user(database, 'telegram', 2002)).id == target_id
    assert (await merge.email_identity(database, 'source@example.test'))[0].id == target_id
    assert await database.scalar(select(CustomerPasskey.user_id).where(
        CustomerPasskey.credential_id == 'source-credential')) == target_id
    assert await database.scalar(select(SupportTicket.user_id).where(SupportTicket.subject == 'Source ticket')) == target_id
    # The same device, subscription, order and invoice must still resolve to one owner.
    linked = await database.execute(
        select(UserDevice.user_id, Subscription.user_id, Payment.user_id, Payment.order_id, shop.PaymentInvoice.id)
        .select_from(UserDevice)
        .join(Subscription, UserDevice.subscription_id == Subscription.id)
        .join(Payment, Payment.subscription_id == Subscription.id)
        .join(shop.PaymentInvoice, shop.PaymentInvoice.payment_id == Payment.id)
        .where(UserDevice.device_key == 'shop-12-device', Subscription.id == sub_id, Payment.id == payment_id)
    )
    assert linked.one() == (target_id, target_id, target_id, 'source-order', invoice_id)


async def merged_logins(database, monkeypatch):
    target, source, current, code = await prepare_accounts(database, monkeypatch)
    target.email_verified_at = source.email_verified_at = datetime.utcnow()
    target.vk_id, source.vk_id = 'primary-vk', 'secondary-vk'
    target.yandex_id, source.yandex_id = 'primary-ya', 'secondary-ya'
    await database.commit()
    await merge.confirm_merge(
        merge.ConfirmMergeIn(code=code, password='target-password', acknowledge_data_transfer=True),
        request('merge-for-retained-logins'), Response(), database,
    )
    return target, source, current


@pytest.mark.asyncio
async def test_retained_logins_are_masked_and_scoped(database, monkeypatch):
    target, source, current = await merged_logins(database, monkeypatch)
    info = await security_center(request(), database)
    links = info['retained_logins']
    assert {item['provider'] for item in links} == {'email', 'vk', 'yandex', 'telegram'}
    assert len({item['revision'] for item in links}) == 4
    for secret in ('source@example.test', 'secondary-vk', 'secondary-ya', '2002', target.email_password_hash):
        assert secret not in str([item['hint'] for item in links])
    current['id'] = source.id
    assert (await security_center(request(), database))['retained_logins'] == []


def retained_payload(item, *, replace=False, password="target-password"):
    return PrimaryLoginUnlinkIn(revision=item["replace_revision" if replace else "revision"], password=password)


async def retained_email(db):
    info = await security_center(request(), db)
    return next(row for row in info['retained_logins'] if row['provider'] == 'email')


@pytest.mark.asyncio
@pytest.mark.parametrize('provider,subject', [('telegram', 2002), ('vk', 'secondary-vk'), ('yandex', 'secondary-ya')])
async def test_retained_unlink_selects_one_link_and_keeps_history(database, monkeypatch, provider, subject):
    target, source, _ = await merged_logins(database, monkeypatch)
    before = await security_center(request(), database)
    link = next(item for item in before['retained_logins'] if item['provider'] == provider)
    assert (await merge.identity_user(database, provider, subject)).id == target.id
    payload = retained_payload(link)
    assert await unlink_retained_login(payload, request(), database) == {'ok': True}
    assert await merge.identity_user(database, provider, subject) is None
    after = await security_center(request(), database)
    assert after['retained_logins'] == [item for item in before['retained_logins'] if item != link]
    assert after['login_methods'][provider]['merged_links'] == 0
    assert after['login_methods'][provider]['primary_linked']
    assert (await merge.referral_owner(database, 'SOURCE-CODE')).id == target.id
    assert (await database.scalar(select(Payment).where(Payment.order_id == 'source-order'))).user_id == target.id
    assert await database.scalar(select(AccountMergeAlias.target_user_id).where(
        AccountMergeAlias.source_user_id == source.id,
    )) == target.id
    with pytest.raises(HTTPException) as repeat:
        await unlink_retained_login(payload, request(), database)
    assert repeat.value.status_code == 409


@pytest.mark.asyncio
@pytest.mark.parametrize('replace', [False, True])
async def test_retained_email_change_preserves_login_and_cancels_only_removed_mail(database, monkeypatch, replace):
    target, _, _ = await merged_logins(database, monkeypatch)
    old, new = 'target@example.test', 'source@example.test'
    removed, kept = (old, new) if replace else (new, old)
    pending = {}
    for address in (old, new):
        action = AccountAction(user_id=target.id, purpose='password_reset', email=address,
                               token_hash=hashlib.sha256(address.encode()).hexdigest(),
                               expires_at=datetime.utcnow() + timedelta(minutes=5))
        database.add(action)
        await database.flush()
        mail = AccountMail(action_id=action.id, token_encrypted='pending')
        database.add(mail)
        pending[address] = action, mail
    await database.commit()
    item = await retained_email(database)
    change = replace_primary_email if replace else unlink_retained_login
    with pytest.raises(HTTPException) as mismatch:
        await change(retained_payload(item, replace=not replace), request(), database)
    assert mismatch.value.status_code == 409
    payload = retained_payload(item, replace=replace)
    assert await change(payload, request(), database) == {'ok': True}
    assert target.email == kept and target.email_verified_at is not None
    assert await merge.email_identity(database, removed) == (None, None, False)
    alias = await database.scalar(select(AccountMergeAlias).where(AccountMergeAlias.target_user_id == target.id))
    assert alias.email is alias.email_verified_at is alias.email_password_hash is None
    assert alias.telegram_id == 2002
    for action, mail in pending.values():
        await database.refresh(action)
        await database.refresh(mail)
    assert pending[removed][0].used_at and pending[removed][1].status == 'cancelled'
    assert pending[removed][1].token_encrypted == ''
    assert pending[kept][0].used_at is None and pending[kept][1].status == 'queued'
    login = await cabinet_api.auth_login(
        cabinet_api.EmailAuthIn(email=kept, password='target-password'), request(), Response(), database,
    )
    assert login['id'] == target.id and login['email'] == kept
    with pytest.raises(HTTPException) as denied:
        await cabinet_api.auth_login(
            cabinet_api.EmailAuthIn(email=removed, password='target-password'), request(), Response(), database,
        )
    assert denied.value.status_code == 401
    with pytest.raises(HTTPException) as replay:
        await change(payload, request(), database)
    assert replay.value.status_code == 409


@pytest.mark.asyncio
async def test_retained_change_rejects_bad_password_lost_verification_and_stale_selection(database, monkeypatch):
    target, _, _ = await merged_logins(database, monkeypatch)
    item = await retained_email(database)
    for change in (unlink_retained_login, replace_primary_email):
        with pytest.raises(HTTPException) as bad_password:
            await change(retained_payload(item, replace=change is replace_primary_email, password='bad'), request(), database)
        assert bad_password.value.status_code == 401
    alias = await database.scalar(select(AccountMergeAlias).where(AccountMergeAlias.target_user_id == target.id))
    alias.email_verified_at = None
    await database.commit()
    assert 'replace_revision' not in await retained_email(database)
    with pytest.raises(HTTPException) as unverified:
        await replace_primary_email(retained_payload(item, replace=True), request(), database)
    assert unverified.value.status_code == 409
    alias.email = 'different@example.test'
    await database.commit()
    with pytest.raises(HTTPException) as stale:
        await unlink_retained_login(retained_payload(item), request(), database)
    assert stale.value.status_code == 409
    current = await retained_email(database)
    target.email_verified_at = None
    await database.commit()
    assert (await security_center(request(), database))['retained_logins'] == []
    with pytest.raises(HTTPException) as no_fallback:
        await unlink_retained_login(retained_payload(current), request(), database)
    assert no_fallback.value.status_code == 409
    assert alias.email == 'different@example.test' and target.email == 'target@example.test'


@pytest.mark.asyncio
async def test_retained_email_race_keeps_exactly_one_verified_login(database, monkeypatch):
    if database.bind.dialect.name != 'postgresql':
        pytest.skip('Concurrent PostgreSQL writes run in CI')
    target, _, _ = await merged_logins(database, monkeypatch)
    item = await retained_email(database)
    target_id = target.id

    async def perform(change):
        async with AsyncSession(database.bind, expire_on_commit=False) as session:
            try:
                await change(retained_payload(item, replace=change is replace_primary_email), request(), session)
                return 200
            except HTTPException as error:
                return error.status_code

    results = await asyncio.gather(perform(unlink_retained_login), perform(replace_primary_email))
    assert sorted(results) == [200, 409]
    database.expire_all()
    owner = await database.get(User, target_id)
    assert owner.email == ('source@example.test' if results[1] == 200 else 'target@example.test')
    assert owner.email_verified_at and verify_password('target-password', owner.email_password_hash)
    assert await database.scalar(select(func.count()).select_from(AuditLog).where(
        AuditLog.action.in_(['account.primary_email.replaced', 'account.retained_login.unlinked']),
    )) == 1


@pytest.mark.asyncio
async def test_retained_change_checks_owner_and_distinguishes_two_saved_logins(database, monkeypatch):
    target, _, current = await merged_logins(database, monkeypatch)
    other = User(email='other@example.test', email_verified_at=datetime.utcnow(),
                 email_password_hash=target.email_password_hash, referral_code='other-code')
    archive = User(merged_into_user_id=target.id, referral_code='archived-code')
    database.add_all([other, archive])
    await database.flush()
    database.add(AccountMergeAlias(source_user_id=archive.id, target_user_id=target.id,
                                   telegram_id=3003, referral_code='another-saved-code'))
    await database.commit()
    info = await security_center(request(), database)
    first, second = [link for link in info['retained_logins'] if link['provider'] == 'telegram']
    address = await retained_email(database)
    current['id'] = other.id
    assert (await security_center(request(), database))['retained_logins'] == []
    with pytest.raises(HTTPException) as foreign:
        await unlink_retained_login(retained_payload(second), request(), database)
    assert foreign.value.status_code == 409
    with pytest.raises(HTTPException) as foreign:
        await replace_primary_email(retained_payload(address, replace=True), request(), database)
    assert foreign.value.status_code == 409
    current['id'] = target.id
    assert await unlink_retained_login(retained_payload(second), request(), database) == {'ok': True}
    after = await security_center(request(), database)
    assert after['login_methods']['telegram'] == {'primary_linked': True, 'merged_links': 1,
                                                 'unlink_revision': info['login_methods']['telegram']['unlink_revision']}
    assert first in after['retained_logins'] and second not in after['retained_logins']
    assert (await merge.identity_user(database, 'telegram', 2002)).id == target.id
    assert await merge.identity_user(database, 'telegram', 3003) is None
    assert await retained_email(database) == address


@pytest.mark.asyncio
@pytest.mark.parametrize('replace', [False, True])
async def test_recovery_rechecks_address_after_waiting_for_owner_lock(database, monkeypatch, replace):
    from app import account_actions as actions

    target, _, _ = await merged_logins(database, monkeypatch)
    selected = await retained_email(database)
    removed = target.email if replace else 'source@example.test'
    kept = 'source@example.test' if replace else target.email
    monkeypatch.setattr(actions.settings, 'smtp_host', 'smtp.example.test')
    monkeypatch.setattr(actions.settings, 'smtp_from', 'shop@example.test')
    monkeypatch.setattr(actions.settings, 'cabinet_url', 'https://cabinet.example.test')
    pending = AccountAction(user_id=target.id, purpose='password_reset', email=kept,
                            password_fingerprint=actions.fingerprint(target.email_password_hash),
                            token_hash=hashlib.sha256(kept.encode()).hexdigest(),
                            created_at=datetime.utcnow() - timedelta(minutes=5),
                            expires_at=datetime.utcnow() + timedelta(minutes=20))
    database.add(pending)
    await database.commit()
    lock = actions.owner_lock

    async def detach_before_lock(db, user_id):
        # The request resolved the address before a concurrent unlink committed.
        change = replace_primary_email if replace else unlink_retained_login
        async with AsyncSession(database.bind, expire_on_commit=False) as other:
            await change(retained_payload(selected, replace=replace), request(), other)
        return await lock(db, user_id)

    monkeypatch.setattr(actions, 'owner_lock', detach_before_lock)
    reply = await actions.request_reset(actions.EmailIn(email=removed), request(), Response(), database)
    missing = await actions.request_reset(actions.EmailIn(email='missing@example.test'), request(), Response(), database)
    assert reply == missing
    await database.refresh(pending)
    assert pending.used_at is None
    assert await database.scalar(select(func.count()).select_from(AccountAction).where(
        AccountAction.email == removed, AccountAction.user_id == target.id,
    )) == 0
    assert await database.scalar(select(func.count()).select_from(AccountMail)) == 0
    monkeypatch.setattr(actions, 'owner_lock', lock)
    owner, action = await actions.consume(database, kept, 'password_reset')
    assert owner.id == target.id and action.id == pending.id
