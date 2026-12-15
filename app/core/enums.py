from enum import StrEnum


class StatutColis(StrEnum):
    CREATED = "CREATED"
    COLLECTED = "COLLECTED"
    STORED = "STORED"
    IN_TRANSIT = "IN_TRANSIT"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    RETURNED = "RETURNED"


class Priorite(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"