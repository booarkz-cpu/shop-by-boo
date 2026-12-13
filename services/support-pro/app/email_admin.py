"""Operator UI of the email channel: status page, erasure and history transfer."""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select

from . import db, web
from . import email_channel
from .models import ChannelIdentity, Client, EmailLink, Ticket

router = APIRouter()


@router.get('/email')
async def email_page(request: Request, op=Depends(web.admin)):
    async with db.Session() as s:
        info = await email_channel.status(s)
        recent = (await s.scalars(select(Ticket).where(Ticket.channel == email_channel.CHANNEL).order_by(Ticket.id.desc()).limit(20))).all()
    return await web.render(request, 'email.html', op, info=info, recent=recent)


@router.post('/client/{uid}/email/erase')
async def erase(request: Request, uid: int, op=Depends(web.admin)):
    data = await web.form_data(request)
    if data.get('confirm') != 'erase':
        raise HTTPException(400, 'Подтвердите удаление данных клиента')
    async with db.Session() as s:
        client = await s.scalar(select(Client).where(Client.telegram_user_id == uid).with_for_update())
        if not client:
            raise HTTPException(404, 'Клиент не найден')
        if not await s.scalar(select(ChannelIdentity.id).where(ChannelIdentity.client_id == uid, ChannelIdentity.channel == email_channel.CHANNEL)):
            raise HTTPException(400, 'У клиента нет email-канала')
        count = await email_channel.erase_client(s, client)
        web.audit(s, op, f'email data erased for client {uid}: {count} tickets')
        await s.commit()
    return web.redirect(f'/client/{uid}')


@router.post('/client/{uid}/email/link')
async def link(request: Request, uid: int, op=Depends(web.admin)):
    data = await web.form_data(request)
    target_id = web.int_field(data, 'target', 0)
    async with db.Session() as s:
        source = await s.scalar(select(Client).where(Client.telegram_user_id == uid).with_for_update())
        target = await s.scalar(select(Client).where(Client.telegram_user_id == target_id).with_for_update())
        if not source or not target:
            raise HTTPException(404, 'Клиент не найден')
        try:
            moved = await email_channel.link_client(s, source, target)
        except ValueError as exc:
            raise HTTPException(400, str(exc))
        web.audit(s, op, f'email client {uid} linked to {target_id}: {moved} tickets moved')
        await s.commit()
    return web.redirect(f'/client/{target_id}')


async def context_for_client(s, uid: int) -> list:
    return (await s.scalars(select(ChannelIdentity).where(ChannelIdentity.client_id == uid).order_by(ChannelIdentity.id))).all()


async def context_for_ticket(s, ticket) -> dict | None:
    if ticket.channel != email_channel.CHANNEL:
        return None
    identity = await s.scalar(select(ChannelIdentity).where(ChannelIdentity.client_id == ticket.telegram_user_id, ChannelIdentity.channel == email_channel.CHANNEL))
    last_in = await s.scalar(select(EmailLink).where(EmailLink.ticket_id == ticket.id, EmailLink.direction == 'in').order_by(EmailLink.id.desc()).limit(1))
    return {'address': identity.address if identity else '', 'auth': last_in.auth if last_in else 'none', 'outbound': email_channel.sending_enabled()}
