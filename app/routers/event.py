from datetime import date, datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.database import get_pool
from app.auth import require_role

router = APIRouter(prefix="/event", tags=["event"])

MANAGE_ROLES = ("SECRETARY", "ASEC1", "ASEC2", "KITCHEN_LEAD", "LOGISTICS_LEAD")


class EventCreate(BaseModel):
    tenure_id: int
    name: str
    event_date: date
    order_deadline: datetime
    cancellation_allowed: bool = True
    color_theme: str | None = None
    design_notes: str | None = None


@router.post("", dependencies=[Depends(require_role(*MANAGE_ROLES))])
async def create_event(payload: EventCreate):
    if payload.order_deadline.date() >= payload.event_date:
        raise HTTPException(400, "order_deadline must be before event_date")

    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO event (tenure_id, name, event_date, order_deadline,
                                cancellation_allowed, color_theme, design_notes)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING *
            """,
            payload.tenure_id, payload.name, payload.event_date,
            payload.order_deadline, payload.cancellation_allowed,
            payload.color_theme, payload.design_notes,
        )
    return dict(row)


@router.get("")
async def list_events(tenure_id: int | None = None):
    pool = get_pool()
    async with pool.acquire() as conn:
        if tenure_id:
            rows = await conn.fetch(
                "SELECT * FROM event WHERE tenure_id = $1 ORDER BY event_date", tenure_id
            )
        else:
            rows = await conn.fetch("SELECT * FROM event ORDER BY event_date DESC")
    return [dict(r) for r in rows]


@router.get("/{event_id}")
async def get_event(event_id: int):
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM event WHERE id = $1", event_id)
    if not row:
        raise HTTPException(404, "Event not found")
    return dict(row)
