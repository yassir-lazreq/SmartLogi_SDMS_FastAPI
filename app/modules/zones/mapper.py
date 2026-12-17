"""Conversion helpers between zone database records and API schemas."""

from app.modules.zones.models import Zone
from app.modules.zones.schemas import ZoneResponse


def to_response(zone: Zone) -> ZoneResponse:
    """Convert one database zone into its API representation."""
    return ZoneResponse(
        id=zone.id,
        name=zone.name,
        postal_code=zone.postal_code,
    )


def to_list_response(zones: list[Zone]) -> list[ZoneResponse]:
    """Convert a collection of zone records into API representations."""
    return [to_response(z) for z in zones]