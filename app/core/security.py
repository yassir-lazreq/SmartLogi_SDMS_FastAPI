"""Password hashing and JWT access-token helpers."""

from datetime import UTC, datetime, timedelta

from jose import jwt
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError

from app.core.config import settings

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Hash a plaintext password with the configured Argon2 hasher."""
    return password_hash.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Check a plaintext password against its stored hash."""
    try:
        return password_hash.verify(plain, hashed)
    except UnknownHashError:
        return False


def create_access_token(
    subject: str | int,
    role: str,
    expires_minutes: int | None = None,
) -> str:
    """Create a signed bearer token containing identity and expiry claims."""
    issued_at = datetime.now(UTC)
    expires_at = issued_at + timedelta(
        minutes=(
            settings.ACCESS_TOKEN_EXPIRE_MINUTES
            if expires_minutes is None
            else expires_minutes
        )
    )
    payload = {
        "sub": str(subject),
        "role": role,
        "iat": issued_at,
        "exp": expires_at,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    """Decode a JWT, raising ``JWTError`` for invalid or expired tokens."""
    return jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
    )
