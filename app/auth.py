"""
Auth: JWT-based, roles come from the `position` table via `credential`.

NOTE — read before going live with real money:
This is a functional baseline, not a hardened production auth system.
Before real use: move SECRET_KEY to a proper secrets manager (not .env in
git), add login rate-limiting, add refresh-token rotation, and add
audit logging on every role-gated action (approvals, refunds).
"""
import os
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from passlib.context import CryptContext

SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-only-change-me")
ALGORITHM = "HS256"
TOKEN_EXPIRE_HOURS = 12

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer_scheme = HTTPBearer()


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def create_access_token(position_id: int, tenure_id: int, role_name: str) -> str:
    payload = {
        "position_id": position_id,
        "tenure_id": tenure_id,
        "role_name": role_name,
        "exp": datetime.now(timezone.utc) + timedelta(hours=TOKEN_EXPIRE_HOURS),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")


async def get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> dict:
    return decode_token(creds.credentials)


def require_role(*allowed_roles: str):
    """FastAPI dependency: raises 403 unless the caller's role_name is allowed.
    Usage: Depends(require_role("SECRETARY"))
    "OWNER" is a special role_name reserved for the site owner (not stored
    in `position`), issued via a separate bootstrap token — see README.
    """
    async def checker(user: dict = Depends(get_current_user)) -> dict:
        if user["role_name"] not in allowed_roles:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                f"Requires one of roles: {', '.join(allowed_roles)}",
            )
        return user
    return checker
