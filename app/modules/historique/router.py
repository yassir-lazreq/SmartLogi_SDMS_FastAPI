"""HTTP endpoint for parcel delivery history."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.enums import Role
from app.modules.auth.models import User
from app.modules.colis.repository import ParcelRepository
from app.modules.historique.repository import DeliveryHistoryRepository
from app.modules.historique.schemas import DeliveryHistoryResponse
from app.modules.historique.service import DeliveryHistoryService

router = APIRouter(prefix="/parcels", tags=["Parcel history"])


def get_history_service(db: Session = Depends(get_db)) -> DeliveryHistoryService:
    """Build the history service and its repositories."""
    return DeliveryHistoryService(
        DeliveryHistoryRepository(db),
        ParcelRepository(db),
    )


@router.get(
    "/{parcel_id}/history",
    response_model=list[DeliveryHistoryResponse],
)
def list_parcel_history(
    parcel_id: int,
    service: DeliveryHistoryService = Depends(get_history_service),
    actor: User = Depends(
        require_roles(Role.GESTIONNAIRE, Role.CLIENT_EXPEDITEUR, Role.LIVREUR)
    ),
) -> list[DeliveryHistoryResponse]:
    """List a parcel's status events chronologically."""
    return service.list_for_parcel(parcel_id, actor)
