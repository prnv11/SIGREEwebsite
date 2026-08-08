"""
Public order placement + club-facing order views and the live dish tally.
"""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.database import get_pool
from app.auth import require_role

router = APIRouter(prefix="/order", tags=["order"])

VIEW_ROLES = (
    "SECRETARY", "ASEC1", "ASEC2", "TREASURER", "FRESHMAN_COORDINATOR",
    "CLUB_ADVISOR", "KITCHEN_LEAD", "MARKETING_LEAD", "LOGISTICS_LEAD",
    "DESIGN_LEAD", "DECOR_LEAD", "SPONSORSHIP_LEAD",
)


class OrderItemIn(BaseModel):
    menu_item_id: int
    quantity: int


class OrderCreate(BaseModel):
    event_id: int
    customer_name: str
    customer_id: str
    customer_phone: str
    items: list[OrderItemIn]


@router.post("")
async def create_order(payload: OrderCreate):
    if not payload.items:
        raise HTTPException(400, "Order must contain at least one item")

    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            event = await conn.fetchrow("SELECT * FROM event WHERE id = $1", payload.event_id)
            if not event:
                raise HTTPException(404, "Event not found")

            if datetime.now(timezone.utc) > event["order_deadline"]:
                raise HTTPException(400, "Order deadline has passed for this event")

            tenure = await conn.fetchrow("SELECT * FROM tenure WHERE id = $1", event["tenure_id"])
            if tenure["needs_payout_update"]:
                raise HTTPException(
                    400,
                    "This club's payout details aren't set up yet — ordering is "
                    "temporarily disabled. Please try again shortly.",
                )

            total = 0.0
            item_rows = []
            for item in payload.items:
                menu_item = await conn.fetchrow(
                    "SELECT * FROM menu_item WHERE id = $1 AND event_id = $2",
                    item.menu_item_id, payload.event_id,
                )
                if not menu_item:
                    raise HTTPException(400, f"Menu item {item.menu_item_id} not valid for this event")
                total += float(menu_item["price"]) * item.quantity
                item_rows.append((menu_item["id"], item.quantity))

            order = await conn.fetchrow(
                """
                INSERT INTO customer_order
                    (event_id, customer_name, customer_id, customer_phone, status, total_amount)
                VALUES ($1, $2, $3, $4, 'PLACED', $5)
                RETURNING *
                """,
                payload.event_id, payload.customer_name, payload.customer_id,
                payload.customer_phone, total,
            )

            for menu_item_id, qty in item_rows:
                await conn.execute(
                    "INSERT INTO order_item (order_id, menu_item_id, quantity) VALUES ($1, $2, $3)",
                    order["id"], menu_item_id, qty,
                )

    return dict(order)


@router.get("/{order_id}")
async def get_order(order_id: int):
    pool = get_pool()
    async with pool.acquire() as conn:
        order = await conn.fetchrow("SELECT * FROM customer_order WHERE id = $1", order_id)
        if not order:
            raise HTTPException(404, "Order not found")
        items = await conn.fetch(
            """
            SELECT oi.quantity, mi.name, mi.price
            FROM order_item oi JOIN menu_item mi ON mi.id = oi.menu_item_id
            WHERE oi.order_id = $1
            """,
            order_id,
        )
    return {**dict(order), "items": [dict(i) for i in items]}


@router.get("/event/{event_id}/all", dependencies=[Depends(require_role(*VIEW_ROLES))])
async def list_orders_for_event(event_id: int):
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT * FROM customer_order WHERE event_id = $1 ORDER BY created_at DESC",
            event_id,
        )
    return [dict(r) for r in rows]


@router.get("/event/{event_id}/tally", dependencies=[Depends(require_role(*VIEW_ROLES))])
async def dish_tally(event_id: int):
    """Live count of how many of each dish have been ordered — what the
    kitchen team actually needs. Single grouped query, O(n) over order_items."""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT mi.name, SUM(oi.quantity) AS total_quantity
            FROM order_item oi
            JOIN menu_item mi ON mi.id = oi.menu_item_id
            JOIN customer_order co ON co.id = oi.order_id
            WHERE co.event_id = $1 AND co.status IN ('PLACED', 'CONFIRMED')
            GROUP BY mi.name
            ORDER BY total_quantity DESC
            """,
            event_id,
        )
    return [dict(r) for r in rows]
