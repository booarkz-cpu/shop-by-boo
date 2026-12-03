"""Small, non-personal monitor samples shared through the application database.

Collectors own the timestamp and transaction. Scrapes only read these samples;
reading a cached observation never makes it fresh again.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import json
import math

from sqlalchemy import select

from .models import AppSetting

KEYS = {"nodes": "metrics.observation.nodes", "certificates": "metrics.observation.certificates"}
MAX_AGE = {"nodes": timedelta(minutes=3), "certificates": timedelta(hours=6, minutes=10)}
COUNT_STATES = {
    "nodes": ("online", "offline", "disabled", "unknown"),
    "certificates": ("valid", "warning", "critical", "expired", "unknown"),
}
STATES = ("missing", "invalid", "stale", "pending", "disabled", "unconfigured", "failed", "partial", "ok")
COLLECTOR_STATES = frozenset(("pending", "disabled", "unconfigured", "failed", "partial", "ok"))


def utc(moment: datetime) -> datetime:
    return moment.astimezone(timezone.utc).replace(tzinfo=None) if moment.tzinfo else moment


def timestamp(value) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return utc(datetime.fromisoformat(value))
    except (ValueError, OverflowError):
        return None


@dataclass(frozen=True)
class Observation:
    state: str
    age: float = math.nan
    counts: dict[str, int] = field(default_factory=dict)
    minimum_days: int | None = None


def decode(raw: str | None, monitor: str, now: datetime) -> Observation:
    if raw is None:
        return Observation("missing")
    try:
        if not isinstance(raw, str) or len(raw) > 4096:
            return Observation("invalid")
        data = json.loads(raw)
        if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1:
            return Observation("invalid")
        checked = timestamp(data.get("checked_at"))
        state = data.get("state")
        if checked is None or state not in COLLECTOR_STATES:
            return Observation("invalid")
        age = (utc(now) - checked).total_seconds()
        if age < 0:
            return Observation("invalid")
        if age > MAX_AGE[monitor].total_seconds():
            return Observation("stale", age)
        if state not in {"ok", "partial"}:
            return Observation(state, age)
        counts = data.get("counts")
        if not isinstance(counts, dict) or set(counts) != set(COUNT_STATES[monitor]):
            return Observation("invalid", age)
        if any(type(n) is not int or not 0 <= n <= 1_000_000 for n in counts.values()):
            return Observation("invalid", age)
        if state == "ok" and counts["unknown"]:
            return Observation("invalid", age)
        days = data.get("minimum_days")
        if monitor == "certificates":
            known = sum(counts.values()) - counts["unknown"]
            if known and (type(days) is not int or not -365_000 <= days <= 365_000):
                return Observation("invalid", age)
            if not known and days is not None:
                return Observation("invalid", age)
        return Observation(state, age, counts, days)
    except (ValueError, TypeError, KeyError):
        return Observation("invalid")


async def read(db, monitor: str, now: datetime) -> Observation:
    raw = await db.scalar(select(AppSetting.value).where(AppSetting.key == KEYS[monitor]))
    return decode(raw, monitor, now)


async def record(db, monitor: str, checked_at: datetime, state: str, *, counts=None, minimum_days=None,
                 replace_equal: bool = False) -> bool:
    """Store a newer sample, returning whether accepted; explicit config writes may win equal timestamps."""
    checked_at = utc(checked_at)
    data = {"version": 1, "checked_at": checked_at.isoformat(), "state": state}
    if counts is not None:
        data["counts"] = {key: counts[key] for key in COUNT_STATES[monitor]}
    if monitor == "certificates" and minimum_days is not None:
        data["minimum_days"] = minimum_days
    raw = json.dumps(data, separators=(",", ":"), allow_nan=False)
    if decode(raw, monitor, checked_at).state == "invalid":
        raise ValueError("Invalid operational observation")
    if db.get_bind().dialect.name == "sqlite":
        from sqlalchemy.dialects.sqlite import insert
    else:
        from sqlalchemy.dialects.postgresql import insert
    key = KEYS[monitor]
    inserted = await db.scalar(insert(AppSetting).values(key=key, value=raw)
                               .on_conflict_do_nothing(index_elements=[AppSetting.key]).returning(AppSetting.key))
    if inserted is not None:
        return True
    row = await db.scalar(select(AppSetting).where(AppSetting.key == key).with_for_update().execution_options(populate_existing=True))
    try:
        previous = timestamp(json.loads(row.value).get("checked_at"))
    except (ValueError, AttributeError):
        previous = None
    if previous is None or previous < checked_at or (replace_equal and previous == checked_at):
        row.value = raw
        await db.flush()
        return True
    return False
