from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.database import get_pool
from app.auth import require_role

router = APIRouter(prefix="/menu", tags=["menu"])

MANAGE_ROLES = ("SECRETARY", "ASEC1", "ASEC2", "KITCHEN_LEAD")


class MenuItemCreate(BaseModel):
    event_id: int
    name: str
    price: float
    description: str | None = None


@router.post("", dependencies=[Depends(require_role(*MANAGE_ROLES))])
async def create_menu_item(payload: MenuItemCreate):
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO menu_item (event_id, name, price, description)
            VALUES ($1, $2, $3, $4)
            RETURNING *
            """,
            payload.event_id, payload.name, payload.price, payload.description,
        )
    return dict(row)


@router.get("/event/{event_id}")
async def list_menu_for_event(event_id: int):
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT * FROM menu_item WHERE event_id = $1", event_id
        )
    return [dict(r) for r in rows]


@router.delete("/{item_id}", dependencies=[Depends(require_role(*MANAGE_ROLES))])
async def delete_menu_item(item_id: int):
    pool = get_pool()
    async with pool.acquire() as conn:
        result = await conn.execute("DELETE FROM menu_item WHERE id = $1", item_id)
    if result == "DELETE 0":
        raise HTTPException(404, "Menu item not found")
    return {"deleted": True}
