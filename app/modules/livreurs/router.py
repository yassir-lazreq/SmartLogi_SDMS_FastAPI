"""HTTP endpoints for courier management."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.enums import Role
from app.modules.auth.models import User
from app.modules.livreurs.repository import CourierRepository
from app.modules.livreurs.schemas import CourierCreate, CourierResponse, CourierUpdate
from app.modules.livreurs.service import CourierService
from app.shared.schemas import PageResponse
from app.modules.zones.repository import ZoneRepository

router = APIRouter(prefix="/couriers", tags=["Couriers"])


def get_courier_service(db: Session = Depends(get_db)) -> CourierService:
    """Build the courier service and its repositories."""
    return CourierService(CourierRepository(db), ZoneRepository(db))


@router.post("", response_model=CourierResponse, status_code=status.HTTP_201_CREATED)
def create_courier(
    data: CourierCreate,
    service: CourierService = Depends(get_courier_service),
    _: User = Depends(require_roles(Role.GESTIONNAIRE)),
) -> CourierResponse:
    """Register a courier."""
    return service.create_courier(data)


@router.get("", response_model=PageResponse[CourierResponse])
def list_couriers(
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
    sort_by: str = "id",
    order: str = "asc",
    zone_id: int | None = None,
    q: str | None = None,
    service: CourierService = Depends(get_courier_service),
    _: User = Depends(require_roles(Role.GESTIONNAIRE)),
) -> PageResponse[CourierResponse]:
    """List couriers with pagination, zone filtering, and name/phone search."""
    return service.list_couriers(page, size, sort_by, order, zone_id, q)


@router.get("/{courier_id}", response_model=CourierResponse)
def get_courier(
    courier_id: int,
    service: CourierService = Depends(get_courier_service),
    actor: User = Depends(require_roles(Role.GESTIONNAIRE, Role.LIVREUR)),
) -> CourierResponse:
    """Get a courier record as a manager or its owner."""
    return service.get_courier(courier_id, actor)


@router.put("/{courier_id}", response_model=CourierResponse)
def update_courier(
    courier_id: int,
    data: CourierUpdate,
    service: CourierService = Depends(get_courier_service),
    _: User = Depends(require_roles(Role.GESTIONNAIRE)),
) -> CourierResponse:
    """Update a courier record."""
    return service.update_courier(courier_id, data)


@router.delete("/{courier_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_courier(
    courier_id: int,
    service: CourierService = Depends(get_courier_service),
    _: User = Depends(require_roles(Role.GESTIONNAIRE)),
) -> None:
    """Delete a courier record."""
    service.delete_courier(courier_id)
