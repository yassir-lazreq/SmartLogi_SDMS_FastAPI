"""Client business rules and orchestration."""

import logging

from app.core.exceptions import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.modules.clients.mapper import to_list_response, to_response
from app.modules.clients.models import Client
from app.modules.clients.repository import ClientRepository
from app.modules.clients.schemas import ClientCreate, ClientResponse, ClientUpdate
from app.shared.schemas import PageResponse

logger = logging.getLogger(__name__)


class ClientService:
    """Apply client rules and coordinate persistence."""

    def __init__(self, repo: ClientRepository) -> None:
        self.repo = repo

    def get_client(self, client_id: int, actor: dict[str, str | int | None]) -> ClientResponse:
        """Return a client to a manager or that client."""
        client = self._get(client_id)
        if actor.get("role") != "manager" and actor.get("user_id") != client.id:
            raise ForbiddenError("Vous ne pouvez consulter que votre propre profil.")
        return to_response(client)

    def create_client(self, data: ClientCreate) -> ClientResponse:
        """Create a client after checking email uniqueness."""
        if self.repo.get_by_email(data.email):
            raise ConflictError(f"L'email {data.email} est déjà utilisé.")
        client = self.repo.create(data.model_dump())
        logger.info("Client created id=%s", client.id)
        return to_response(client)

    def list_clients(
        self, page: int, size: int, sort_by: str, order: str, q: str | None
    ) -> PageResponse[ClientResponse]:
        """Return a paginated client response."""
        clients, total = self.repo.list_paginated(page, size, sort_by, order, q)
        return PageResponse[ClientResponse](
            items=to_list_response(clients),
            total=total,
            page=page,
            size=size,
            pages=(total + size - 1) // size,
        )

    def update_client(self, client_id: int, data: ClientUpdate) -> ClientResponse:
        """Update a client, checking uniqueness when its email changes."""
        client = self._get(client_id)
        changes = data.model_dump(exclude_unset=True)
        if any(value is None for value in changes.values()):
            raise BusinessRuleError("Les champs obligatoires ne peuvent pas être vides.")
        email = changes.get("email")
        if email is not None and email != client.email and self.repo.get_by_email(email):
            raise ConflictError(f"L'email {email} est déjà utilisé.")
        client = self.repo.update(client, changes)
        logger.info("Client updated id=%s", client.id)
        return to_response(client)

    def delete_client(self, client_id: int) -> None:
        """Delete a client."""
        client = self._get(client_id)
        self.repo.delete(client)
        logger.info("Client deleted id=%s", client_id)

    def _get(self, client_id: int) -> Client:
        client = self.repo.get_by_id(client_id)
        if client is None:
            raise NotFoundError(f"Client {client_id} introuvable.")
        return client
