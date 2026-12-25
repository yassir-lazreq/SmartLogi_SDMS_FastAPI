"""Parcel request and response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import Priorite, StatutColis


class ParcelCreate(BaseModel):
    """Fields a client submits to request parcel delivery."""

    description: str = Field(min_length=1)
    weight: float = Field(gt=0)
    priority: Priorite = Priorite.MEDIUM
    destination_city: str = Field(min_length=1, max_length=100)
    courier_id: int | None = Field(default=None, gt=0)
    recipient_id: int = Field(gt=0)
    zone_id: int = Field(gt=0)


class ParcelUpdate(BaseModel):
    """Fields a manager can change on an existing parcel."""

    description: str | None = Field(default=None, min_length=1)
    weight: float | None = Field(default=None, gt=0)
    status: StatutColis | None = None
    priority: Priorite | None = None
    destination_city: str | None = Field(default=None, min_length=1, max_length=100)
    courier_id: int | None = Field(default=None, gt=0)
    recipient_id: int | None = Field(default=None, gt=0)
    zone_id: int | None = Field(default=None, gt=0)
    delivery_proof_path: str | None = Field(default=None, max_length=500)
    comment: str | None = Field(default=None, max_length=500)


class ParcelAssign(BaseModel):
    """Courier assignment request."""

    courier_id: int | None = Field(gt=0)


class ParcelStatusUpdate(BaseModel):
    """Status transition and optional proof/comment data."""

    status: StatutColis
    comment: str | None = Field(default=None, max_length=500)
    delivery_proof_path: str | None = Field(default=None, max_length=500)


class ParcelResponse(BaseModel):
    """Parcel data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    tracking_number: str
    description: str
    weight: float
    status: StatutColis
    priority: Priorite
    destination_city: str
    courier_id: int | None
    client_id: int
    recipient_id: int
    zone_id: int
    delivery_proof_path: str | None
    created_at: datetime


class ParcelTrackingResponse(BaseModel):
    """Public tracking fields that avoid exposing personal data."""

    model_config = ConfigDict(from_attributes=True)

    tracking_number: str
    status: StatutColis
    destination_city: str
    created_at: datetime


class PublicParcelStatusResponse(BaseModel):
    """Minimal public parcel status information."""

    status: StatutColis
    last_update: datetime | None
    destination_city: str
