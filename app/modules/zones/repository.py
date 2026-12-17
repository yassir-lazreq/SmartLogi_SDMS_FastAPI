"""Database access layer for zone records."""

from sqlalchemy import asc, desc, select
from sqlalchemy.orm import Session

from app.modules.zones.models import Zone


class ZoneRepository:
    """Perform SQLAlchemy queries and persistence operations for zones."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, zone_id: int) -> Zone | None:
        """Return a zone by primary key, or ``None`` when it does not exist."""
        return self.db.get(Zone, zone_id)

    def get_by_postal_code(self, postal_code: str) -> Zone | None:
        """Return the zone associated with a postal code, if one exists."""
        stmt = select(Zone).where(Zone.postal_code == postal_code)
        return self.db.execute(stmt).scalar_one_or_none()

    def create(self, name: str, postal_code: str) -> Zone:
        """Insert a zone and return the refreshed database record."""
        zone = Zone(name=name, postal_code=postal_code)
        self.db.add(zone)
        self.db.commit()
        self.db.refresh(zone)
        return zone

    def update(self, zone: Zone, data: dict) -> Zone:
        """Apply a partial set of fields, then persist and refresh the zone."""
        for key, value in data.items():
            setattr(zone, key, value)
        self.db.commit()
        self.db.refresh(zone)
        return zone

    def delete(self, zone: Zone) -> None:
        """Delete an existing zone record."""
        self.db.delete(zone)
        self.db.commit()

    def list_paginated(
        self,
        page: int,
        size: int,
        sort_by: str = "id",
        order: str = "asc",
    ) -> tuple[list[Zone], int]:
        """Return a sorted page of zones and the total number of records."""
        allowed = {"id", "name", "postal_code"}
        # Restrict sorting to supported domain fields.
        column = getattr(Zone, sort_by if sort_by in allowed else "id")
        ordering = desc(column) if order == "desc" else asc(column)

        total = self.db.query(Zone).count()
        items = (
            self.db.query(Zone)
            .order_by(ordering)
            .offset((page - 1) * size)
            .limit(size)
            .all()
        )
        return items, total