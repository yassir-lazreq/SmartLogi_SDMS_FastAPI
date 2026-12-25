"""Database access for parcel delivery history."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import StatutColis
from app.modules.historique.models import DeliveryHistory


class DeliveryHistoryRepository:
    """Persist history events and retrieve them chronologically."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def add(
        self, parcel_id: int, status: StatutColis, comment: str | None
    ) -> DeliveryHistory:
        """Add a history event to the current transaction."""
        record = DeliveryHistory(parcel_id=parcel_id, status=status, comment=comment)
        self.db.add(record)
        self.db.flush()
        return record

    def list_for_parcel(self, parcel_id: int) -> list[DeliveryHistory]:
        """Return parcel events in chronological order."""
        statement = (
            select(DeliveryHistory)
            .where(DeliveryHistory.parcel_id == parcel_id)
            .order_by(DeliveryHistory.changed_at, DeliveryHistory.id)
        )
        return list(self.db.scalars(statement))

    def latest_for_parcel(self, parcel_id: int) -> DeliveryHistory | None:
        """Return the most recent event for a parcel."""
        statement = (
            select(DeliveryHistory)
            .where(DeliveryHistory.parcel_id == parcel_id)
            .order_by(DeliveryHistory.changed_at.desc(), DeliveryHistory.id.desc())
            .limit(1)
        )
        return self.db.scalar(statement)
