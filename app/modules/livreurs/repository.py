"""Database access for couriers."""

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session

from app.modules.livreurs.models import Courier


class CourierRepository:
    """Query and persist courier records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, courier_id: int) -> Courier | None:
        """Find a courier by primary key."""
        return self.db.get(Courier, courier_id)

    def create(self, data: dict[str, object]) -> Courier:
        """Insert a courier and return the refreshed record."""
        courier = Courier(**data)
        self.db.add(courier)
        self.db.commit()
        self.db.refresh(courier)
        return courier

    def update(self, courier: Courier, data: dict[str, object]) -> Courier:
        """Apply and persist changes to a courier."""
        for key, value in data.items():
            setattr(courier, key, value)
        self.db.commit()
        self.db.refresh(courier)
        return courier

    def delete(self, courier: Courier) -> None:
        """Delete a courier record."""
        self.db.delete(courier)
        self.db.commit()

    def list_paginated(
        self,
        page: int,
        size: int,
        sort_by: str,
        order: str,
        zone_id: int | None,
        q: str | None,
    ) -> tuple[list[Courier], int]:
        """Return a sorted, optionally zone-filtered page and total count."""
        filters = [Courier.zone_id == zone_id] if zone_id is not None else []
        if q:
            pattern = f"%{q}%"
            filters.append(
                or_(
                    Courier.first_name.ilike(pattern),
                    Courier.last_name.ilike(pattern),
                    Courier.phone.ilike(pattern),
                )
            )
        total = self.db.scalar(select(func.count()).select_from(Courier).where(*filters)) or 0
        columns = {
            "id": Courier.id,
            "first_name": Courier.first_name,
            "last_name": Courier.last_name,
            "phone": Courier.phone,
            "vehicle": Courier.vehicle,
            "zone_id": Courier.zone_id,
        }
        column = columns.get(sort_by, Courier.id)
        ordering = desc(column) if order == "desc" else asc(column)
        statement = (
            select(Courier)
            .where(*filters)
            .order_by(ordering)
            .offset((page - 1) * size)
            .limit(size)
        )
        return list(self.db.scalars(statement)), total
