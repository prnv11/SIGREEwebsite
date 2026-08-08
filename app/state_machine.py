"""
Explicit state machines for order and cancellation lifecycles.
Every status change in the app must go through validate_transition() —
no status is ever set by direct assignment elsewhere.
"""
from fastapi import HTTPException

ORDER_TRANSITIONS = {
    "PLACED": {"CONFIRMED", "CANCELLED"},          # CANCELLED here = payment failed
    "CONFIRMED": {"CANCEL_REQUESTED"},
    "CANCEL_REQUESTED": {"CONFIRMED", "CANCELLED"}, # back to CONFIRMED if rejected
    "CANCELLED": set(),
}

CANCELLATION_TRANSITIONS = {
    "PENDING": {"APPROVED", "REJECTED"},
    "REJECTED": {"ESCALATED"},
    "ESCALATED": {"APPROVED", "REJECTED"},
    "APPROVED": set(),
}


def validate_transition(machine: dict, current: str, new: str) -> None:
    allowed = machine.get(current, set())
    if new not in allowed:
        raise HTTPException(
            400,
            f"Invalid transition: {current} -> {new}. Allowed: {sorted(allowed) or 'none'}",
        )


def validate_order_transition(current: str, new: str) -> None:
    validate_transition(ORDER_TRANSITIONS, current, new)


def validate_cancellation_transition(current: str, new: str) -> None:
    validate_transition(CANCELLATION_TRANSITIONS, current, new)
