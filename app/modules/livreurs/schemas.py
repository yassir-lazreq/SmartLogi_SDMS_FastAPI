"""Courier request and response schemas."""

from pydantic import BaseModel, ConfigDict, Field


class CourierCreate(BaseModel):
    """Fields required to register a courier."""

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    phone: str = Field(min_length=1, max_length=30)
    vehicle: str = Field(min_length=1, max_length=100)
    zone_id: int = Field(gt=0)


class CourierUpdate(BaseModel):
    """Fields that can be changed for a courier."""

    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    phone: str | None = Field(default=None, min_length=1, max_length=30)
    vehicle: str | None = Field(default=None, min_length=1, max_length=100)
    zone_id: int | None = Field(default=None, gt=0)


class CourierResponse(BaseModel):
    """Courier data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    phone: str
    vehicle: str
    zone_id: int
