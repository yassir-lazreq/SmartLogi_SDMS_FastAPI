"""HTTP endpoints for recipient management."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_role
from app.modules.destinataires.repository import RecipientRepository
from app.modules.destinataires.schemas import RecipientCreate, RecipientResponse, RecipientUpdate
from app.modules.destinataires.service import RecipientService
from app.shared.schemas import PageResponse

router = APIRouter(prefix="/recipients", tags=["Recipients"])


def get_recipient_service(db: Session = Depends(get_db)) -> RecipientService:
    """Build the recipient service with its repository."""
    return RecipientService(RecipientRepository(db))


@router.post("", response_model=RecipientResponse, status_code=status.HTTP_201_CREATED)
def create_recipient(
    data: RecipientCreate,
    service: RecipientService = Depends(get_recipient_service),
    _: dict[str, str | int | None] = Depends(require_role("manager")),
) -> RecipientResponse:
    """Register a recipient."""
    return service.create_recipient(data)


@router.get("", response_model=PageResponse[RecipientResponse])
def list_recipients(
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
    sort_by: str = "id",
    order: str = "asc",
    q: str | None = None,
    service: RecipientService = Depends(get_recipient_service),
    _: dict[str, str | int | None] = Depends(require_role("manager")),
) -> PageResponse[RecipientResponse]:
    """List recipients with pagination and optional name/email search."""
    return service.list_recipients(page, size, sort_by, order, q)


@router.get("/{recipient_id}", response_model=RecipientResponse)
def get_recipient(
    recipient_id: int,
    service: RecipientService = Depends(get_recipient_service),
    actor: dict[str, str | int | None] = Depends(require_role("manager", "recipient")),
) -> RecipientResponse:
    """Get a recipient record as a manager or its owner."""
    return service.get_recipient(recipient_id, actor)


@router.put("/{recipient_id}", response_model=RecipientResponse)
def update_recipient(
    recipient_id: int,
    data: RecipientUpdate,
    service: RecipientService = Depends(get_recipient_service),
    _: dict[str, str | int | None] = Depends(require_role("manager")),
) -> RecipientResponse:
    """Update a recipient record."""
    return service.update_recipient(recipient_id, data)


@router.delete("/{recipient_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_recipient(
    recipient_id: int,
    service: RecipientService = Depends(get_recipient_service),
    _: dict[str, str | int | None] = Depends(require_role("manager")),
) -> None:
    """Delete a recipient record."""
    service.delete_recipient(recipient_id)
