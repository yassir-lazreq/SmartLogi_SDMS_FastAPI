"""Delivery history response schema."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.core.enums import StatutColis


class DeliveryHistoryResponse(BaseModel):
    """A historical status change returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    parcel_id: int
    status: StatutColis
    changed_at: datetime
    comment: str | None
