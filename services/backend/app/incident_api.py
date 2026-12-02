"""Incident HTTP contract; legacy route names remain exported by enterprise_api."""
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from . import incidents
from .db import get_db
from .security import PERMISSIONS, require_permission

router = APIRouter(prefix="/api/admin/v41/incidents", tags=["incidents"])
Severity = Literal["low", "medium", "high", "critical"]
Phase = Literal["detected", "acknowledged", "investigating", "mitigated", "resolved", "postmortem"]
OperationKey = str


def audited(function):
    function.writes_audit = True
    return function


def nonblank(value):
    if not value.strip():
        raise ValueError("Must contain non-whitespace text")
    return value


class IncidentCreateIn(BaseModel):
    severity: Severity
    category: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=255)
    details: str = Field(default="", max_length=10000)
    owner_admin_id: int | None = Field(default=None, gt=0)
    impact: str | None = Field(default=None, max_length=10000)
    operation_key: OperationKey | None = Field(default=None, min_length=1, max_length=128, pattern=r"^[ -~]+$")
    _nonblank = field_validator("title", "category")(nonblank)


class CommandIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_version: int = Field(ge=1)
    expected_state_token: str = Field(pattern=r"^[0-9a-f]{64}$")
    operation_key: OperationKey = Field(min_length=1, max_length=128, pattern=r"^[ -~]+$")


class TransitionIn(CommandIn):
    phase: Phase
    note: str = Field(default="", max_length=10000)


class UpdateIn(CommandIn):
    severity: Severity = Field(default=None)
    title: str = Field(default=None, min_length=1, max_length=255)
    details: str = Field(default=None, max_length=10000)
    owner_admin_id: int | None = Field(default=None, gt=0)
    impact: str | None = Field(default=None, max_length=10000)
    _nonblank = field_validator("title")(nonblank)


class NoteIn(CommandIn):
    note: str = Field(min_length=1, max_length=10000)
    _nonblank = field_validator("note")(nonblank)


class PostmortemIn(CommandIn):
    postmortem: str = Field(max_length=10000)


class LinkIn(CommandIn):
    kind: Literal["ops_alert", "job", "audit_action"]
    source_ref: str = Field(min_length=1, max_length=255)


async def respond(db, request, awaitable):
    try:
        return await awaitable
    except incidents.IncidentError as exc:
        await db.rollback()
        language = incidents.pick_language(request.headers.get("accept-language") if request else None)
        return JSONResponse(exc.body(language), status_code=exc.status)


@router.get("")
async def v41_incidents(db: AsyncSession = Depends(get_db), admin=Depends(require_permission("ops.incidents"))):
    return await incidents.list_incidents(db)


@router.get("/metadata")
async def incident_metadata(db: AsyncSession = Depends(get_db), admin=Depends(require_permission("ops.incidents"))):
    permissions = PERMISSIONS.get(admin.role, set())
    return {"phases": list(incidents.PHASES), "severities": list(incidents.SEVERITIES),
            "owners": await incidents.owner_options(db), "current_admin_id": admin.id,
            "link_kinds": [kind for kind, permission in incidents.LINK_PERMISSIONS.items() if permission in permissions]}


@router.get("/{incident_id}")
async def incident_get(incident_id: int, request: Request, before_id: int | None = Query(None, ge=1),
                       limit: int = Query(50, ge=1, le=100), db: AsyncSession = Depends(get_db),
                       admin=Depends(require_permission("ops.incidents"))):
    return await respond(db, request, incidents.incident_detail(db, incident_id, before_id=before_id,
                         limit=limit, permissions=PERMISSIONS.get(admin.role, set())))


@router.post("")
@audited
async def v41_incident_create(payload: IncidentCreateIn, db: AsyncSession = Depends(get_db),
                              admin=Depends(require_permission("ops.incidents")), request: Request = None):
    return await respond(db, request, incidents.execute(db, incidents.Actor.admin(admin), "create", payload.model_dump()))


@router.post("/{incident_id}/transition")
@audited
async def incident_transition(incident_id: int, payload: TransitionIn, request: Request,
                               db: AsyncSession = Depends(get_db), admin=Depends(require_permission("ops.incidents"))):
    return await respond(db, request, incidents.execute(db, incidents.Actor.admin(admin), "transition",
                         payload.model_dump(), incident_id=incident_id))


@router.put("/{incident_id}")
@audited
async def incident_update(incident_id: int, payload: UpdateIn, request: Request,
                           db: AsyncSession = Depends(get_db), admin=Depends(require_permission("ops.incidents"))):
    return await respond(db, request, incidents.execute(db, incidents.Actor.admin(admin), "update",
                         payload.model_dump(exclude_unset=True), incident_id=incident_id))


@router.post("/{incident_id}/notes")
@audited
async def incident_note(incident_id: int, payload: NoteIn, request: Request,
                        db: AsyncSession = Depends(get_db), admin=Depends(require_permission("ops.incidents"))):
    return await respond(db, request, incidents.execute(db, incidents.Actor.admin(admin), "note",
                         payload.model_dump(), incident_id=incident_id))


@router.put("/{incident_id}/postmortem")
@audited
async def incident_postmortem(incident_id: int, payload: PostmortemIn, request: Request,
                              db: AsyncSession = Depends(get_db), admin=Depends(require_permission("ops.incidents"))):
    return await respond(db, request, incidents.execute(db, incidents.Actor.admin(admin), "postmortem",
                         payload.model_dump(), incident_id=incident_id))


@router.post("/{incident_id}/links")
@audited
async def incident_link(incident_id: int, payload: LinkIn, request: Request,
                        db: AsyncSession = Depends(get_db), admin=Depends(require_permission("ops.incidents"))):
    return await respond(db, request, incidents.execute(db, incidents.Actor.admin(admin), "link",
                         payload.model_dump(), incident_id=incident_id))


@router.post("/{incident_id}/links/{link_id}/remove")
@audited
async def incident_unlink(incident_id: int, link_id: int, payload: CommandIn, request: Request,
                          db: AsyncSession = Depends(get_db), admin=Depends(require_permission("ops.incidents"))):
    return await respond(db, request, incidents.execute(db, incidents.Actor.admin(admin), "unlink",
                         payload.model_dump(), incident_id=incident_id, link_id=link_id))


@router.post("/{incident_id}/resolve")
@audited
async def v41_incident_resolve(incident_id: int, db: AsyncSession = Depends(get_db),
                               admin=Depends(require_permission("ops.incidents")), request: Request = None):
    async def resolve():
        await incidents.legacy_resolve(db, incident_id, incidents.Actor.admin(admin))
        return {"ok": True}
    return await respond(db, request, resolve())
