"""Login and role checks used by the API routes."""

from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from config.security import decode_access_token
from models.user import UserRole
from services import user_store

_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> dict:
    """The logged-in user's record. Returns 401 without a valid token.

    The account is read on every request, so a deleted user or a changed role
    takes effect at once instead of when the token expires.
    """
    payload = decode_access_token(credentials.credentials) if credentials else None
    user = await user_store.find_by_id(payload["sub"]) if payload else None
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Please log in again",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_role(role: UserRole):
    """Allows only users with this role. Returns 403 for everyone else."""

    async def check_role(user: dict = Depends(get_current_user)) -> dict:
        if user["role"] != role.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Only {role.value}s can use this feature",
            )
        return user

    return check_role


require_farmer = require_role(UserRole.farmer)
require_broker = require_role(UserRole.broker)
