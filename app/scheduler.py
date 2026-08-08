"""
Background jobs: tenure reminder + dormancy detection.

Runs daily. For each ACTIVE tenure:
  - 7 days before end_date: email the Secretary a mandatory-renewal reminder
    (once — tracked via reminder_sent).
  - After end_date, if no newer tenure has been created: mark this tenure
    DORMANT and email the Secretary + site owner.

Reactivation after dormancy is intentionally NOT automated here — per the
club's process, a new Secretary emails the Cultural Secretary and site
owner outside the system, and the owner flips it back using the
OWNER-role reactivate endpoint. That human step is a deliberate design
choice, not a missing feature.
"""
from datetime import date

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.database import get_pool
from app.email_service import send_email, OWNER_EMAIL

scheduler = AsyncIOScheduler()


async def check_tenure_dormancy() -> None:
    pool = get_pool()
    async with pool.acquire() as conn:
        active_tenures = await conn.fetch(
            "SELECT * FROM tenure WHERE status = 'ACTIVE'"
        )
        for t in active_tenures:
            today = date.today()
            days_to_end = (t["end_date"] - today).days

            secretary = await conn.fetchrow(
                """
                SELECT member_name, email FROM position
                WHERE tenure_id = $1 AND role_name = 'SECRETARY'
                """,
                t["id"],
            )
            secretary_email = secretary["email"] if secretary else None

            if 0 <= days_to_end <= 7 and not t["reminder_sent"]:
                send_email(
                    secretary_email,
                    "Sigree: tenure renewal required by end of month",
                    f"Tenure '{t['label']}' ends on {t['end_date']}. "
                    f"Please log in and start the new tenure before then, "
                    f"or the site will be marked dormant.",
                )
                await conn.execute(
                    "UPDATE tenure SET reminder_sent = true WHERE id = $1", t["id"]
                )

            elif today > t["end_date"]:
                newer_exists = await conn.fetchval(
                    "SELECT 1 FROM tenure WHERE start_date > $1 LIMIT 1",
                    t["end_date"],
                )
                if not newer_exists:
                    await conn.execute(
                        "UPDATE tenure SET status = 'DORMANT' WHERE id = $1", t["id"]
                    )
                    body = (
                        f"Tenure '{t['label']}' has ended with no new tenure "
                        f"started. The Sigree site is now marked dormant."
                    )
                    send_email(secretary_email, "Sigree: club marked dormant", body)
                    send_email(OWNER_EMAIL, "Sigree: club marked dormant", body)


def start_scheduler() -> None:
    scheduler.add_job(check_tenure_dormancy, "cron", hour=6, minute=0)
    scheduler.start()


def stop_scheduler() -> None:
    scheduler.shutdown(wait=False)
