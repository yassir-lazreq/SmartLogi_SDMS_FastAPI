"""Database access for clients."""

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session

from app.modules.clients.models import Client


class ClientRepository:
    """Query and persist client records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, client_id: int) -> Client | None:
        """Find a client by primary key."""
        return self.db.get(Client, client_id)

    def get_by_email(self, email: str) -> Client | None:
        """Find a client by email address."""
        statement = select(Client).where(Client.email == email)
        return self.db.execute(statement).scalar_one_or_none()

    def create(self, data: dict[str, object]) -> Client:
        """Insert a client and return the refreshed record."""
        client = Client(**data)
        self.db.add(client)
        self.db.commit()
        self.db.refresh(client)
        return client

    def update(self, client: Client, data: dict[str, object]) -> Client:
        """Apply and persist changes to a client."""
        for key, value in data.items():
            setattr(client, key, value)
        self.db.commit()
        self.db.refresh(client)
        return client

    def delete(self, client: Client) -> None:
        """Delete a client record."""
        self.db.delete(client)
        self.db.commit()

    def list_paginated(
        self, page: int, size: int, sort_by: str, order: str, q: str | None
    ) -> tuple[list[Client], int]:
        """Return a sorted, optionally searched page and total count."""
        filters = []
        if q:
            pattern = f"%{q}%"
            filters.append(
                or_(
                    Client.first_name.ilike(pattern),
                    Client.last_name.ilike(pattern),
                    Client.email.ilike(pattern),
                )
            )
        total = self.db.scalar(select(func.count()).select_from(Client).where(*filters)) or 0
        columns = {
            "id": Client.id,
            "first_name": Client.first_name,
            "last_name": Client.last_name,
            "email": Client.email,
        }
        column = columns.get(sort_by, Client.id)
        ordering = desc(column) if order == "desc" else asc(column)
        statement = (
            select(Client)
            .where(*filters)
            .order_by(ordering)
            .offset((page - 1) * size)
            .limit(size)
        )
        return list(self.db.scalars(statement)), total
