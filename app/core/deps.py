from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.enums import Role
from app.core.exceptions import AuthError, ForbiddenError
from app.core.security import decode_access_token
from app.modules.auth.models import User
from app.modules.auth.repository import UserRepository

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
    ],
    db: Session = Depends(get_db),
) -> User:
    """Resolve and validate the active user from a signed bearer token."""
    if credentials is None:
        raise AuthError()
    try:
        payload = decode_access_token(credentials.credentials)
        subject = payload.get("sub")
        role = payload.get("role")
        user_id = int(subject)
    except (JWTError, TypeError, ValueError):
        raise AuthError() from None

    user = UserRepository(db).get_by_id(user_id)
    if user is None or not user.active or role != user.role.value:
        raise AuthError()
    return user


def require_roles(*allowed_roles: Role | str):
    """Require an authenticated user whose persisted role is allowed."""

    def dependency(
        current_user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if current_user.role not in allowed_roles:
            raise ForbiddenError()
        return current_user

    return dependency


def require_role(*allowed_roles: Role | str):
    """Backward-compatible name for JWT-backed role authorization."""
    return require_roles(*allowed_roles)