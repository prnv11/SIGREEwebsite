"""
Login + credential issuance. Only the Secretary can issue logins for other
positions (via set-credential) — this is how each new tenure's core/EC
actually get accounts.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

import os

from app.database import get_pool
from app.auth import (
    hash_password, verify_password, create_access_token, require_role,
)

router = APIRouter(prefix="/auth", tags=["auth"])

OWNER_PASSWORD = os.getenv("OWNER_PASSWORD")  # set this in .env, not committed


class LoginIn(BaseModel):
    email: str
    password: str


class OwnerLoginIn(BaseModel):
    password: str


class SetCredentialIn(BaseModel):
    position_id: int
    email: str
    password: str


@router.post("/login")
async def login(payload: LoginIn):
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT c.password_hash, p.id AS position_id, p.tenure_id, p.role_name
            FROM credential c
            JOIN position p ON p.id = c.position_id
            WHERE c.email = $1
            """,
            payload.email,
        )
        if not row or not verify_password(payload.password, row["password_hash"]):
            raise HTTPException(401, "Invalid email or password")

        tenure = await conn.fetchrow("SELECT status FROM tenure WHERE id = $1", row["tenure_id"])
        if tenure["status"] != "ACTIVE":
            raise HTTPException(403, "This tenure is not active")

    token = create_access_token(row["position_id"], row["tenure_id"], row["role_name"])
    return {"access_token": token, "token_type": "bearer", "role_name": row["role_name"]}


@router.post("/owner-login")
async def owner_login(payload: OwnerLoginIn):
    """Site-owner bootstrap login — used only for dormancy reactivation.
    Not a `position`-backed account, hence the separate path."""
    if not OWNER_PASSWORD or payload.password != OWNER_PASSWORD:
        raise HTTPException(401, "Invalid owner password")
    token = create_access_token(position_id=0, tenure_id=0, role_name="OWNER")
    return {"access_token": token, "token_type": "bearer", "role_name": "OWNER"}


@router.post("/set-credential", dependencies=[Depends(require_role("SECRETARY"))])
async def set_credential(payload: SetCredentialIn):
    pool = get_pool()
    async with pool.acquire() as conn:
        position = await conn.fetchrow("SELECT * FROM position WHERE id = $1", payload.position_id)
        if not position:
            raise HTTPException(404, "Position not found")

        password_hash = hash_password(payload.password)
        row = await conn.fetchrow(
            """
            INSERT INTO credential (position_id, email, password_hash)
            VALUES ($1, $2, $3)
            ON CONFLICT (position_id) DO UPDATE SET email = $2, password_hash = $3
            RETURNING id, position_id, email
            """,
            payload.position_id, payload.email, password_hash,
        )
    return dict(row)
