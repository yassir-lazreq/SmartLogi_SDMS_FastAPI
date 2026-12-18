"""Map client database records to API schemas."""

from app.modules.clients.models import Client
from app.modules.clients.schemas import ClientResponse


def to_response(client: Client) -> ClientResponse:
    """Convert one client record to its API representation."""
    return ClientResponse.model_validate(client)


def to_list_response(clients: list[Client]) -> list[ClientResponse]:
    """Convert multiple client records to API representations."""
    return [to_response(client) for client in clients]
