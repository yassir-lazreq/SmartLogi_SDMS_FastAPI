"""Allowed parcel status transitions."""

from app.core.enums import StatutColis

ALLOWED_TRANSITIONS: dict[StatutColis, list[StatutColis]] = {
    StatutColis.CREATED: [StatutColis.COLLECTED, StatutColis.FAILED],
    StatutColis.COLLECTED: [
        StatutColis.STORED,
        StatutColis.IN_TRANSIT,
        StatutColis.FAILED,
    ],
    StatutColis.STORED: [
        StatutColis.IN_TRANSIT,
        StatutColis.FAILED,
        StatutColis.RETURNED,
    ],
    StatutColis.IN_TRANSIT: [
        StatutColis.OUT_FOR_DELIVERY,
        StatutColis.FAILED,
        StatutColis.RETURNED,
    ],
    StatutColis.OUT_FOR_DELIVERY: [
        StatutColis.DELIVERED,
        StatutColis.FAILED,
        StatutColis.RETURNED,
    ],
    StatutColis.DELIVERED: [],
    StatutColis.FAILED: [StatutColis.RETURNED],
    StatutColis.RETURNED: [],
}
