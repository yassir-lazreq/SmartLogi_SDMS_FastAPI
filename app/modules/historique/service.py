"""Delivery history access rules."""

from app.core.enums import Role
from app.core.exceptions import ForbiddenError, NotFoundError
from app.modules.auth.models import User
from app.modules.historique.mapper import to_list_response
from app.modules.historique.repository import DeliveryHistoryRepository
from app.modules.historique.schemas import DeliveryHistoryResponse
from app.modules.colis.repository import ParcelRepository


class DeliveryHistoryService:
    """Authorize and return a parcel's chronological history."""

    def __init__(
        self, history_repo: DeliveryHistoryRepository, parcel_repo: ParcelRepository
    ) -> None:
        self.history_repo = history_repo
        self.parcel_repo = parcel_repo

    def list_for_parcel(
        self, parcel_id: int, actor: User
    ) -> list[DeliveryHistoryResponse]:
        """Return history to a manager, its client, or its assigned courier."""
        parcel = self.parcel_repo.get_by_id(parcel_id)
        if parcel is None:
            raise NotFoundError(f"Colis {parcel_id} introuvable.")
        if actor.role == Role.CLIENT_EXPEDITEUR and actor.client_id != parcel.client_id:
            raise ForbiddenError()
        if actor.role == Role.LIVREUR and actor.courier_id != parcel.courier_id:
            raise ForbiddenError()
        if actor.role not in {Role.GESTIONNAIRE, Role.CLIENT_EXPEDITEUR, Role.LIVREUR}:
            raise ForbiddenError()
        return to_list_response(self.history_repo.list_for_parcel(parcel_id))
