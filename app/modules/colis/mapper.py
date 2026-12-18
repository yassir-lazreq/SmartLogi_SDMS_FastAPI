"""Map parcel records to API schemas."""

from app.modules.colis.models import Parcel
from app.modules.colis.schemas import ParcelResponse, ParcelTrackingResponse


def to_response(parcel: Parcel) -> ParcelResponse:
    """Convert a parcel record to its API representation."""
    return ParcelResponse.model_validate(parcel)


def to_tracking_response(parcel: Parcel) -> ParcelTrackingResponse:
    """Convert a parcel record to its public tracking representation."""
    return ParcelTrackingResponse.model_validate(parcel)


def to_list_response(parcels: list[Parcel]) -> list[ParcelResponse]:
    """Convert parcel records to API representations."""
    return [to_response(parcel) for parcel in parcels]
