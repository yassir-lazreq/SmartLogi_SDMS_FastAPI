"""Business rules and orchestration for zone operations."""

import logging

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.zones.mapper import to_list_response, to_response
from app.modules.zones.repository import ZoneRepository
from app.modules.zones.schemas import ZoneCreate, ZoneResponse, ZoneUpdate

logger = logging.getLogger(__name__)


class ZoneService:
    """Validate zone requests and coordinate repository and response mapping."""

    def __init__(self, repo: ZoneRepository):
        self.repo = repo

    def get_zone(self, zone_id: int) -> ZoneResponse:
        """Return a zone or raise a not-found error."""
        zone = self.repo.get_by_id(zone_id)
        if not zone:
            raise NotFoundError(f"Zone {zone_id} introuvable.")
        return to_response(zone)

    def create_zone(self, data: ZoneCreate) -> ZoneResponse:
        """Create a zone after checking that its postal code is unused."""
        if self.repo.get_by_postal_code(data.postal_code):
            raise ConflictError(f"Le code postal {data.postal_code} est déjà utilisé.")
        zone = self.repo.create(data.name, data.postal_code)
        logger.info("Zone created id=%s postal_code=%s", zone.id, zone.postal_code)
        return to_response(zone)

    def list_zones(self, page: int, size: int, sort_by: str, order: str):
        """Build a paginated zone response."""
        items, total = self.repo.list_paginated(page, size, sort_by, order)
        pages = (total + size - 1) // size if size else 0
        return {
            "items": to_list_response(items),
            "total": total,
            "page": page,
            "size": size,
            "pages": pages,
        }

    def update_zone(self, zone_id: int, data: ZoneUpdate) -> ZoneResponse:
        """Apply explicitly provided fields and preserve unchanged values."""
        zone = self.repo.get_by_id(zone_id)
        if not zone:
            raise NotFoundError(f"Zone {zone_id} introuvable.")
        payload = data.model_dump(exclude_unset=True)
        if "postal_code" in payload and payload["postal_code"] != zone.postal_code:
            if self.repo.get_by_postal_code(payload["postal_code"]):
                raise ConflictError(f"Le code postal {payload['postal_code']} est déjà utilisé.")
        zone = self.repo.update(zone, payload)
        logger.info("Zone updated id=%s", zone.id)
        return to_response(zone)

    def delete_zone(self, zone_id: int) -> None:
        """Delete a zone or raise a not-found error."""
        zone = self.repo.get_by_id(zone_id)
        if not zone:
            raise NotFoundError(f"Zone {zone_id} introuvable.")
        self.repo.delete(zone)
        logger.info("Zone deleted id=%s", zone_id)