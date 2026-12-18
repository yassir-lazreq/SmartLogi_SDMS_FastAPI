"""Database access for recipients."""

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session

from app.modules.destinataires.models import Recipient


class RecipientRepository:
    """Query and persist recipient records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, recipient_id: int) -> Recipient | None:
        """Find a recipient by primary key."""
        return self.db.get(Recipient, recipient_id)

    def get_by_email(self, email: str) -> Recipient | None:
        """Find a recipient by email address."""
        statement = select(Recipient).where(Recipient.email == email)
        return self.db.execute(statement).scalar_one_or_none()

    def create(self, data: dict[str, object]) -> Recipient:
        """Insert a recipient and return the refreshed record."""
        recipient = Recipient(**data)
        self.db.add(recipient)
        self.db.commit()
        self.db.refresh(recipient)
        return recipient

    def update(self, recipient: Recipient, data: dict[str, object]) -> Recipient:
        """Apply and persist changes to a recipient."""
        for key, value in data.items():
            setattr(recipient, key, value)
        self.db.commit()
        self.db.refresh(recipient)
        return recipient

    def delete(self, recipient: Recipient) -> None:
        """Delete a recipient record."""
        self.db.delete(recipient)
        self.db.commit()

    def list_paginated(
        self, page: int, size: int, sort_by: str, order: str, q: str | None
    ) -> tuple[list[Recipient], int]:
        """Return a sorted, optionally searched page and total count."""
        filters = []
        if q:
            pattern = f"%{q}%"
            filters.append(
                or_(
                    Recipient.first_name.ilike(pattern),
                    Recipient.last_name.ilike(pattern),
                    Recipient.email.ilike(pattern),
                )
            )
        total = self.db.scalar(select(func.count()).select_from(Recipient).where(*filters)) or 0
        columns = {
            "id": Recipient.id,
            "first_name": Recipient.first_name,
            "last_name": Recipient.last_name,
            "email": Recipient.email,
        }
        column = columns.get(sort_by, Recipient.id)
        ordering = desc(column) if order == "desc" else asc(column)
        statement = (
            select(Recipient)
            .where(*filters)
            .order_by(ordering)
            .offset((page - 1) * size)
            .limit(size)
        )
        return list(self.db.scalars(statement)), total
