"""Database access for parcels."""

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session

from app.core.enums import Priorite, StatutColis
from app.modules.colis.models import Parcel


class ParcelRepository:
    """Query and persist parcel records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, parcel_id: int) -> Parcel | None:
        """Find a parcel by primary key."""
        return self.db.get(Parcel, parcel_id)

    def get_by_tracking_number(self, tracking_number: str) -> Parcel | None:
        """Find a parcel by its tracking number."""
        statement = select(Parcel).where(Parcel.tracking_number == tracking_number)
        return self.db.execute(statement).scalar_one_or_none()

    def tracking_number_exists(self, tracking_number: str) -> bool:
        """Check whether a tracking number is already assigned."""
        statement = select(Parcel.id).where(Parcel.tracking_number == tracking_number)
        return self.db.scalar(statement) is not None

    def create(self, data: dict[str, object]) -> Parcel:
        """Add a parcel to the current transaction and flush its ID."""
        parcel = Parcel(**data)
        self.db.add(parcel)
        self.db.flush()
        return parcel

    def update(self, parcel: Parcel, data: dict[str, object]) -> Parcel:
        """Apply changes to a parcel in the current transaction."""
        for key, value in data.items():
            setattr(parcel, key, value)
        self.db.flush()
        return parcel

    def delete(self, parcel: Parcel) -> None:
        """Delete a parcel in the current transaction."""
        self.db.delete(parcel)
        self.db.flush()

    def commit(self) -> None:
        """Commit the parcel and related records as one transaction."""
        self.db.commit()

    def list_paginated(
        self,
        page: int,
        size: int,
        sort_by: str,
        order: str,
        status: StatutColis | None,
        zone_id: int | None,
        destination_city: str | None,
        priority: Priorite | None,
        courier_id: int | None,
        client_id: int | None,
        q: str | None,
    ) -> tuple[list[Parcel], int]:
        """Return a filtered and sorted page of parcels and total count."""
        filters = []
        if status is not None:
            filters.append(Parcel.status == status)
        if zone_id is not None:
            filters.append(Parcel.zone_id == zone_id)
        if destination_city is not None:
            filters.append(Parcel.destination_city.ilike(f"%{destination_city}%"))
        if priority is not None:
            filters.append(Parcel.priority == priority)
        if courier_id is not None:
            filters.append(Parcel.courier_id == courier_id)
        if client_id is not None:
            filters.append(Parcel.client_id == client_id)
        if q:
            pattern = f"%{q}%"
            filters.append(
                or_(
                    Parcel.tracking_number.ilike(pattern),
                    Parcel.description.ilike(pattern),
                    Parcel.destination_city.ilike(pattern),
                )
            )
        total = self.db.scalar(select(func.count()).select_from(Parcel).where(*filters)) or 0
        columns = {
            "id": Parcel.id,
            "tracking_number": Parcel.tracking_number,
            "status": Parcel.status,
            "priority": Parcel.priority,
            "destination_city": Parcel.destination_city,
            "created_at": Parcel.created_at,
        }
        column = columns.get(sort_by, Parcel.id)
        ordering = desc(column) if order == "desc" else asc(column)
        statement = (
            select(Parcel)
            .where(*filters)
            .order_by(ordering)
            .offset((page - 1) * size)
            .limit(size)
        )
        return list(self.db.scalars(statement)), total

    def list_for_courier(self, courier_id: int) -> list[Parcel]:
        """Return all parcels currently assigned to a courier."""
        statement = (
            select(Parcel)
            .where(Parcel.courier_id == courier_id)
            .order_by(Parcel.created_at.desc(), Parcel.id.desc())
        )
        return list(self.db.scalars(statement))
