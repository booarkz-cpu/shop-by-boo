import csv
import io
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from aiogram.types import Message as TelegramMessage
from sqlalchemy import select

from app import bot
from app.models import Client, Message, Operator, Team, Ticket, now


HEADER = ['ID', 'Клиент', 'Тема', 'Статус', 'Оператор', 'Создано', 'Первый ответ', 'Закрыто', 'Оценка']
FORMULA_LIKE = [
    '\ufeff=1+1', '\ufeff+1+1', '\ufeff-1+1', '\ufeff@SUM(1,2)',
    '＝1+1', '＋1+1', '－1+1', '＠SUM(1,2)',
    '=1+1', '+1+1', '-1+1', '@SUM(1,2)',
    ' \x01\ufeff=1+1', '\u2003＋1+1', '\x00\t-1+1',
    '\tПривет', '\rПривет', '\nПривет', '\x00Привет',
    '=HYPERLINK("https://example.invalid","Луси, дом")',
]


async def receive_ticket(uid, full_name, subject):
    message = TelegramMessage.model_validate({
        'message_id': 1,
        'date': now(),
        'chat': {'id': uid, 'type': 'private'},
        'from': {'id': uid, 'is_bot': False, 'first_name': full_name},
        'text': subject,
    })
    return await bot.receive(message)


def report_rows(response):
    assert response.status_code == 200, response.text
    assert response.headers['content-type'].startswith('text/csv')
    assert response.headers['content-disposition'] == 'attachment; filename=report.csv'
    assert response.content.startswith(b'\xef\xbb\xbf')
    rows = list(csv.reader(io.StringIO(response.content.decode('utf-8-sig'), newline='')))
    assert rows[0] == HEADER
    assert all(len(row) == len(HEADER) for row in rows)
    return {int(row[0]): row for row in rows[1:]}


async def test_report_csv_guards_incoming_text_without_changing_records(env):
    tickets = {}
    for index, value in enumerate(FORMULA_LIKE):
        uid = 3000 + index
        tid = await receive_ticket(uid, value, value)
        tickets[tid] = (uid, value)
    async with env['session']() as session:
        operator = await session.get(Operator, env['oid'])
        operator.login = '\ufeff=operator'
        await session.commit()

    response = await env['client'].get('/reports?format=csv')
    rows = report_rows(response)
    assert set(rows) == set(tickets)
    for tid, (uid, value) in tickets.items():
        assert rows[tid][1:3] == ['\t' + value, '\t' + value], repr(value)
        assert rows[tid][4] == '\t\ufeff=operator'
        # A fresh database read must retain the original input, including controls.
        async with env['session']() as session:
            client = await session.get(Client, uid)
            ticket = await session.get(Ticket, tid)
            message = await session.scalar(select(Message).where(Message.ticket_id == tid))
            assert client.full_name == value
            assert (ticket.full_name, ticket.subject, message.text) == (value, value, value)
    async with env['session']() as session:
        assert (await session.get(Operator, env['oid'])).login == '\ufeff=operator'


async def test_report_csv_quotes_ordinary_cells_and_preserves_numbers_and_empty_fields(env):
    values = [
        'Анна Луси 🐾', 'Анна "Луси", клиент', 'Первый\nвторой\r\nтретий',
        'a;b\tc', 'Цена = 2+2', ' mail@example.invalid', ' \ufeffТекст',
        '00123', '1e10', "' =literal", '  Обычный текст  ',
    ]
    tickets = {await receive_ticket(4000 + index, value, value): value for index, value in enumerate(values)}
    rated = next(iter(tickets))
    async with env['session']() as session:
        ticket = await session.get(Ticket, rated)
        ticket.rating = 5
        await session.commit()

    response = await env['client'].get('/reports?format=csv')
    rows = report_rows(response)
    assert set(rows) == set(tickets)
    for tid, value in tickets.items():
        assert rows[tid][1:3] == [value, value]
        assert rows[tid][3:5] == ['Новое', 'admin']
        assert rows[tid][6:8] == ['', '']
        assert rows[tid][8] == ('5' if tid == rated else '')
    text = response.content.decode('utf-8-sig')
    assert text.startswith('"ID","Клиент","Тема","Статус","Оператор","Создано","Первый ответ","Закрыто","Оценка"\r\n')
    assert '"Анна ""Луси"", клиент"' in text
    # QUOTE_NONNUMERIC converts unquoted numeric cells to float: IDs and ratings
    # must instead be quoted strings, as required by the spreadsheet mitigation.
    quoted = list(csv.reader(io.StringIO(text, newline=''), quoting=csv.QUOTE_NONNUMERIC))
    assert all(isinstance(cell, str) for row in quoted for cell in row)


async def test_report_csv_keeps_date_filters_team_scope_and_role_checks(env):
    start = datetime(2026, 3, 16, tzinfo=timezone.utc)
    end = start + timedelta(days=1)
    times = {
        'before': start - timedelta(microseconds=1),
        'start': start,
        'last': end - timedelta(microseconds=1),
        'after': end,
        'private': start,
    }
    tickets = {label: await receive_ticket(5000 + index, label, label) for index, label in enumerate(times)}
    async with env['session']() as session:
        team = Team(name='Private', calendar={})
        session.add(team)
        await session.flush()
        for label, tid in tickets.items():
            ticket = await session.get(Ticket, tid)
            ticket.created_at = times[label]
            if label == 'private':
                ticket.team_id = team.id
        await session.commit()

    params = {'format': 'csv', 'date_from': '2026-03-16', 'date_to': '2026-03-16'}
    for role in ('admin', 'manager', 'auditor'):
        async with env['session']() as session:
            operator = await session.get(Operator, env['oid'])
            operator.role = role
            await session.commit()
        response = await env['client'].get('/reports', params=params)
        expected = {tickets['start'], tickets['last']}
        if role == 'admin':
            expected.add(tickets['private'])
        assert set(report_rows(response)) == expected, role
        if role != 'admin':
            assert 'private' not in response.text
    assert (await env['client'].get('/reports', params={**params, 'date_from': 'invalid'})).status_code == 400
    assert (await env['client'].get('/reports', params={**params, 'date_to': '2026-03-15'})).status_code == 400
    for role in ('operator', 'senior_operator', 'viewer'):
        async with env['session']() as session:
            operator = await session.get(Operator, env['oid'])
            operator.role = role
            await session.commit()
        response = await env['client'].get('/reports', params=params)
        assert response.status_code == 403, role
        assert 'private' not in response.text
    env['client'].cookies.clear()
    response = await env['client'].get('/reports', params=params)
    assert response.status_code == 303
    assert response.headers['location'] == '/login'
    assert 'private' not in response.text


def test_spreadsheet_cell_preserves_typed_values():
    from app.csv_export import spreadsheet_cell

    values = [None, False, True, 0, 5, -12, -1.5, Decimal('-2.50'), datetime(2026, 3, 16, tzinfo=timezone.utc)]
    for value in values:
        assert spreadsheet_cell(value) is value
