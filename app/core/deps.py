from typing import Annotated
from fastapi import Header
from app.core.exceptions import ForbiddenError


VALID_ROLES = {"manager", "courier", "client", "recipient"}


def require_role(*allowed_roles: str):
    def dependency(
        x_role: Annotated[str | None, Header(alias="X-Role")] = None,
        x_user_id: Annotated[int | None, Header(alias="X-User-Id")] = None,
    ) -> dict:
        if not x_role or x_role not in VALID_ROLES:
            raise ForbiddenError("Rôle manquant ou invalide.")
        if allowed_roles and x_role not in allowed_roles:
            raise ForbiddenError("Vous n'avez pas les droits pour cette opération.")
        return {"role": x_role, "user_id": x_user_id}

    return dependency