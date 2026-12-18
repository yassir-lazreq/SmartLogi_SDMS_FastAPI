"""Database model for parcel delivery history."""

from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.enums import StatutColis


class DeliveryHistory(Base):
    """A recorded parcel status event."""

    __tablename__ = "delivery_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    parcel_id: Mapped[int] = mapped_column(
        ForeignKey("parcels.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[StatutColis] = mapped_column(
        Enum(StatutColis, name="statutcolis"), nullable=False
    )
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    comment: Mapped[str | None] = mapped_column(String(500), nullable=True)
