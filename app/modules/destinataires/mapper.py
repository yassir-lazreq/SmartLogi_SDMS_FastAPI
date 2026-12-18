"""Map recipient database records to API schemas."""

from app.modules.destinataires.models import Recipient
from app.modules.destinataires.schemas import RecipientResponse


def to_response(recipient: Recipient) -> RecipientResponse:
    """Convert one recipient record to its API representation."""
    return RecipientResponse.model_validate(recipient)


def to_list_response(recipients: list[Recipient]) -> list[RecipientResponse]:
    """Convert multiple recipient records to API representations."""
    return [to_response(recipient) for recipient in recipients]
