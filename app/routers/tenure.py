"""
Tenure and position management.

Business rule: when a new tenure is created, the SECRETARY position must be
filled before any other position can be saved. Enforced here, not just in
the frontend, since this is the one rule that must never be bypassable.
"""
from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.database import get_pool
from app.auth import require_role

router = APIRouter(prefix="/tenure", tags=["tenure"])

VALID_ROLES = {
    "SECRETARY", "ASEC1", "ASEC2", "TREASURER",
    "FRESHMAN_COORDINATOR", "CLUB_ADVISOR",
    "KITCHEN_LEAD", "MARKETING_LEAD", "LOGISTICS_LEAD",
    "DESIGN_LEAD", "DECOR_LEAD", "SPONSORSHIP_LEAD",
}


class TenureCreate(BaseModel):
    label: str
    start_date: date
    end_date: date


class PositionUpsert(BaseModel):
    tenure_id: int
    role_name: str
    member_name: str | None = None
    phone: str | None = None
    email: str | None = None


@router.post("")
async def create_tenure(payload: TenureCreate):
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO tenure (label, start_date, end_date, status)
            VALUES ($1, $2, $3, 'ACTIVE')
            RETURNING id, label, start_date, end_date, status
            """,
            payload.label, payload.start_date, payload.end_date,
        )
    return dict(row)


@router.get("")
async def list_tenures():
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, label, start_date, end_date, status FROM tenure ORDER BY start_date DESC"
        )
    return [dict(r) for r in rows]


@router.get("/{tenure_id}/positions")
async def list_positions(tenure_id: int):
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, role_name, member_name, phone, email FROM position WHERE tenure_id = $1",
            tenure_id,
        )
    return [dict(r) for r in rows]


@router.put("/position")
async def upsert_position(payload: PositionUpsert):
    if payload.role_name not in VALID_ROLES:
        raise HTTPException(400, f"Invalid role_name: {payload.role_name}")

    pool = get_pool()
    async with pool.acquire() as conn:
        if payload.role_name != "SECRETARY":
            secretary = await conn.fetchrow(
                """
                SELECT member_name FROM position
                WHERE tenure_id = $1 AND role_name = 'SECRETARY'
                """,
                payload.tenure_id,
            )
            if secretary is None or not secretary["member_name"]:
                raise HTTPException(
                    400,
                    "Secretary must be set before any other position in this tenure.",
                )

        row = await conn.fetchrow(
            """
            INSERT INTO position (tenure_id, role_name, member_name, phone, email)
            VALUES ($1, $2, $3, $4, $5)
            ON CONFLICT (tenure_id, role_name)
            DO UPDATE SET member_name = $3, phone = $4, email = $5
            RETURNING id, tenure_id, role_name, member_name, phone, email
            """,
            payload.tenure_id, payload.role_name,
            payload.member_name, payload.phone, payload.email,
        )
    return dict(row)


class PayoutAccountIn(BaseModel):
    tenure_id: int
    account_holder_name: str
    account_number: str
    ifsc: str


@router.put("/payout-account", dependencies=[Depends(require_role("SECRETARY"))])
async def set_payout_account(payload: PayoutAccountIn, user: dict = Depends(require_role("SECRETARY"))):
    if user["tenure_id"] != payload.tenure_id:
        raise HTTPException(403, "Can only set payout details for your own tenure")

    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            row = await conn.fetchrow(
                """
                INSERT INTO payout_account (tenure_id, account_holder_name, account_number, ifsc)
                VALUES ($1, $2, $3, $4)
                ON CONFLICT (tenure_id)
                DO UPDATE SET account_holder_name = $2, account_number = $3,
                              ifsc = $4, updated_at = now()
                RETURNING id, tenure_id, account_holder_name, ifsc, updated_at
                """,
                payload.tenure_id, payload.account_holder_name,
                payload.account_number, payload.ifsc,
            )
            await conn.execute(
                "UPDATE tenure SET needs_payout_update = false WHERE id = $1",
                payload.tenure_id,
            )
    return dict(row)


@router.post("/{tenure_id}/reactivate", dependencies=[Depends(require_role("OWNER"))])
async def reactivate_tenure(tenure_id: int):
    """Manual, owner-gated reactivation after dormancy — by design not
    automatic. See app/scheduler.py for why."""
    pool = get_pool()
    async with pool.acquire() as conn:
        tenure = await conn.fetchrow("SELECT * FROM tenure WHERE id = $1", tenure_id)
        if not tenure:
            raise HTTPException(404, "Tenure not found")
        if tenure["status"] != "DORMANT":
            raise HTTPException(400, f"Tenure is {tenure['status']}, not DORMANT")
        row = await conn.fetchrow(
            "UPDATE tenure SET status = 'ACTIVE' WHERE id = $1 RETURNING *",
            tenure_id,
        )
    return dict(row)
