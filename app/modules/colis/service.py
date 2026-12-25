"""Parcel business rules and orchestration."""

import logging
import secrets
from datetime import UTC, datetime

from app.core.enums import Priorite, StatutColis
from app.core.exceptions import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.core.enums import Role
from app.modules.auth.models import User
from app.modules.clients.repository import ClientRepository
from app.modules.colis.mapper import to_list_response, to_response, to_tracking_response
from app.modules.colis.models import Parcel
from app.modules.colis.repository import ParcelRepository
from app.modules.colis.schemas import (
    ParcelAssign,
    ParcelCreate,
    ParcelResponse,
    PublicParcelStatusResponse,
    ParcelStatusUpdate,
    ParcelTrackingResponse,
    ParcelUpdate,
)
from app.modules.colis.transitions import ALLOWED_TRANSITIONS
from app.modules.destinataires.repository import RecipientRepository
from app.modules.historique.repository import DeliveryHistoryRepository
from app.modules.livreurs.repository import CourierRepository
from app.shared.schemas import PageResponse
from app.modules.zones.repository import ZoneRepository

logger = logging.getLogger(__name__)


class ParcelService:
    """Apply parcel lifecycle rules and coordinate related repositories."""

    def __init__(
        self,
        repo: ParcelRepository,
        history_repo: DeliveryHistoryRepository,
        courier_repo: CourierRepository,
        client_repo: ClientRepository,
        recipient_repo: RecipientRepository,
        zone_repo: ZoneRepository,
    ) -> None:
        self.repo = repo
        self.history_repo = history_repo
        self.courier_repo = courier_repo
        self.client_repo = client_repo
        self.recipient_repo = recipient_repo
        self.zone_repo = zone_repo

    def create_parcel(self, data: ParcelCreate, current_user: User) -> ParcelResponse:
        """Create a parcel and its initial history event atomically."""
        if current_user.role != Role.CLIENT_EXPEDITEUR or current_user.client_id is None:
            raise ForbiddenError()
        client_id = current_user.client_id
        if self.client_repo.get_by_id(client_id) is None:
            raise NotFoundError(f"Client {client_id} introuvable.")
        self._require_zone(data.zone_id)
        self._require_recipient(data.recipient_id)
        if data.courier_id is not None:
            self._require_courier_zone(data.courier_id, data.zone_id)

        tracking_number = self._generate_tracking_number()
        parcel = self.repo.create(
            {
                **data.model_dump(exclude={"courier_id"}),
                "courier_id": data.courier_id,
                "client_id": client_id,
                "tracking_number": tracking_number,
                "status": StatutColis.CREATED,
                "delivery_proof_path": None,
            }
        )
        self.history_repo.add(parcel.id, parcel.status, "Création du colis.")
        self.repo.commit()
        logger.info("Parcel created id=%s tracking_number=%s", parcel.id, parcel.tracking_number)
        return to_response(parcel)

    def get_parcel(
        self, parcel_id: int, actor: User
    ) -> ParcelResponse:
        """Return a parcel to a manager, its owning client, or assigned courier."""
        parcel = self._get(parcel_id)
        if actor.role == Role.CLIENT_EXPEDITEUR and actor.client_id != parcel.client_id:
            raise ForbiddenError()
        if actor.role == Role.LIVREUR and actor.courier_id != parcel.courier_id:
            raise ForbiddenError()
        if actor.role not in {Role.GESTIONNAIRE, Role.CLIENT_EXPEDITEUR, Role.LIVREUR}:
            raise ForbiddenError()
        return to_response(parcel)

    def track_parcel(self, tracking_number: str) -> ParcelTrackingResponse:
        """Return limited public tracking information."""
        parcel = self.repo.get_by_tracking_number(tracking_number)
        if parcel is None:
            raise NotFoundError(f"Colis {tracking_number} introuvable.")
        return to_tracking_response(parcel)

    def get_public_status(self, parcel_id: int) -> PublicParcelStatusResponse:
        """Return minimal status data and the latest history timestamp."""
        parcel = self._get(parcel_id)
        latest = self.history_repo.latest_for_parcel(parcel_id)
        return PublicParcelStatusResponse(
            status=parcel.status,
            last_update=latest.changed_at if latest is not None else None,
            destination_city=parcel.destination_city,
        )

    def list_parcels(
        self,
        page: int,
        size: int,
        sort_by: str,
        order: str,
        status: StatutColis | None,
        zone_id: int | None,
        destination_city: str | None,
        priority: Priorite | None,
        courier_id: int | None,
        client_id: int | None,
        q: str | None,
    ) -> PageResponse[ParcelResponse]:
        """Return filtered parcels with pagination metadata."""
        parcels, total = self.repo.list_paginated(
            page,
            size,
            sort_by,
            order,
            status,
            zone_id,
            destination_city,
            priority,
            courier_id,
            client_id,
            q,
        )
        return PageResponse[ParcelResponse](
            items=to_list_response(parcels),
            total=total,
            page=page,
            size=size,
            pages=(total + size - 1) // size,
        )

    def list_my_parcels(
        self, current_user: User, page: int, size: int, sort_by: str, order: str
    ) -> PageResponse[ParcelResponse]:
        """List parcels assigned to the authenticated courier."""
        if current_user.role != Role.LIVREUR or current_user.courier_id is None:
            raise ForbiddenError()
        return self.list_parcels(
            page,
            size,
            sort_by,
            order,
            None,
            None,
            None,
            None,
            current_user.courier_id,
            None,
            None,
        )

    def update_parcel(self, parcel_id: int, data: ParcelUpdate) -> ParcelResponse:
        """Apply manager changes, recording a status event when necessary."""
        parcel = self._get(parcel_id)
        changes = data.model_dump(exclude_unset=True)
        comment = changes.pop("comment", None)
        status = changes.get("status")
        status_changed = status is not None and status != parcel.status
        if status is not None and not status_changed:
            changes.pop("status")
        self._validate_not_null(changes)
        self._validate_reference_changes(parcel, changes)
        if status is not None and status_changed:
            self._validate_transition(parcel, status, changes.get("delivery_proof_path"))
        resulting_status = status if status_changed else parcel.status
        resulting_proof = changes.get("delivery_proof_path", parcel.delivery_proof_path)
        if resulting_status == StatutColis.DELIVERED and not resulting_proof:
            raise BusinessRuleError("Preuve de livraison obligatoire pour un colis livré.")

        parcel = self.repo.update(parcel, changes)
        if status_changed:
            self.history_repo.add(parcel.id, parcel.status, comment)
        self.repo.commit()
        logger.info("Parcel updated id=%s", parcel.id)
        return to_response(parcel)

    def assign_courier(self, parcel_id: int, data: ParcelAssign) -> ParcelResponse:
        """Assign or unassign a courier while preserving zone consistency."""
        parcel = self._get(parcel_id)
        if data.courier_id is not None:
            self._require_courier_zone(data.courier_id, parcel.zone_id)
        parcel = self.repo.update(parcel, {"courier_id": data.courier_id})
        self.repo.commit()
        logger.info("Parcel assigned id=%s courier_id=%s", parcel.id, parcel.courier_id)
        return to_response(parcel)

    def update_status(
        self,
        parcel_id: int,
        data: ParcelStatusUpdate,
        actor: User,
    ) -> ParcelResponse:
        """Change parcel status and insert its history event atomically."""
        parcel = self._get(parcel_id)
        if actor.role == Role.LIVREUR and (
            actor.courier_id is None or actor.courier_id != parcel.courier_id
        ):
            raise ForbiddenError()
        if actor.role not in {Role.GESTIONNAIRE, Role.LIVREUR}:
            raise ForbiddenError()
        status_changed = data.status != parcel.status
        if status_changed:
            self._validate_transition(parcel, data.status, data.delivery_proof_path)
        resulting_proof = data.delivery_proof_path or parcel.delivery_proof_path
        if data.status == StatutColis.DELIVERED and not resulting_proof:
            raise BusinessRuleError("Preuve de livraison obligatoire pour un colis livré.")
        changes: dict[str, object] = {}
        if status_changed:
            changes["status"] = data.status
        if data.delivery_proof_path is not None:
            changes["delivery_proof_path"] = data.delivery_proof_path
        parcel = self.repo.update(parcel, changes)
        if status_changed:
            self.history_repo.add(parcel.id, parcel.status, data.comment)
        self.repo.commit()
        logger.info("Parcel status updated id=%s status=%s", parcel.id, parcel.status)
        return to_response(parcel)

    def delete_parcel(self, parcel_id: int) -> None:
        """Delete a parcel."""
        parcel = self._get(parcel_id)
        self.repo.delete(parcel)
        self.repo.commit()
        logger.info("Parcel deleted id=%s", parcel_id)

    def _get(self, parcel_id: int) -> Parcel:
        parcel = self.repo.get_by_id(parcel_id)
        if parcel is None:
            raise NotFoundError(f"Colis {parcel_id} introuvable.")
        return parcel

    def _require_zone(self, zone_id: int) -> None:
        if self.zone_repo.get_by_id(zone_id) is None:
            raise NotFoundError(f"Zone {zone_id} introuvable.")

    def _require_recipient(self, recipient_id: int) -> None:
        if self.recipient_repo.get_by_id(recipient_id) is None:
            raise NotFoundError(f"Destinataire {recipient_id} introuvable.")

    def _require_courier_zone(self, courier_id: int, zone_id: int) -> None:
        courier = self.courier_repo.get_by_id(courier_id)
        if courier is None:
            raise NotFoundError(f"Livreur {courier_id} introuvable.")
        if courier.zone_id != zone_id:
            raise BusinessRuleError("Le livreur doit appartenir à la même zone que le colis.")

    def _validate_reference_changes(
        self, parcel: Parcel, changes: dict[str, object]
    ) -> None:
        zone_id = changes.get("zone_id", parcel.zone_id)
        recipient_id = changes.get("recipient_id", parcel.recipient_id)
        courier_id = changes.get("courier_id", parcel.courier_id)
        if not isinstance(zone_id, int) or not isinstance(recipient_id, int):
            raise BusinessRuleError("Les références du colis sont invalides.")
        if "zone_id" in changes:
            self._require_zone(zone_id)
        if "recipient_id" in changes:
            self._require_recipient(recipient_id)
        if courier_id is not None and (
            "courier_id" in changes or "zone_id" in changes
        ):
            if not isinstance(courier_id, int):
                raise BusinessRuleError("L'identifiant du livreur est invalide.")
            self._require_courier_zone(courier_id, zone_id)

    @staticmethod
    def _validate_not_null(changes: dict[str, object]) -> None:
        nullable_fields = {"courier_id", "delivery_proof_path"}
        invalid_fields = [key for key, value in changes.items() if value is None and key not in nullable_fields]
        if invalid_fields:
            raise BusinessRuleError("Les champs obligatoires ne peuvent pas être vides.")

    @staticmethod
    def _validate_transition(
        parcel: Parcel, next_status: StatutColis, proof_path: str | None
    ) -> None:
        if next_status not in ALLOWED_TRANSITIONS[parcel.status]:
            raise BusinessRuleError(
                f"Transition de statut {parcel.status} vers {next_status} interdite."
            )
        if next_status == StatutColis.DELIVERED and not (
            proof_path or parcel.delivery_proof_path
        ):
            raise BusinessRuleError("Preuve de livraison obligatoire pour un colis livré.")

    def _generate_tracking_number(self) -> str:
        today = datetime.now(UTC).strftime("%Y%m%d")
        for _ in range(10):
            number = f"SDMS-{today}-{secrets.randbelow(1_000_000):06d}"
            if not self.repo.tracking_number_exists(number):
                return number
        raise ConflictError("Impossible de générer un numéro de suivi unique.")
