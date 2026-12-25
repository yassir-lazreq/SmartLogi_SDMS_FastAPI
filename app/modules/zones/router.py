"""FastAPI routes for zone CRUD operations."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.enums import Role
from app.modules.zones.repository import ZoneRepository
from app.modules.zones.schemas import ZoneCreate, ZoneResponse, ZoneUpdate
from app.modules.zones.service import ZoneService

router = APIRouter(prefix="/zones", tags=["Zones"])


def get_zone_service(db: Session = Depends(get_db)) -> ZoneService:
    """Build a zone service with a database-backed repository."""
    return ZoneService(ZoneRepository(db))


@router.post("/", response_model=ZoneResponse, status_code=status.HTTP_201_CREATED)
def create_zone(
    data: ZoneCreate,
    service: ZoneService = Depends(get_zone_service),
    _: object = Depends(require_roles(Role.GESTIONNAIRE)),
):
    """Create a new zone."""
    return service.create_zone(data)


@router.get("/", response_model=dict)
def list_zones(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    sort_by: str = Query("id"),
    order: str = Query("desc"),
    service: ZoneService = Depends(get_zone_service),
    _: object = Depends(require_roles(Role.GESTIONNAIRE)),
):
    """List zones with pagination and optional sorting."""
    return service.list_zones(page, size, sort_by, order)


@router.get("/{zone_id}", response_model=ZoneResponse)
def get_zone(
    zone_id: int,
    service: ZoneService = Depends(get_zone_service),
    _: object = Depends(require_roles(Role.GESTIONNAIRE)),
):
    """Retrieve one zone by its ID."""
    return service.get_zone(zone_id)


@router.put("/{zone_id}", response_model=ZoneResponse)
def update_zone(
    zone_id: int,
    data: ZoneUpdate,
    service: ZoneService = Depends(get_zone_service),
    _: object = Depends(require_roles(Role.GESTIONNAIRE)),
):
    """Update the provided fields of an existing zone."""
    return service.update_zone(zone_id, data)


@router.delete("/{zone_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_zone(
    zone_id: int,
    service: ZoneService = Depends(get_zone_service),
    _: object = Depends(require_roles(Role.GESTIONNAIRE)),
):
    """Delete an existing zone."""
    service.delete_zone(zone_id)