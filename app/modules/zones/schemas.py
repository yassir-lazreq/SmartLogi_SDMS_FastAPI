"""Request and response schemas for zone API operations."""

from pydantic import BaseModel, ConfigDict, Field


class ZoneCreate(BaseModel):
    """Data required to create a zone."""

    name: str = Field(min_length=1, max_length=100)
    postal_code: str = Field(min_length=1, max_length=20)


class ZoneUpdate(BaseModel):
    """Optional fields accepted when updating a zone."""

    name: str | None = Field(default=None, min_length=1, max_length=100)
    postal_code: str | None = Field(default=None, min_length=1, max_length=20)


class ZoneResponse(BaseModel):
    """Zone data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    postal_code: str