"""Database access for authenticated users."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import Role
from app.modules.auth.models import User
from app.modules.clients.models import Client


class UserRepository:
    """Find and persist users and linked client profiles."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_email(self, email: str) -> User | None:
        """Find a user by email."""
        return self.db.scalar(select(User).where(User.email == email))

    def get_by_id(self, user_id: int) -> User | None:
        """Find a user by primary key."""
        return self.db.get(User, user_id)

    def get_client_by_email(self, email: str) -> Client | None:
        """Find an existing client business profile by email."""
        return self.db.scalar(select(Client).where(Client.email == email))

    def create(
        self,
        email: str,
        hashed_password: str,
        role: Role,
        client: Client | None = None,
    ) -> User:
        """Insert a user and optional linked profile in one transaction."""
        if client is not None and client.id is None:
            self.db.add(client)
            self.db.flush()
        user = User(
            email=email,
            hashed_password=hashed_password,
            role=role,
            client_id=client.id if client is not None else None,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
