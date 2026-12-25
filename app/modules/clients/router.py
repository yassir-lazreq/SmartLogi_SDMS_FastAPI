"""HTTP endpoints for client management."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.enums import Role
from app.modules.auth.models import User
from app.modules.clients.repository import ClientRepository
from app.modules.clients.schemas import ClientCreate, ClientResponse, ClientUpdate
from app.modules.clients.service import ClientService
from app.shared.schemas import PageResponse

router = APIRouter(prefix="/clients", tags=["Clients"])


def get_client_service(db: Session = Depends(get_db)) -> ClientService:
    """Build the client service with its repository."""
    return ClientService(ClientRepository(db))


@router.post("", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
def create_client(
    data: ClientCreate,
    service: ClientService = Depends(get_client_service),
    _: User = Depends(require_roles(Role.GESTIONNAIRE)),
) -> ClientResponse:
    """Register a client."""
    return service.create_client(data)


@router.get("", response_model=PageResponse[ClientResponse])
def list_clients(
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
    sort_by: str = "id",
    order: str = "asc",
    q: str | None = None,
    service: ClientService = Depends(get_client_service),
    _: User = Depends(require_roles(Role.GESTIONNAIRE)),
) -> PageResponse[ClientResponse]:
    """List clients with pagination and optional name/email search."""
    return service.list_clients(page, size, sort_by, order, q)


@router.get("/{client_id}", response_model=ClientResponse)
def get_client(
    client_id: int,
    service: ClientService = Depends(get_client_service),
    actor: User = Depends(require_roles(Role.GESTIONNAIRE, Role.CLIENT_EXPEDITEUR)),
) -> ClientResponse:
    """Get a client record as a manager or its owner."""
    return service.get_client(client_id, actor)


@router.put("/{client_id}", response_model=ClientResponse)
def update_client(
    client_id: int,
    data: ClientUpdate,
    service: ClientService = Depends(get_client_service),
    _: User = Depends(require_roles(Role.GESTIONNAIRE)),
) -> ClientResponse:
    """Update a client record."""
    return service.update_client(client_id, data)


@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_client(
    client_id: int,
    service: ClientService = Depends(get_client_service),
    _: User = Depends(require_roles(Role.GESTIONNAIRE)),
) -> None:
    """Delete a client record."""
    service.delete_client(client_id)
