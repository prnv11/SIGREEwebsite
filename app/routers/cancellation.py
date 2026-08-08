"""
Cancellation workflow:
  customer requests -> PENDING -> secretary decides
    APPROVED -> refund issued, order CANCELLED
    REJECTED -> customer can escalate (after calling secretary) -> ESCALATED
                -> secretary makes final call -> APPROVED or REJECTED
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.database import get_pool
from app.auth import require_role
from app.email_service import notify_core_and_ec
from app.razorpay_client import refund_payment
from app.state_machine import validate_order_transition, validate_cancellation_transition

router = APIRouter(prefix="/cancellation", tags=["cancellation"])

NOTIFY_ROLES_QUERY = """
    SELECT email FROM position
    WHERE tenure_id = $1 AND email IS NOT NULL AND email != ''
"""


class CancellationRequestIn(BaseModel):
    order_id: int
    reason: str


class DecisionIn(BaseModel):
    approve: bool


@router.post("/request")
async def request_cancellation(payload: CancellationRequestIn):
    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            order = await conn.fetchrow(
                "SELECT * FROM customer_order WHERE id = $1", payload.order_id
            )
            if not order:
                raise HTTPException(404, "Order not found")

            event = await conn.fetchrow("SELECT * FROM event WHERE id = $1", order["event_id"])
            if not event["cancellation_allowed"]:
                raise HTTPException(400, "Cancellations are not allowed for this event")

            validate_order_transition(order["status"], "CANCEL_REQUESTED")

            existing = await conn.fetchrow(
                "SELECT * FROM cancellation_request WHERE order_id = $1 "
                "ORDER BY created_at DESC LIMIT 1",
                order["id"],
            )
            if existing and existing["status"] in ("PENDING", "ESCALATED"):
                raise HTTPException(400, "A cancellation request is already in progress")

            cr = await conn.fetchrow(
                """
                INSERT INTO cancellation_request (order_id, reason, status)
                VALUES ($1, $2, 'PENDING')
                RETURNING *
                """,
                order["id"], payload.reason,
            )
            await conn.execute(
                "UPDATE customer_order SET status = 'CANCEL_REQUESTED' WHERE id = $1",
                order["id"],
            )

            recipients = await conn.fetch(NOTIFY_ROLES_QUERY, event["tenure_id"])

    notify_core_and_ec(
        [r["email"] for r in recipients],
        f"Cancellation request — order #{order['id']}",
        f"Customer {order['customer_name']} requested cancellation.\nReason: {payload.reason}",
    )
    return dict(cr)


async def _apply_decision(conn, cr, approve: bool, decided_by_position_id: int | None):
    new_status = "APPROVED" if approve else "REJECTED"
    validate_cancellation_transition(cr["status"], new_status)

    order = await conn.fetchrow("SELECT * FROM customer_order WHERE id = $1", cr["order_id"])

    if approve:
        validate_order_transition(order["status"], "CANCELLED")
        payment = await conn.fetchrow(
            "SELECT * FROM payment_transaction WHERE order_id = $1 AND status = 'PAID'",
            order["id"],
        )
        if payment and payment["razorpay_payment_id"]:
            refund = refund_payment(payment["razorpay_payment_id"], float(order["total_amount"]))
            await conn.execute(
                """
                UPDATE payment_transaction
                SET status = 'REFUNDED', razorpay_refund_id = $1
                WHERE id = $2
                """,
                refund["id"], payment["id"],
            )
        await conn.execute("UPDATE customer_order SET status = 'CANCELLED' WHERE id = $1", order["id"])
    else:
        # rejected — order goes back to CONFIRMED (a rejected first pass) or
        # stays available for escalation (handled by /escalate endpoint)
        validate_order_transition(order["status"], "CONFIRMED")
        await conn.execute("UPDATE customer_order SET status = 'CONFIRMED' WHERE id = $1", order["id"])

    updated = await conn.fetchrow(
        """
        UPDATE cancellation_request
        SET status = $1, decided_by = $2, decided_at = now()
        WHERE id = $3
        RETURNING *
        """,
        new_status, decided_by_position_id, cr["id"],
    )
    return updated


@router.post("/{cancellation_id}/decide", dependencies=[Depends(require_role("SECRETARY"))])
async def decide_cancellation(cancellation_id: int, payload: DecisionIn, user: dict = Depends(require_role("SECRETARY"))):
    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            cr = await conn.fetchrow("SELECT * FROM cancellation_request WHERE id = $1", cancellation_id)
            if not cr:
                raise HTTPException(404, "Cancellation request not found")
            if cr["status"] not in ("PENDING", "ESCALATED"):
                raise HTTPException(400, f"Cannot decide a request in status {cr['status']}")
            updated = await _apply_decision(conn, cr, payload.approve, user["position_id"])
    return dict(updated)


@router.post("/{cancellation_id}/escalate")
async def escalate_cancellation(cancellation_id: int):
    """Customer calls this after they've called the secretary and still
    want to pursue the cancellation, following a first REJECTED decision."""
    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            cr = await conn.fetchrow("SELECT * FROM cancellation_request WHERE id = $1", cancellation_id)
            if not cr:
                raise HTTPException(404, "Cancellation request not found")
            validate_cancellation_transition(cr["status"], "ESCALATED")

            order = await conn.fetchrow("SELECT * FROM customer_order WHERE id = $1", cr["order_id"])
            validate_order_transition(order["status"], "CANCEL_REQUESTED")
            await conn.execute(
                "UPDATE customer_order SET status = 'CANCEL_REQUESTED' WHERE id = $1",
                order["id"],
            )

            updated = await conn.fetchrow(
                "UPDATE cancellation_request SET status = 'ESCALATED' WHERE id = $1 RETURNING *",
                cancellation_id,
            )
    return dict(updated)


@router.get("/{cancellation_id}")
async def get_cancellation(cancellation_id: int):
    pool = get_pool()
    async with pool.acquire() as conn:
        cr = await conn.fetchrow("SELECT * FROM cancellation_request WHERE id = $1", cancellation_id)
    if not cr:
        raise HTTPException(404, "Cancellation request not found")
    return dict(cr)
