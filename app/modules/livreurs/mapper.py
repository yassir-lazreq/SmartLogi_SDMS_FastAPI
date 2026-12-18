"""Map courier database records to API schemas."""

from app.modules.livreurs.models import Courier
from app.modules.livreurs.schemas import CourierResponse


def to_response(courier: Courier) -> CourierResponse:
    """Convert one courier record to its API representation."""
    return CourierResponse.model_validate(courier)


def to_list_response(couriers: list[Courier]) -> list[CourierResponse]:
    """Convert multiple courier records to API representations."""
    return [to_response(courier) for courier in couriers]
