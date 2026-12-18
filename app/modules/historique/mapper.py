"""Map delivery history records to API schemas."""

from app.modules.historique.models import DeliveryHistory
from app.modules.historique.schemas import DeliveryHistoryResponse


def to_response(history: DeliveryHistory) -> DeliveryHistoryResponse:
    """Convert one history record to its API representation."""
    return DeliveryHistoryResponse.model_validate(history)


def to_list_response(
    records: list[DeliveryHistory],
) -> list[DeliveryHistoryResponse]:
    """Convert history records to API representations."""
    return [to_response(record) for record in records]
