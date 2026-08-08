"""
Database connection pool. Raw SQL via asyncpg — no ORM.
Every query in this project is written by hand as SQL text.
"""
import os
import asyncpg

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://sigree_user:sigree_pass@localhost:5432/sigree"
)

_pool: asyncpg.Pool | None = None


async def connect_db() -> None:
    global _pool
    _pool = await asyncpg.create_pool(dsn=DATABASE_URL, min_size=1, max_size=10)


async def disconnect_db() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()


def get_pool() -> asyncpg.Pool:
    if _pool is None:
        raise RuntimeError("Database pool not initialised. Call connect_db() first.")
    return _pool
