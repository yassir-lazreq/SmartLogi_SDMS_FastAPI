"""Map user records to public authentication schemas."""

from app.modules.auth.models import User
from app.modules.auth.schemas import UserMe


def to_response(user: User) -> UserMe:
    """Convert an account record to its public profile."""
    return UserMe.model_validate(user)
