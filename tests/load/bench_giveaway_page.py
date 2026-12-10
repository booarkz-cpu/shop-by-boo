"""Run explicitly against a disposable PostgreSQL via AUDIT_TEST_DATABASE_URL."""
from datetime import datetime, timedelta
import statistics
import time

import pytest
from fastapi import Response
from sqlalchemy import select

from app import giveaways, main
from app.models import Giveaway, GiveawayEntry
from test_giveaways import database, request


async def baseline(request, response, after, db):
    """Two-query reader from 707847b3401ad3e656e4d898261dda472a8e3e4c."""
    user = await main.user_from_token(request, db)
    response.headers['Cache-Control'] = 'private, no-store'
    rows = (await db.scalars(select(Giveaway).where(
        Giveaway.state != 'draft', Giveaway.id > after
    ).order_by(Giveaway.id).limit(51))).all()
    own = (await db.scalars(select(GiveawayEntry).where(
        GiveawayEntry.user_id == user.id,
        GiveawayEntry.giveaway_id.in_([row.id for row in rows]),
    ))).all()
    entries = {entry.giveaway_id: entry for entry in own}
    return {'items': [giveaways.public(row, entries.get(row.id)) for row in rows[:50]],
            'next_after': rows[49].id if len(rows) > 50 else None}


@pytest.mark.asyncio
async def test_page_latency(database):
    if database.bind.dialect.name != 'postgresql':
        pytest.skip('Benchmark uses PostgreSQL')
    now = datetime.utcnow()
    rows = [Giveaway(title='Wheel', kind='wheel', state='published', currency='RUB',
                     starts_at=now - timedelta(days=1), ends_at=now + timedelta(days=1),
                     max_entries=100, winners_count=1, prizes=[{'amount':'5.00','weight':1}],
                     budget_limit=500) for _ in range(100)]
    database.add_all(rows)
    await database.flush()
    for i, row in enumerate(rows):
        owners = (1, 2) if i % 2 == 0 else (2,)
        for user_id in owners:
            database.add(GiveawayEntry(giveaway_id=row.id, user_id=user_id, outcome='won',
                                       reward_amount=5, prize_index=0))
    await database.commit()

    for label, after in [('full', 0), ('empty', rows[-1].id)]:
        durations = {'before': [], 'after': []}
        for pair in range(110):
            readers = [('before', baseline), ('after', giveaways.customer_list)]
            if pair % 2:
                readers.reverse()
            outputs = []
            for name, reader in readers:
                req, res = request(), Response()
                start = time.perf_counter_ns()
                outputs.append(await reader(req, res, after, database))
                elapsed = (time.perf_counter_ns() - start) / 1e6
                if pair >= 10:
                    durations[name].append(elapsed)
            assert outputs[0] == outputs[1]
        for name, values in durations.items():
            print(f'{label} {name} n={len(values)} median_ms={statistics.median(values):.3f} '
                  f'p95_ms={sorted(values)[94]:.3f}')
