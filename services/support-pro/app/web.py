"""HTTP dependencies shared by the console and its routers."""
from datetime import timedelta
from pathlib import Path

from fastapi import Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select

from .access import ROLES, scope
from .db import Session
from .models import AuditLog, LoginSession, Operator, Ticket, now
from .security import csrf, valid_csrf
from .services import DELIVERY, PRIORITIES, STATUSES
from .sla import utc
from .storage import MAX_BYTES

ROOT = Path(__file__).resolve().parent
tpl = Jinja2Templates(str(ROOT / 'templates'))
tpl.env.globals.update(statuses=STATUSES, priorities=PRIORITIES, delivery=DELIVERY)
tpl.env.filters['dt'] = lambda x: utc(x).strftime('%d.%m.%Y %H:%M UTC') if x else '—'


def redirect(path='/'):
    return RedirectResponse(path, status_code=303)


async def current_operator(request: Request):
    identity = request.session.get('operator', {})
    async with Session() as s:
        op = await s.get(Operator, identity.get('id', -1))
    if not op or not op.active or identity.get('version') != op.auth_version:
        raise HTTPException(303, headers={'Location': '/login'})
    async with Session() as s:
        sid = identity.get('sid')
        login_session = await s.get(LoginSession,sid) if sid else None
    if (not login_session or login_session.revoked or login_session.operator_id != op.id
            or utc(login_session.created_at) <= now() - timedelta(hours=8)):
        raise HTTPException(303, headers={'Location':'/login'})
    if op.role not in ROLES: raise HTTPException(403,'Неизвестная роль')
    if op.role != 'admin': scope.set((op.team_id,op.id))
    if request.method not in ('GET','HEAD','OPTIONS') and op.role in ('viewer','auditor'):
        if not (request.url.path.endswith('/read') or request.url.path.startswith('/sessions/')):
            raise HTTPException(403,'Роль разрешает только чтение')
    if (request.query_params.get('format') == 'csv' or 'export' in request.url.path) and op.role not in ('admin','manager','auditor'):
        raise HTTPException(403,'Экспорт запрещён для этой роли')
    return op


async def admin(request: Request, op=Depends(current_operator)):
    allowed = op.role == 'admin' or (request.method == 'GET' and op.role in ('manager','auditor') and request.url.path in ('/reports','/audit'))
    if not allowed:
        raise HTTPException(403, 'Нужны права администратора')
    return op


async def form_data(request):
    data = await request.form(max_files=1, max_fields=100, max_part_size=MAX_BYTES)
    if not valid_csrf(request.session, data.get('csrf_token')):
        raise HTTPException(403, 'Сессия формы истекла. Обновите страницу.')
    return data


def text_field(data, name, max_len, required=False, trim=True):
    value = str(data.get(name, ''))
    if trim:
        value = value.strip()
    if len(value) > max_len or (required and not value):
        raise HTTPException(400, f'Некорректное поле: {name}')
    return value


def int_field(data, name, default=0):
    try:
        return int(data.get(name, default) or default)
    except (TypeError, ValueError):
        raise HTTPException(400, f'Некорректное число: {name}')


async def render(request, name, op=None, **context):
    page_key = name.removesuffix('.html')
    page_title = {'dashboard': 'Обращения', 'ticket': 'Карточка обращения', 'client': 'Карточка клиента',
                  'reports': 'Аналитика', 'catalog': 'База ответов', 'knowledge': 'База знаний', 'calls': 'Обратные звонки', 'operators': 'Команда',
                  'settings': 'SLA и распределение', 'rules': 'Автоматизация', 'webhooks': 'Интеграции', 'audit': 'Журнал действий',
                  'login': 'Вход', 'twofa': 'Настройка 2FA', 'email': 'Email-канал', 'helpdesk': 'Внешний helpdesk'}.get(page_key, 'Support Pro')
    return tpl.TemplateResponse(request=request, name=name, context={
        'op': op, 'csrf': csrf(request.session), 'page_key': page_key, 'page_title': page_title, **context})


def audit(s, op, action):
    s.add(AuditLog(operator_id=op.id, action=action[:255]))


async def ticket_get(s, tid, lock=False):
    query = select(Ticket).where(Ticket.id == tid)
    ticket = await s.scalar(query.with_for_update() if lock else query)
    if not ticket:
        raise HTTPException(404, 'Обращение не найдено')
    return ticket
