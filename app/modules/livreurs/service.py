"""Courier business rules and orchestration."""

import logging

from app.core.exceptions import BusinessRuleError, ForbiddenError, NotFoundError
from app.modules.livreurs.mapper import to_list_response, to_response
from app.modules.livreurs.models import Courier
from app.modules.livreurs.repository import CourierRepository
from app.modules.livreurs.schemas import CourierCreate, CourierResponse, CourierUpdate
from app.shared.schemas import PageResponse
from app.modules.zones.repository import ZoneRepository

logger = logging.getLogger(__name__)


class CourierService:
    """Apply courier rules and coordinate persistence."""

    def __init__(self, repo: CourierRepository, zone_repo: ZoneRepository) -> None:
        self.repo = repo
        self.zone_repo = zone_repo

    def get_courier(self, courier_id: int, actor: dict[str, str | int | None]) -> CourierResponse:
        """Return a courier to a manager or that courier."""
        courier = self._get(courier_id)
        self._authorize_read(courier, actor)
        return to_response(courier)

    def create_courier(self, data: CourierCreate) -> CourierResponse:
        """Create a courier after validating its zone."""
        self._require_zone(data.zone_id)
        courier = self.repo.create(data.model_dump())
        logger.info("Courier created id=%s", courier.id)
        return to_response(courier)

    def list_couriers(
        self,
        page: int,
        size: int,
        sort_by: str,
        order: str,
        zone_id: int | None,
        q: str | None,
    ) -> PageResponse[CourierResponse]:
        """Return a paginated courier response."""
        couriers, total = self.repo.list_paginated(page, size, sort_by, order, zone_id, q)
        return PageResponse[CourierResponse](
            items=to_list_response(couriers),
            total=total,
            page=page,
            size=size,
            pages=(total + size - 1) // size,
        )

    def update_courier(self, courier_id: int, data: CourierUpdate) -> CourierResponse:
        """Update a courier, validating a changed zone."""
        courier = self._get(courier_id)
        changes = data.model_dump(exclude_unset=True)
        if any(value is None for value in changes.values()):
            raise BusinessRuleError("Les champs obligatoires ne peuvent pas être vides.")
        if "zone_id" in changes:
            zone_id = changes["zone_id"]
            if not isinstance(zone_id, int):
                raise BusinessRuleError("L'identifiant de zone est invalide.")
            self._require_zone(zone_id)
        courier = self.repo.update(courier, changes)
        logger.info("Courier updated id=%s", courier.id)
        return to_response(courier)

    def delete_courier(self, courier_id: int) -> None:
        """Delete a courier."""
        courier = self._get(courier_id)
        self.repo.delete(courier)
        logger.info("Courier deleted id=%s", courier_id)

    def _get(self, courier_id: int) -> Courier:
        courier = self.repo.get_by_id(courier_id)
        if courier is None:
            raise NotFoundError(f"Livreur {courier_id} introuvable.")
        return courier

    def _require_zone(self, zone_id: int) -> None:
        if self.zone_repo.get_by_id(zone_id) is None:
            raise NotFoundError(f"Zone {zone_id} introuvable.")

    @staticmethod
    def _authorize_read(courier: Courier, actor: dict[str, str | int | None]) -> None:
        if actor.get("role") != "manager" and actor.get("user_id") != courier.id:
            raise ForbiddenError("Vous ne pouvez consulter que votre propre profil.")
