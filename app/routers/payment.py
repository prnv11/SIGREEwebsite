"""
Razorpay checkout integration: create an order for checkout.js, then verify
the signature the client gets back before marking the order CONFIRMED.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.database import get_pool
from app.razorpay_client import create_order as rzp_create_order, verify_payment_signature

router = APIRouter(prefix="/payment", tags=["payment"])


class CreatePaymentOrder(BaseModel):
    order_id: int


class VerifyPayment(BaseModel):
    order_id: int
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


@router.post("/create-order")
async def create_payment_order(payload: CreatePaymentOrder):
    pool = get_pool()
    async with pool.acquire() as conn:
        order = await conn.fetchrow(
            "SELECT * FROM customer_order WHERE id = $1", payload.order_id
        )
        if not order:
            raise HTTPException(404, "Order not found")
        if order["status"] != "PLACED":
            raise HTTPException(400, f"Order is not payable in status {order['status']}")

        rzp_order = rzp_create_order(
            amount_rupees=float(order["total_amount"]),
            receipt=f"order-{order['id']}",
        )

        await conn.execute(
            """
            INSERT INTO payment_transaction (order_id, razorpay_order_id, amount, status)
            VALUES ($1, $2, $3, 'PENDING')
            """,
            order["id"], rzp_order["id"], order["total_amount"],
        )

    return {
        "razorpay_order_id": rzp_order["id"],
        "amount": rzp_order["amount"],
        "currency": rzp_order["currency"],
    }


@router.post("/verify")
async def verify_payment(payload: VerifyPayment):
    if not verify_payment_signature(
        payload.razorpay_order_id, payload.razorpay_payment_id, payload.razorpay_signature
    ):
        raise HTTPException(400, "Payment signature verification failed")

    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            order = await conn.fetchrow(
                "SELECT * FROM customer_order WHERE id = $1", payload.order_id
            )
            if not order:
                raise HTTPException(404, "Order not found")
            if order["status"] != "PLACED":
                raise HTTPException(400, f"Cannot confirm payment for order in status {order['status']}")

            await conn.execute(
                """
                UPDATE payment_transaction
                SET razorpay_payment_id = $1, status = 'PAID'
                WHERE razorpay_order_id = $2
                """,
                payload.razorpay_payment_id, payload.razorpay_order_id,
            )
            await conn.execute(
                "UPDATE customer_order SET status = 'CONFIRMED' WHERE id = $1",
                payload.order_id,
            )

    return {"status": "CONFIRMED"}
