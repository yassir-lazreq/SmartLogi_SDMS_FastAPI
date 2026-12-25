"""Authentication workflows and account rules."""

import logging

from app.core.enums import Role
from app.core.exceptions import AuthError, ConflictError, NotFoundError
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.auth.mapper import to_response
from app.modules.auth.repository import UserRepository
from app.modules.auth.schemas import TokenResponse, UserMe, UserRegister
from app.modules.clients.models import Client

logger = logging.getLogger(__name__)


class AuthService:
    """Register users, authenticate credentials, and return user profiles."""

    def __init__(self, repo: UserRepository) -> None:
        self.repo = repo

    def register(self, data: UserRegister) -> UserMe:
        """Create a client account and linked business profile."""
        if self.repo.get_by_email(data.email):
            raise ConflictError(f"L'email {data.email} est déjà utilisé.")
        client = self.repo.get_client_by_email(data.email)
        if client is None:
            client = Client(
                email=data.email,
                first_name=data.first_name,
                last_name=data.last_name,
                phone=data.phone,
                address=data.address,
            )
        user = self.repo.create(
            email=data.email,
            hashed_password=hash_password(data.password),
            role=Role.CLIENT_EXPEDITEUR,
            client=client,
        )
        logger.info("User registered id=%s role=%s", user.id, user.role.value)
        return to_response(user)

    def login(self, email: str, password: str) -> TokenResponse:
        """Authenticate an active user and issue an access token."""
        user = self.repo.get_by_email(email)
        if user is None or not user.active or not verify_password(
            password, user.hashed_password
        ):
            raise AuthError()
        token = create_access_token(user.id, user.role.value)
        logger.info("User authenticated id=%s", user.id)
        return TokenResponse(access_token=token)

    def get_me(self, user_id: int) -> UserMe:
        """Return the profile for the current user."""
        user = self.repo.get_by_id(user_id)
        if user is None or not user.active:
            raise NotFoundError(f"Utilisateur {user_id} introuvable.")
        return to_response(user)

