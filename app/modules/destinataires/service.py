"""Recipient business rules and orchestration."""

import logging

from app.core.exceptions import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.modules.destinataires.mapper import to_list_response, to_response
from app.modules.destinataires.models import Recipient
from app.modules.destinataires.repository import RecipientRepository
from app.modules.destinataires.schemas import RecipientCreate, RecipientResponse, RecipientUpdate
from app.shared.schemas import PageResponse

logger = logging.getLogger(__name__)


class RecipientService:
    """Apply recipient rules and coordinate persistence."""

    def __init__(self, repo: RecipientRepository) -> None:
        self.repo = repo

    def get_recipient(
        self, recipient_id: int, actor: dict[str, str | int | None]
    ) -> RecipientResponse:
        """Return a recipient to a manager or that recipient."""
        recipient = self._get(recipient_id)
        if actor.get("role") != "manager" and actor.get("user_id") != recipient.id:
            raise ForbiddenError("Vous ne pouvez consulter que votre propre profil.")
        return to_response(recipient)

    def create_recipient(self, data: RecipientCreate) -> RecipientResponse:
        """Create a recipient after checking email uniqueness."""
        if self.repo.get_by_email(data.email):
            raise ConflictError(f"L'email {data.email} est déjà utilisé.")
        recipient = self.repo.create(data.model_dump())
        logger.info("Recipient created id=%s", recipient.id)
        return to_response(recipient)

    def list_recipients(
        self, page: int, size: int, sort_by: str, order: str, q: str | None
    ) -> PageResponse[RecipientResponse]:
        """Return a paginated recipient response."""
        recipients, total = self.repo.list_paginated(page, size, sort_by, order, q)
        return PageResponse[RecipientResponse](
            items=to_list_response(recipients),
            total=total,
            page=page,
            size=size,
            pages=(total + size - 1) // size,
        )

    def update_recipient(self, recipient_id: int, data: RecipientUpdate) -> RecipientResponse:
        """Update a recipient, checking uniqueness when its email changes."""
        recipient = self._get(recipient_id)
        changes = data.model_dump(exclude_unset=True)
        if any(value is None for value in changes.values()):
            raise BusinessRuleError("Les champs obligatoires ne peuvent pas être vides.")
        email = changes.get("email")
        if email is not None and email != recipient.email and self.repo.get_by_email(email):
            raise ConflictError(f"L'email {email} est déjà utilisé.")
        recipient = self.repo.update(recipient, changes)
        logger.info("Recipient updated id=%s", recipient.id)
        return to_response(recipient)

    def delete_recipient(self, recipient_id: int) -> None:
        """Delete a recipient."""
        recipient = self._get(recipient_id)
        self.repo.delete(recipient)
        logger.info("Recipient deleted id=%s", recipient_id)

    def _get(self, recipient_id: int) -> Recipient:
        recipient = self.repo.get_by_id(recipient_id)
        if recipient is None:
            raise NotFoundError(f"Destinataire {recipient_id} introuvable.")
        return recipient
