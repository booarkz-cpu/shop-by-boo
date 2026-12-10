"""Run explicitly against a disposable PostgreSQL via AUDIT_TEST_DATABASE_URL."""
import statistics
import time

import pytest
from fastapi import Response
from sqlalchemy import select

from app import main, surveys
from app.models import Survey, SurveyResponse
from test_surveys import database, payload, request


async def baseline(request, response, after, db):
    """Two-query reader from 17862fb510426fa7b4e8eb9104fb0ae9453ad357."""
    user = await main.user_from_token(request, db)
    response.headers['Cache-Control'] = 'private, no-store'
    rows = (await db.scalars(select(Survey).where(
        Survey.state != 'draft', Survey.id > after
    ).order_by(Survey.id).limit(51))).all()
    own = (await db.scalars(select(SurveyResponse).where(
        SurveyResponse.user_id == user.id,
        SurveyResponse.survey_id.in_([row.id for row in rows]),
    ))).all()
    answers = {entry.survey_id: entry for entry in own}
    return {'items': [surveys.public(row, answers.get(row.id)) for row in rows[:50]],
            'next_after': rows[49].id if len(rows) > 50 else None}


@pytest.mark.asyncio
async def test_page_latency(database):
    if database.bind.dialect.name != 'postgresql':
        pytest.skip('Benchmark uses PostgreSQL')
    rows = [Survey(**payload().model_dump(), state='published', currency='RUB') for _ in range(100)]
    database.add_all(rows)
    await database.flush()
    for i, row in enumerate(rows):
        owners = (1, 2) if i % 2 == 0 else (2,)
        for user_id in owners:
            database.add(SurveyResponse(survey_id=row.id, user_id=user_id, answers=[{'choices': [user_id - 1]}],
                                        fingerprint='fixture', reward_amount=0, currency='RUB'))
    await database.commit()

    for label, after in [('full', 0), ('empty', rows[-1].id)]:
        durations = {'before': [], 'after': []}
        for pair in range(110):
            readers = [('before', baseline), ('after', surveys.customer_list)]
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
