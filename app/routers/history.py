"""Public, read-only history of every past tenure and its core/EC."""
from fastapi import APIRouter

from app.database import get_pool

router = APIRouter(prefix="/history", tags=["history"])


@router.get("")
async def full_history():
    pool = get_pool()
    async with pool.acquire() as conn:
        tenures = await conn.fetch(
            "SELECT id, label, start_date, end_date, status FROM tenure ORDER BY start_date"
        )
        result = []
        for t in tenures:
            positions = await conn.fetch(
                "SELECT role_name, member_name FROM position WHERE tenure_id = $1",
                t["id"],
            )
            result.append({**dict(t), "positions": [dict(p) for p in positions]})
    return result
