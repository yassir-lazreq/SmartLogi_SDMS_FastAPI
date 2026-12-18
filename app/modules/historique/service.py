"""Delivery history access rules."""

from app.core.exceptions import ForbiddenError, NotFoundError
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
        self, parcel_id: int, actor: dict[str, str | int | None]
    ) -> list[DeliveryHistoryResponse]:
        """Return history to a manager, the client, or the recipient."""
        parcel = self.parcel_repo.get_by_id(parcel_id)
        if parcel is None:
            raise NotFoundError(f"Colis {parcel_id} introuvable.")
        if actor.get("role") == "client" and actor.get("user_id") != parcel.client_id:
            raise ForbiddenError("Vous ne pouvez consulter que l'historique de vos colis.")
        if actor.get("role") == "recipient" and actor.get("user_id") != parcel.recipient_id:
            raise ForbiddenError("Vous ne pouvez consulter que l'historique de vos colis.")
        return to_list_response(self.history_repo.list_for_parcel(parcel_id))
