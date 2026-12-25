"""HTTP endpoints for user registration, login, and identity."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.modules.auth.mapper import to_response
from app.modules.auth.models import User
from app.modules.auth.repository import UserRepository
from app.modules.auth.schemas import TokenResponse, UserLogin, UserMe, UserRegister
from app.modules.auth.service import AuthService

router = APIRouter(prefix="/auth", tags=["Auth"])


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    """Build the authentication service with its repository."""
    return AuthService(UserRepository(db))


@router.post("/register", response_model=UserMe, status_code=status.HTTP_201_CREATED)
def register(
    data: UserRegister,
    service: AuthService = Depends(get_auth_service),
) -> UserMe:
    """Register a client account and return its profile."""
    return service.register(data)


@router.post("/login", response_model=TokenResponse)
def login(
    data: UserLogin,
    service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    """Authenticate credentials and return a bearer token."""
    return service.login(data.email, data.password)


@router.get("/me", response_model=UserMe)
def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserMe:
    """Return the current authenticated user's profile."""
    return to_response(current_user)
