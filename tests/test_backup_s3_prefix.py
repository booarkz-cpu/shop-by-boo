"""S3 prefix settings flow through backup creation, with external services doubled."""
import asyncio
import hashlib
import io
import tarfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app import main as shop
from app.backups_api import create_project_backup
from app.models import AppSetting, AuditLog, BackupJob, BackupVerification, Base


@pytest_asyncio.fixture
async def backup_database():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all, tables=[
                AppSetting.__table__, AuditLog.__table__, BackupJob.__table__, BackupVerification.__table__,
            ])
        async with AsyncSession(engine, expire_on_commit=False) as db:
            yield db
    finally:
        await engine.dispose()


@pytest.mark.asyncio
@pytest.mark.parametrize(("stored_prefix", "key_prefix"), [
    pytest.param(None, "configured-default/", id="setting-missing"),
    pytest.param("daily", "daily/", id="plain"),
    pytest.param("/daily", "daily/", id="leading-slash"),
    pytest.param("daily/", "daily/", id="trailing-slash"),
    pytest.param("/team//daily/", "team//daily/", id="nested-prefix"),
    pytest.param("", "/", id="empty"),
    pytest.param("///", "/", id="only-slashes"),
])
async def test_s3_backup_uses_resolved_prefix(backup_database, monkeypatch, tmp_path, stored_prefix, key_prefix):
    project = tmp_path / "project"
    project.mkdir()
    (project / "marker.txt").write_text("backup fixture", encoding="utf-8")
    for name, value in {
        "project_dir": str(project), "media_dir": str(tmp_path / "media"),
        "backups_dir": str(tmp_path / "backups"),
        "database_url": "postgresql+asyncpg://backup:fixture@localhost/fixture",
        "backup_s3_prefix": "configured-default", "s3_bucket": "default-bucket",
        "s3_endpoint_url": "https://s3.invalid", "s3_region": "test-region",
        "s3_access_key": "fixture", "s3_secret_key": "fixture",
        "alert_telegram_chat_id": "", "alert_email": "",
    }.items():
        monkeypatch.setattr(shop.settings, name, value)
    monkeypatch.setattr(shop, "BACKUP_LOCK", asyncio.Lock())
    monkeypatch.setattr(shop, "_acquire_redis_lock", AsyncMock(return_value=("lock:backup", "fixture")))
    release_lock = AsyncMock()
    monkeypatch.setattr(shop, "_release_payment_side_effect_lock", release_lock)
    dump_bytes = b"-- fixture database dump\n"
    process = SimpleNamespace(returncode=0, communicate=AsyncMock(return_value=(dump_bytes, b"")))
    monkeypatch.setattr(shop.asyncio, "create_subprocess_exec", AsyncMock(return_value=process))

    # This boundary double records real archive bytes, but does not validate any S3 provider.
    remote_objects = {}
    s3 = Mock()
    s3.upload_file.side_effect = lambda path, bucket, key: remote_objects.__setitem__((bucket, key), Path(path).read_bytes())
    s3.head_object.side_effect = lambda **kw: {"ContentLength": len(remote_objects[(kw["Bucket"], kw["Key"])])}
    s3.list_objects_v2.return_value = {"Contents": []}
    monkeypatch.setattr("boto3.client", Mock(return_value=s3))

    settings = {"backup_encrypt": "0", "backup_include_env": "0", "backup_s3_enabled": "1", "backup_s3_bucket": "fixture-bucket"}
    if stored_prefix is not None:
        settings["backup_s3_prefix"] = stored_prefix
    backup_database.add_all(AppSetting(key=key, value=value) for key, value in settings.items())
    await backup_database.commit()

    result = await create_project_backup(backup_database, actor="backup-test")

    archive_path = tmp_path / "backups" / result["filename"]
    key = key_prefix + result["filename"]
    s3.upload_file.assert_called_once_with(str(archive_path), "fixture-bucket", key)
    s3.head_object.assert_called_once_with(Bucket="fixture-bucket", Key=key)
    s3.list_objects_v2.assert_called_once_with(Bucket="fixture-bucket", Prefix=key_prefix)
    assert remote_objects == {("fixture-bucket", key): archive_path.read_bytes()}
    with tarfile.open(fileobj=io.BytesIO(remote_objects[("fixture-bucket", key)])) as archive:
        assert archive.extractfile("database.sql").read() == dump_bytes
        assert archive.extractfile("project/marker.txt").read() == b"backup fixture"
    job = await backup_database.get(BackupJob, result["id"])
    assert job.status == result["status"] == "completed" and job.error is None
    assert job.size_bytes == len(archive_path.read_bytes())
    assert job.sha256 == hashlib.sha256(archive_path.read_bytes()).hexdigest()
    audit = await backup_database.scalar(select(AuditLog).where(AuditLog.action == "backup.created"))
    assert audit.actor == "backup-test" and audit.target == result["filename"]
    row = await backup_database.get(AppSetting, "backup_s3_prefix")
    assert (row.value if row else None) == stored_prefix
    release_lock.assert_awaited_once_with("lock:backup", "fixture")
