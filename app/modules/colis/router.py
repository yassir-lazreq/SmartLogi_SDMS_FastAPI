"""HTTP endpoints for parcel management and tracking."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.enums import Priorite, StatutColis
from app.core.enums import Role
from app.modules.auth.models import User
from app.modules.clients.repository import ClientRepository
from app.modules.colis.repository import ParcelRepository
from app.modules.colis.schemas import (
    ParcelAssign,
    ParcelCreate,
    ParcelResponse,
    ParcelStatusUpdate,
    ParcelTrackingResponse,
    ParcelUpdate,
    PublicParcelStatusResponse,
)
from app.modules.colis.service import ParcelService
from app.modules.destinataires.repository import RecipientRepository
from app.modules.historique.repository import DeliveryHistoryRepository
from app.modules.livreurs.repository import CourierRepository
from app.shared.schemas import PageResponse
from app.modules.zones.repository import ZoneRepository

router = APIRouter(prefix="/parcels", tags=["Parcels"])
public_status_router = APIRouter(tags=["Public parcel status"])


def get_parcel_service(db: Session = Depends(get_db)) -> ParcelService:
    """Build the parcel service with repositories sharing one session."""
    return ParcelService(
        ParcelRepository(db),
        DeliveryHistoryRepository(db),
        CourierRepository(db),
        ClientRepository(db),
        RecipientRepository(db),
        ZoneRepository(db),
    )


@router.post("", response_model=ParcelResponse, status_code=status.HTTP_201_CREATED)
def create_parcel(
    data: ParcelCreate,
    service: ParcelService = Depends(get_parcel_service),
    current_user: User = Depends(require_roles(Role.CLIENT_EXPEDITEUR)),
) -> ParcelResponse:
    """Create a parcel for the authenticated client."""
    return service.create_parcel(data, current_user)


@router.get("", response_model=PageResponse[ParcelResponse])
def list_parcels(
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
    sort_by: str = "id",
    order: str = "asc",
    status_filter: Annotated[StatutColis | None, Query(alias="status")] = None,
    zone_id: int | None = None,
    destination_city: str | None = None,
    priority: Priorite | None = None,
    courier_id: int | None = None,
    client_id: int | None = None,
    q: str | None = None,
    service: ParcelService = Depends(get_parcel_service),
    _: User = Depends(require_roles(Role.GESTIONNAIRE)),
) -> PageResponse[ParcelResponse]:
    """List parcels with supported filters, search, sorting, and pagination."""
    return service.list_parcels(
        page,
        size,
        sort_by,
        order,
        status_filter,
        zone_id,
        destination_city,
        priority,
        courier_id,
        client_id,
        q,
    )


@router.get("/my", response_model=PageResponse[ParcelResponse])
def list_my_parcels(
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
    sort_by: str = "created_at",
    order: str = "desc",
    service: ParcelService = Depends(get_parcel_service),
    current_user: User = Depends(require_roles(Role.LIVREUR)),
) -> PageResponse[ParcelResponse]:
    """List parcels assigned to the authenticated courier."""
    return service.list_my_parcels(current_user, page, size, sort_by, order)


@router.get("/track/{tracking_number}", response_model=ParcelTrackingResponse)
def track_parcel(
    tracking_number: str,
    service: ParcelService = Depends(get_parcel_service),
) -> ParcelTrackingResponse:
    """Retrieve limited public tracking information."""
    return service.track_parcel(tracking_number)


@public_status_router.get(
    "/public/colis/{parcel_id}/statut",
    response_model=PublicParcelStatusResponse,
)
def get_public_parcel_status(
    parcel_id: int,
    service: ParcelService = Depends(get_parcel_service),
) -> PublicParcelStatusResponse:
    """Return minimal public parcel status information."""
    return service.get_public_status(parcel_id)


@router.get("/{parcel_id}", response_model=ParcelResponse)
def get_parcel(
    parcel_id: int,
    service: ParcelService = Depends(get_parcel_service),
    actor: User = Depends(
        require_roles(Role.GESTIONNAIRE, Role.CLIENT_EXPEDITEUR, Role.LIVREUR)
    ),
) -> ParcelResponse:
    """Retrieve a parcel for a manager, its client, or assigned courier."""
    return service.get_parcel(parcel_id, actor)


@router.put("/{parcel_id}", response_model=ParcelResponse)
def update_parcel(
    parcel_id: int,
    data: ParcelUpdate,
    service: ParcelService = Depends(get_parcel_service),
    _: User = Depends(require_roles(Role.GESTIONNAIRE)),
) -> ParcelResponse:
    """Update a parcel as a manager."""
    return service.update_parcel(parcel_id, data)


@router.patch("/{parcel_id}/assign", response_model=ParcelResponse)
def assign_courier(
    parcel_id: int,
    data: ParcelAssign,
    service: ParcelService = Depends(get_parcel_service),
    _: User = Depends(require_roles(Role.GESTIONNAIRE)),
) -> ParcelResponse:
    """Assign a courier to a parcel as a manager."""
    return service.assign_courier(parcel_id, data)


@router.patch("/{parcel_id}/status", response_model=ParcelResponse)
def update_parcel_status(
    parcel_id: int,
    data: ParcelStatusUpdate,
    service: ParcelService = Depends(get_parcel_service),
    actor: User = Depends(require_roles(Role.GESTIONNAIRE, Role.LIVREUR)),
) -> ParcelResponse:
    """Update parcel status as a manager or its assigned courier."""
    return service.update_status(parcel_id, data, actor)


@router.delete("/{parcel_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_parcel(
    parcel_id: int,
    service: ParcelService = Depends(get_parcel_service),
    _: User = Depends(require_roles(Role.GESTIONNAIRE)),
) -> None:
    """Delete a parcel as a manager."""
    service.delete_parcel(parcel_id)
